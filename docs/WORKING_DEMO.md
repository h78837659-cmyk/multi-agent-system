# Working Demo Guide

This shows the project working end to end: a real topic in, a real report out.

## What the demo shows

1. You type a topic (or leave the box blank for today's news).
2. You click **Generate report**.
3. The loading view shows each stage in turn: searching, reading, writing.
4. A structured report appears with a summary, background, key findings, what it means, a conclusion, and sources.
5. You can download it as Markdown, or close it to start a new question.

## Option A: Live site (no setup)

1. Open https://multi-agent-system-plum.vercel.app
2. Type `solar power for homes` and click **Generate report**.
3. Wait about 10–20 seconds.

**Expected:** a report of roughly 400–600 words with six sections: Summary, Background, Key Findings, What This Means, Conclusion, Sources.

## Option B: Run on your computer

```powershell
cd "Multi-agent-research-system"
.\.venv\Scripts\python server.py
```

Open http://127.0.0.1:8000, then follow Option A.

## Option C: Command-line check (no browser)

```powershell
.\.venv\Scripts\python -c "from research import run_research; print(run_research('ocean plastic cleanup')[:600])"
```

**Expected:** the first 600 characters of a report, starting with `## Summary`.

## Option D: Validation check (no network)

```powershell
.\.venv\Scripts\python test_research.py
```

**Expected:** `ok: request validation`.

## How to record the demo video

1. Start the site (Option A or B) and close other browser tabs.
2. Start a screen recorder (Windows: `Win + G`, Xbox Game Bar, or OBS).
3. Record: the page loading, typing a topic, the loading messages changing, the finished report, scrolling through it, and clicking **Download .md**.
4. Keep the video under a few minutes, and upload it or link it on the project page, as the submission asks.

## Troubleshooting

| What you see | Cause | Fix |
|---|---|---|
| "Missing credentials" | `GROQ_API_KEY` is not set | Add it to `.env` locally, or in Vercel's Environment Variables, then redeploy |
| "Request failed (504)" or "took too long" | The run exceeded the time limit | Try again, or a narrower topic |
| Report is short or says a page could not be read | A source site blocked scraping | Normal; the report uses the search snippets |
| "429" or rate-limit message | Free-tier per-minute limit reached | Wait a minute and try again |
