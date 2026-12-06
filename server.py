"""Local web server: serves web/ and POST /api/run, the same handler Vercel runs in api/run.py.

API keys are read from .env on this machine and never sent to the browser.

Run:  python server.py   then open http://127.0.0.1:8000
"""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from research import MAX_BODY_BYTES, handle_run

WEB_DIR = Path(__file__).parent / "web"
HOST, PORT = "127.0.0.1", 8000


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

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            return self._send_json(404, {"error": "Not found"})
        length = int(self.headers.get("Content-Length") or 0)
        self._send_json(*handle_run(self.rfile.read(min(length, MAX_BODY_BYTES + 1))))


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
