"""Local web server for ResearchMind.

Serves the static site in web/ and runs the research pipeline in a background
thread. API keys are read from .env on this machine and never sent to the browser.

Run:  python server.py   then open http://127.0.0.1:8000
"""
import json
import threading
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()

from agents import build_reader_agent, build_search_agent, critic_chain, writer_chain  # noqa: E402

WEB_DIR = Path(__file__).parent / "web"
HOST, PORT = "127.0.0.1", 8000
MAX_TOPIC_LEN = 200
MAX_BODY_BYTES = 4096

JOBS = {}
LOCK = threading.Lock()


def update_job(job_id, **fields):
    with LOCK:
        JOBS[job_id].update(fields)


def invoke_text(chain, payload, tries=3):
    """The free model occasionally answers with blank text; retry before giving up."""
    for _ in range(tries):
        text = chain.invoke(payload)
        if text and text.strip():
            return text
    raise RuntimeError("The model returned an empty response. Please try again.")


def run_job(job_id, topic):
    results = {}
    try:
        update_job(job_id, current="search")
        search = build_search_agent().invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
        })
        results["search"] = search["messages"][-1].content
        update_job(job_id, done=list(results), results=dict(results), current="reader")

        reader = build_reader_agent().invoke({
            "messages": [("user",
                f"Based on the following search results about '{topic}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{results['search'][:800]}"
            )]
        })
        # the model's final message can be blank; fall back to the scraped tool output before it
        results["reader"] = next((m.content for m in reversed(reader["messages"]) if m.content), "")
        update_job(job_id, done=list(results), results=dict(results), current="writer")

        results["writer"] = invoke_text(writer_chain, {
            "topic": topic,
            "research": (
                f"SEARCH RESULTS:\n{results['search']}\n\n"
                f"DETAILED SCRAPED CONTENT:\n{results['reader']}"
            ),
        })
        update_job(job_id, done=list(results), results=dict(results), current="critic")

        results["critic"] = invoke_text(critic_chain, {"report": results["writer"]})
        update_job(job_id, status="done", done=list(results), results=dict(results), current=None)
    except Exception as exc:  # shown to the user; keep it short, no secrets in it
        update_job(job_id, status="error", current=None, done=list(results),
                   results=dict(results), error=str(exc)[:300])


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def _send_json(self, code, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/api/status/"):
            job_id = path.rsplit("/", 1)[-1]
            with LOCK:
                job = JOBS.get(job_id)
                snapshot = dict(job) if job else None
            if snapshot is None:
                return self._send_json(404, {"error": "Unknown job"})
            return self._send_json(200, snapshot)
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            return self._send_json(404, {"error": "Not found"})

        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            return self._send_json(413, {"error": "Request too large"})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send_json(400, {"error": "Invalid JSON"})

        topic = str(body.get("topic", "")).strip()
        if not topic or len(topic) > MAX_TOPIC_LEN:
            return self._send_json(400, {"error": f"Topic must be 1-{MAX_TOPIC_LEN} characters"})

        job_id = uuid.uuid4().hex
        with LOCK:
            JOBS[job_id] = {
                "status": "running", "topic": topic, "current": "search",
                "done": [], "results": {}, "error": None,
            }
        threading.Thread(target=run_job, args=(job_id, topic), daemon=True).start()
        return self._send_json(202, {"job_id": job_id})


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"ResearchMind running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
