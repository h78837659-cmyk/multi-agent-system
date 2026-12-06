"""Research pipeline shared by the local server (server.py) and the Vercel function (api/run.py).

Search and scrape call the tools directly; only the report writer uses the model.
It talks to Groq through its OpenAI-compatible API, which keeps the deploy small.
"""
import json
import os
import re

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from openai import OpenAI
from tavily import TavilyClient

load_dotenv()

MODEL = "qwen/qwen3.8-27b"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
MAX_TOKENS = 900  # Groq free tier caps qwen at 1000 output tokens per minute; keep each reply under it
MAX_TOPIC_LEN = 200
MAX_BODY_BYTES = 4096

WRITER_SYSTEM = (
    "You are an expert research writer who explains things in simple, everyday English. "
    "Write so a busy reader with no special background can understand everything on the first read."
)
WRITER_HUMAN = """Write a detailed research report on the topic below, using only the research gathered.

Topic: {topic}

Research Gathered:
{research}

Writing style:
- Use simple to medium English: short sentences, common words, active voice.
- When you must use a technical term, explain it in plain words the first time.
- Use concrete details from the research: names, numbers, dates, places and examples.
- Do not invent facts. If the research does not cover something, say so briefly.
- Keep the whole report under 600 words so it is never cut off.

Structure the report with these markdown headings:
## Summary
3 to 4 sentences that give the main points in plain language.
## Background
What the topic is and why people care about it.
## Key Findings
5 findings. Give each one a short bold title, then 2 to 3 sentences explaining it with details from the research.
## What This Means
Who is affected, what could happen next, and any open questions or risks.
## Conclusion
A short wrap-up in 2 to 3 sentences.
## Sources
A bullet list of every URL found in the research."""


def search(query: str) -> str:
    """Tavily web search: titles, URLs and snippets."""
    results = TavilyClient(api_key=os.getenv("TAVILY_API_KEY")).search(query=query, max_results=5)
    return "\n----\n".join(
        f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['content'][:700]}\n" for r in results["results"]
    )


def scrape(url: str) -> str:
    """Clean page text, or a short note when the site cannot be read."""
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)[:6000]
    except Exception as e:
        return f"Could not scrape URL: {e}"


def write(topic: str, research: str, tries: int = 3) -> str:
    """Write the report; the free model occasionally answers blank, so retry."""
    client = OpenAI(api_key=os.getenv("GROQ_API_KEY"), base_url=GROQ_BASE_URL, max_retries=4)
    messages = [
        {"role": "system", "content": WRITER_SYSTEM},
        {"role": "user", "content": WRITER_HUMAN.format(topic=topic, research=research)},
    ]
    for _ in range(tries):
        text = client.chat.completions.create(
            model=MODEL, messages=messages, temperature=0, max_tokens=MAX_TOKENS
        ).choices[0].message.content
        if text and text.strip():
            return text
    raise RuntimeError("The model returned an empty response. Please try again.")


def run_research(topic: str) -> str:
    results = search(topic)
    # read the top 2 sources in full so the report has more detail than the snippets
    urls = re.findall(r"URL:\s*(\S+)", results)[:2]
    scraped = "\n\n".join(f"SOURCE: {u}\n{scrape(u)}" for u in urls)
    return write(topic, f"SEARCH RESULTS:\n{results}\n\nDETAILED SCRAPED CONTENT:\n{scraped}")


def handle_run(raw: bytes) -> tuple[int, dict]:
    """Validate a POST /api/run body and run the pipeline. Returns (HTTP status, JSON payload)."""
    if len(raw) > MAX_BODY_BYTES:
        return 413, {"error": "Request too large"}
    try:
        body = json.loads(raw or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 400, {"error": "Invalid JSON"}
    topic = str(body.get("topic", "")).strip() if isinstance(body, dict) else ""
    if not topic or len(topic) > MAX_TOPIC_LEN:
        return 400, {"error": f"Topic must be 1-{MAX_TOPIC_LEN} characters"}
    try:
        return 200, {"report": run_research(topic)}
    except Exception as exc:  # shown to the user; keep it short, no secrets in it
        return 502, {"error": str(exc)[:300]}
