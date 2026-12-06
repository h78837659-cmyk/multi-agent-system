# Multi-Agent Research System

A web app that turns a question into a short, plain-English research report. You type a topic (or leave it blank for today's top news). The app searches the web, reads the best sources, and writes a structured report with a summary, key findings, what it means, and sources.

**Live site:** https://multi-agent-system-plum.vercel.app
**Source:** https://github.com/h78837659-cmyk/multi-agent-system

---

## What it does

1. **Search.** Asks the Tavily search API for 5 recent results on your topic.
2. **Read.** Downloads the top 2 pages and extracts their text (up to 6,000 characters each).
3. **Write.** Sends the search results and page text to a language model (Qwen 3.8 27B, served by Groq). It writes a report in simple English with fixed sections.
4. **Show.** The web page displays the report, which you can download as Markdown or close to start a new question.

The app is split into small agents, but they are plain functions rather than an autonomous agent loop: the steps always run in the same order, which makes them predictable and cheap to run on free tiers.

## How it works

```mermaid
sequenceDiagram
    participant B as Browser (web/)
    participant F as Serverless function (api/run.py)
    participant R as research.py
    participant T as Tavily search
    participant S as Source websites
    participant G as Groq (Qwen 3.8 27B)

    B->>F: POST /api/run {topic}
    F->>R: handle_run(body)
    R->>R: validate topic and size
    R->>T: search(topic)
    T-->>R: 5 results (title, URL, snippet)
    R->>S: scrape top 2 URLs
    S-->>R: page text
    R->>G: write(topic, search + pages)
    G-->>R: Markdown report
    R-->>F: report
    F-->>B: {report}
```

Architecture in one picture:

```mermaid
flowchart LR
    subgraph Browser
        UI[web/index.html + styles.css + app.js]
    end
    subgraph Vercel
        FN[api/run.py] --> RS[research.py]
    end
    subgraph Local
        SRV[server.py] --> RS
    end
    UI -- POST /api/run --> FN
    UI -- POST /api/run --> SRV
    RS --> TAV[(Tavily)]
    RS --> WEB[(Websites)]
    RS --> GRQ[(Groq API)]
```

## Project files

| File | What it is for |
|---|---|
| `research.py` | The shared pipeline: search, scrape, write, and request validation. Used by both the website server and the Vercel function. |
| `api/run.py` | Vercel serverless function. Handles `POST /api/run` by calling `research.handle_run`. |
| `server.py` | Local web server. Serves `web/` and the same `/api/run` endpoint on http://127.0.0.1:8000. |
| `web/index.html` | The page: date, greeting, topic box, loading state, report panel. |
| `web/styles.css` | Visual design: video background, liquid-glass panels, fade-in and loading animations, phone layout. |
| `web/app.js` | Page logic: sends the request, shows the timed loading messages, renders the report, handles download and close. |
| `tools.py` | Thin LangChain wrappers around `research.search` and `research.scrape`. Used by the local agents. |
| `agents.py` | LangChain agent and chain definitions (`build_search_agent`, `build_reader_agent`, `writer_chain`). Used by the command-line and Streamlit versions. |
| `pipeline.py` | Command-line version: run the pipeline from a terminal. |
| `app.py` | Earlier Streamlit user interface. Kept for local experiments; the website is the main interface. |
| `test_research.py` | Self-check for request validation. No network calls. |
| `vercel.json` | Vercel settings: serve `web/` as the site and give the function 60 seconds. |
| `.vercelignore` | Keeps local-only files (keys, virtual env, Streamlit and CLI files) out of the Vercel upload. |
| `requirements.txt` | Packages the website and Vercel function need. |
| `requirements-local.txt` | Extra packages for the command-line and Streamlit versions. |
| `docs/ENGINEERING_BRIEF.md` | Problem, design decisions, trade-offs, and limits. |
| `docs/WORKING_DEMO.md` | How to run a real demo and what output to expect. |
| `.gitignore` | Excludes `.env` (API keys), `.venv/` and `__pycache__/`. |

## Run it on your computer

Requirements: Python 3.11+ and API keys (see below).

```powershell
cd "Multi-agent-research-system"
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

Create a file named `.env` in the project folder (it is git-ignored):

```
GROQ_API_KEY=your-groq-key
TAVILY_API_KEY=your-tavily-key
```

Start the server and open the page:

```powershell
.\.venv\Scripts\python server.py
```

Then open http://127.0.0.1:8000.

For the command line instead:

```powershell
.\.venv\Scripts\python -m pip install -r requirements-local.txt
.\.venv\Scripts\python pipeline.py
```

## Deploy on Vercel

1. Import the GitHub repository in Vercel (Framework Preset: **Other**).
2. In **Settings → Environment Variables**, add `GROQ_API_KEY` and `TAVILY_API_KEY`. Enable Production, Preview and Development.
3. Deploy. Vercel serves `web/` as the site and runs `api/run.py` as the report endpoint. Redeploy after changing environment variables.

## Verify it works

- **Self-check (no network):** `python test_research.py` should print `ok: request validation`.
- **Live check:** `curl -X POST -H "Content-Type: application/json" -d "{\"topic\":\"solar power\"}" https://multi-agent-system-plum.vercel.app/api/run` returns `{"report": "..."}`.
- **Empty topic:** the same call with `{"topic":""}` returns HTTP 400.

## Configuration

| Setting | Where | Value | Why |
|---|---|---|---|
| Model | `research.py` `MODEL` | `qwen/qwen3.8-27b` | Free tier on Groq |
| Output limit | `research.py` `MAX_TOKENS` | 900 | Groq free tier allows 1,000 output tokens per minute |
| Topic length | `research.py` `MAX_TOPIC_LEN` | 200 characters | Input validation |
| Request size | `research.py` `MAX_BODY_BYTES` | 4,096 bytes | Input validation |
| Function time limit | `vercel.json` | 60 seconds | Leaves room for search, two page reads and the model |

## Security

- API keys live only in environment variables (Vercel) or `.env` (your computer). They are never in the code or sent to the browser.
- Request size and topic length are checked before any work starts.
- The report is escaped before display, so text from the model or web pages cannot inject HTML.

## Known limits

- **Free-tier rate limits.** Groq and Tavily free plans have per-minute caps. If several people generate reports in the same minute, some requests fail with a clear error.
- **Some sites block scraping.** When a page cannot be read, the report is written from the search snippets alone.
- **Report length.** Reports are capped at about 600 words so they fit the output limit.
- **Time limit.** A run usually takes 10–20 seconds. Very slow runs can hit the 60-second function limit.
- **No login or history.** Each report is independent.

## Documentation

- [Engineering brief](docs/ENGINEERING_BRIEF.md): the problem, design decisions, trade-offs and diagrams.
- [Working demo guide](docs/WORKING_DEMO.md): how to run the demo and what to expect.
