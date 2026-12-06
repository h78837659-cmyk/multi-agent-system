# Engineering Brief: Multi-Agent Research System

## 1. Problem

Good research takes hours: find sources, read them, pull out the important parts, and write it up clearly. Most people need a quick, trustworthy overview, not an academic paper. Existing tools either return raw search links, or write confident text with no visible sources.

**Goal:** given a topic (or none, for today's news), produce a plain-English report in under about 20 seconds, with sources listed, on a free-tier budget, deployable as a website.

## 2. Approach

The work is split into four steps, each a small function with one job:

| Step | Function | Input | Output | Uses the model? |
|---|---|---|---|---|
| Search | `research.search` | topic | 5 results: title, URL, 700-character snippet | No (Tavily API) |
| Read | `research.scrape` | top 2 URLs | up to 6,000 characters of text per page | No (HTTP + HTML parsing) |
| Write | `research.write` | topic + search + page text | Markdown report | Yes (Qwen 3.8 27B on Groq) |
| Show | `web/app.js` | report | rendered, downloadable page | No |

**Why not a full autonomous agent loop?** An agent that decides its own next step can make many model calls. Each call uses free-tier tokens and time, and results are harder to predict. A fixed pipeline makes exactly two external reads and one model call per report, so cost and latency stay bounded.

**Why the model only writes.** Searching and reading are deterministic tool calls. Giving them to the model meant extra round trips and malformed tool calls (seen during development). Only the writing step needs language understanding.

## 3. Architecture

```mermaid
flowchart TD
    U[User] --> P[Web page: web/]
    P -->|POST /api/run| V{Host}
    V -->|Vercel| F[api/run.py]
    V -->|Local| S[server.py]
    F --> R[research.handle_run]
    S --> R
    R --> Val{valid topic and size?}
    Val -->|no| E400[400 / 413 error]
    Val -->|yes| Search[Tavily search]
    Search --> Read[Read top 2 pages]
    Read --> Write[Groq: write report]
    Write --> OK[200 report JSON]
    Search -.error.-> E502[502 error]
    Write -.error.-> E502
```

Key modules:

- **`research.py`** holds all pipeline logic and validation. Both hosts import it, so behaviour is identical locally and online.
- **`api/run.py`** is a thin adapter for Vercel's Python runtime.
- **`server.py`** is a thin adapter for local use.
- **`web/`** is static: it works from any static host.

## 4. Data flow and state

The system keeps no state. Each request carries its topic and returns its report; nothing is written to disk or a database. This keeps it safe to run on serverless hosts, where memory does not persist between requests.

An earlier version kept jobs in memory and let the browser poll for progress. That broke on serverless hosts, so progress is now timed on the page instead.

## 5. Budget math

Free-tier limits drive most of the design:

- Groq allows **1,000 output tokens per minute** for the model.
- The writer is capped at **900 output tokens**, about 600 words. One report therefore uses at most 900 of the 1,000 allowed tokens, so **one report per minute** is the most a single key can sustain.
- Input per report is roughly: search snippets (5 × 700 characters) plus two pages (2 × 6,000 characters), about 13,000 characters, or roughly 3,000 tokens.
- Tavily's free tier caps the number of searches per month.

Rough cost per report: about 3,000 input tokens and at most 900 output tokens, with one search call and two page fetches.

## 6. Trade-offs

| Decision | Benefit | Cost | Reason we accepted it |
|---|---|---|---|
| Fixed pipeline, not an agent loop | Predictable, cheap, few failure modes | Cannot adapt, e.g. read a third page if the first two fail | Free-tier limits matter more than flexibility |
| Model only writes | No malformed tool calls; fewer model calls | Search quality depends on Tavily's ranking | Simplicity beats a smarter search step |
| 900-token output cap | Stays inside the free limit; no truncated reports | Shorter reports | Truncated reports are worse than short ones |
| Two pages read, 6,000 characters each | More detail than snippets | Slower, and some sites block scraping | Two pages is the time budget we can afford |
| Stateless, one request per report | Runs on serverless hosts | No history, no progress bar from the server | Progress is timed on the page |
| Shared `research.py` for local and Vercel | One code path to test and fix | Local server and Vercel must both import it | Avoids two versions drifting apart |
| No critic step | Half the model calls | No automatic quality score | The critic did not improve output enough to justify the rate-limit cost |

## 7. Failure handling

- **Bad input:** rejected before any network call (400 for an empty or too-long topic, 413 for an oversized request, 400 for invalid JSON).
- **Search or model failure:** returns 502 with a short message. The message never includes keys.
- **Unreadable page:** the scrape returns a short note, and the report is written from the snippets.
- **Blank model reply:** the writer retries up to three times before failing.
- **Rate limits:** the Groq client retries with backoff. If the limit persists, the user sees the error.
- **Hosting timeout:** the page shows a clear "took too long" message instead of a raw error.

## 8. Security

- Keys are read from environment variables only. `.env` is git-ignored.
- Input size and topic length are checked before work starts.
- Model output is escaped before it reaches the page, so it cannot run scripts.
- The page only sends one kind of request, to its own origin.

## 9. Testing and verification

- `test_research.py` checks every validation rule with no network. Run `python test_research.py`.
- End-to-end checks were run against the local server and the Vercel function code path, each producing a complete report.
- See [WORKING_DEMO.md](WORKING_DEMO.md) for a reproducible demo.

## 10. Known limits and next steps

- Free-tier rate limits make the service unsuitable for many simultaneous users without a paid plan.
- Scraping depends on each site allowing it.
- Next steps, if the project grows: cache recent searches, add a reader step for sites that block plain HTTP, and move the report style into a separate, editable template.
