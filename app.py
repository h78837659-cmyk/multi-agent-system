import time

import streamlit as st

from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ResearchMind · AI Research Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Styles & motion ──────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&family=DM+Sans:wght@300;400;500&display=swap');

@keyframes fadeUp {
    from { opacity: 0; transform: translateY(14px); }
    to   { opacity: 1; transform: none; }
}
@keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(255,140,50,0); }
    50%      { box-shadow: 0 0 22px 2px rgba(255,140,50,0.18); }
}
@keyframes shimmer {
    from { background-position: 200% 0; }
    to   { background-position: -200% 0; }
}
@keyframes popIn {
    0%   { transform: scale(0.6); opacity: 0; }
    70%  { transform: scale(1.06); opacity: 1; }
    100% { transform: scale(1); }
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: #e8e4dc;
}
.stApp {
    background: #0a0a0f;
    background-image:
        radial-gradient(ellipse 80% 50% at 20% -10%, rgba(255,140,50,0.12) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 110%, rgba(255,80,30,0.08) 0%, transparent 55%);
}
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 3rem 4rem; max-width: 1200px; }

/* ── Hero ── */
.hero { text-align: center; padding: 3rem 0 2rem; animation: fadeUp .7s ease both; }
.hero-eyebrow {
    display: inline-flex; align-items: center; gap: .5rem;
    font-family: 'DM Mono', monospace; font-size: .7rem; letter-spacing: .25em;
    text-transform: uppercase; color: #ff8c32; margin-bottom: 1rem;
}
.hero-eyebrow::before {
    content: ''; width: 7px; height: 7px; border-radius: 50%;
    background: #ff8c32; box-shadow: 0 0 10px #ff8c32;
    animation: pulseGlow 2s ease-in-out infinite;
}
.hero h1 {
    font-family: 'Syne', sans-serif; font-size: clamp(2.2rem, 6vw, 5rem);
    font-weight: 800; line-height: 1; letter-spacing: -0.03em; white-space: nowrap;
    color: #f0ebe0; margin: 0 0 1rem;
}
.hero h1 span {
    background: linear-gradient(90deg, #ff8c32, #ff5a1a);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero-sub {
    font-size: 1.02rem; font-weight: 300; color: #a09890;
    max-width: 540px; margin: 0 auto; line-height: 1.65;
}
.divider {
    height: 1px; margin: 2rem 0;
    background: linear-gradient(90deg, transparent, rgba(255,140,50,0.35), transparent);
}

/* ── Bordered containers (input card, result panels) ── */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255,255,255,0.03);
    border-radius: 16px !important;
    border-color: rgba(255,140,50,0.16) !important;
    animation: fadeUp .6s ease both;
}

/* ── Inputs ── */
[data-testid="stWidgetLabel"] p {
    font-family: 'DM Mono', monospace !important; font-size: .72rem !important;
    letter-spacing: .15em !important; text-transform: uppercase !important;
    color: #ff8c32 !important;
}
[data-testid="stTextInput"] input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,140,50,0.25) !important;
    border-radius: 10px !important;
    color: #f0ebe0 !important;
    font-size: 1rem !important;
    padding: .75rem 1rem !important;
    transition: border-color .2s, box-shadow .2s !important;
}
[data-testid="stTextInput"] input:focus-visible,
[data-testid="stTextInput"] input:focus {
    border-color: #ff8c32 !important;
    box-shadow: 0 0 0 3px rgba(255,140,50,0.15) !important;
    outline: none !important;
}

/* ── Buttons ── */
[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #ff8c32 0%, #ff5a1a 100%) !important;
    color: #0a0a0f !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: .04em !important;
    border: none !important;
    border-radius: 10px !important;
    padding: .7rem 1.5rem !important;
    box-shadow: 0 4px 20px rgba(255,140,50,0.3) !important;
    transition: transform .2s ease, box-shadow .2s ease !important;
    cursor: pointer !important;
}
[data-testid="stBaseButton-primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 10px 30px rgba(255,140,50,0.42) !important;
}
[data-testid="stBaseButton-primary"]:active { transform: translateY(0) !important; }
[data-testid="stBaseButton-primary"]:focus-visible,
[data-testid="stBaseButton-secondary"]:focus-visible {
    outline: 2px solid #ff8c32 !important; outline-offset: 3px !important;
}
[data-testid="stBaseButton-secondary"] {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    color: #a09890 !important;
    border-radius: 999px !important;
    font-size: .8rem !important;
    padding: .25rem .8rem !important;
    cursor: pointer !important;
    transition: border-color .2s, color .2s, background .2s !important;
}
[data-testid="stBaseButton-secondary"]:hover {
    border-color: rgba(255,140,50,0.5) !important;
    color: #ff8c32 !important;
    background: rgba(255,140,50,0.06) !important;
}
.chips-label {
    font-family: 'DM Mono', monospace; font-size: .66rem; letter-spacing: .18em;
    text-transform: uppercase; color: #6f675f; margin: 1.4rem 0 .6rem;
}

/* ── Section titles ── */
.section-title {
    font-family: 'Syne', sans-serif; font-size: 1.3rem; font-weight: 700;
    color: #f0ebe0; margin: 0 0 1rem;
}

/* ── Pipeline step cards ── */
.step-card {
    position: relative; overflow: hidden;
    display: flex; gap: 1rem; align-items: flex-start;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px; padding: 1.1rem 1.25rem; margin-bottom: .8rem;
    transition: border-color .3s, background .3s, opacity .3s;
}
.step-card.waiting { opacity: .5; }
.step-card.running {
    border-color: rgba(255,140,50,0.5);
    background: rgba(255,140,50,0.05);
    animation: pulseGlow 1.8s ease-in-out infinite;
}
.step-card.done {
    border-color: rgba(80,200,120,0.35);
    background: rgba(80,200,120,0.04);
}
.step-icon {
    flex: 0 0 40px; height: 40px; border-radius: 10px;
    display: grid; place-items: center;
    background: rgba(255,255,255,0.05); color: #8f8880;
    transition: color .3s, background .3s;
}
.step-icon svg {
    width: 20px; height: 20px; fill: none; stroke: currentColor;
    stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
}
.step-card.running .step-icon { color: #ff8c32; background: rgba(255,140,50,0.14); }
.step-card.done .step-icon    { color: #50c878; background: rgba(80,200,120,0.14); }
.step-body { flex: 1; min-width: 0; }
.step-top { display: flex; align-items: center; gap: .6rem; flex-wrap: wrap; }
.step-num {
    font-family: 'DM Mono', monospace; font-size: .65rem; letter-spacing: .15em;
    color: #ff8c32; opacity: .75;
}
.step-title {
    font-family: 'Syne', sans-serif; font-size: .98rem; font-weight: 700; color: #f0ebe0;
}
.step-pill {
    margin-left: auto; font-family: 'DM Mono', monospace; font-size: .62rem;
    letter-spacing: .12em; text-transform: uppercase;
    padding: .2rem .55rem; border-radius: 999px; border: 1px solid;
}
.step-pill.waiting { color: #6f675f; border-color: #332e29; }
.step-pill.running { color: #ff8c32; border-color: rgba(255,140,50,0.5); }
.step-pill.done    { color: #50c878; border-color: rgba(80,200,120,0.5); animation: popIn .45s ease both; }
.step-desc { font-size: .84rem; color: #8f8880; margin-top: .3rem; line-height: 1.5; }
.step-bar {
    position: absolute; left: 0; right: 0; bottom: 0; height: 2px;
    background: linear-gradient(90deg, transparent, #ff8c32, #ff5a1a, transparent);
    background-size: 200% 100%;
    animation: shimmer 1.4s linear infinite;
}

/* ── Result panel labels ── */
.panel-label {
    font-family: 'DM Mono', monospace; font-size: .7rem; letter-spacing: .2em;
    text-transform: uppercase; padding-bottom: .7rem; margin-bottom: 1rem;
    border-bottom: 1px solid rgba(255,255,255,0.08);
}
.panel-label.orange { color: #ff8c32; }
.panel-label.green  { color: #50c878; }

/* ── Expanders ── */
[data-testid="stExpander"] summary p {
    font-family: 'DM Mono', monospace !important; font-size: .78rem !important;
    letter-spacing: .08em !important; color: #a09890 !important;
}

.notice {
    font-family: 'DM Mono', monospace; font-size: .72rem; color: #605850;
    text-align: center; margin-top: 3rem; letter-spacing: .08em;
}

/* Respect users who ask for less motion */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}
</style>
""", unsafe_allow_html=True)


# ── Pipeline definition ──────────────────────────────────────────────────────
ICON_SEARCH = '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'
ICON_READER = ('<svg viewBox="0 0 24 24"><path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2z"/>'
               '<path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z"/></svg>')
ICON_WRITER = ('<svg viewBox="0 0 24 24"><path d="M12 20h9"/>'
               '<path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>')
ICON_CRITIC = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/></svg>'

STEPS = [
    ("search", "01", "Search Agent", "Gathers recent web information", ICON_SEARCH),
    ("reader", "02", "Reader Agent", "Scrapes and extracts deep content", ICON_READER),
    ("writer", "03", "Writer Chain", "Drafts the full research report", ICON_WRITER),
    ("critic", "04", "Critic Chain", "Reviews and scores the report", ICON_CRITIC),
]
EXAMPLES = ["LLM agents 2025", "CRISPR gene editing", "Fusion energy progress"]
STATE_LABELS = {"waiting": "Waiting", "running": "Running", "done": "Done"}


def step_card(num, title, desc, icon, state):
    bar = '<div class="step-bar"></div>' if state == "running" else ""
    st.markdown(f"""
<div class="step-card {state}">
<div class="step-icon">{icon}</div>
<div class="step-body">
<div class="step-top">
<span class="step-num">{num}</span>
<span class="step-title">{title}</span>
<span class="step-pill {state}">{STATE_LABELS[state]}</span>
</div>
<div class="step-desc">{desc}</div>
</div>
{bar}
</div>
""", unsafe_allow_html=True)


def render_pipeline(slot, results, running):
    """Redraw all four step cards into `slot`. `running` is the key of the active step."""
    with slot.container():
        for key, num, title, desc, icon in STEPS:
            if key in results:
                state = "done"
            elif key == running:
                state = "running"
            else:
                state = "waiting"
            step_card(num, title, desc, icon, state)


def set_topic(text):
    st.session_state.topic_input = text


# ── Session state ────────────────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results = {}


# ── Hero ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
<div class="hero-eyebrow">Multi-agent AI system</div>
<h1>Research<span>Mind</span></h1>
<p class="hero-sub">
Four specialised AI agents collaborate (searching, reading, writing and critiquing)
to deliver a research report on any topic.
</p>
</div>
<div class="divider"></div>
""", unsafe_allow_html=True)


# ── Layout: input left, pipeline right ───────────────────────────────────────
col_input, col_pipeline = st.columns([5, 4], gap="large")

with col_input:
    with st.container(border=True):
        topic = st.text_input(
            "Research topic",
            placeholder="e.g. Quantum computing breakthroughs in 2025",
            key="topic_input",
        )
        run_btn = st.button("Run research pipeline", type="primary", use_container_width=True)

        st.markdown('<div class="chips-label">Try an example</div>', unsafe_allow_html=True)
        chip_cols = st.columns(len(EXAMPLES))
        for i, (col, example) in enumerate(zip(chip_cols, EXAMPLES)):
            col.button(example, key=f"chip_{i}", on_click=set_topic, args=(example,))

with col_pipeline:
    st.markdown('<div class="section-title">Pipeline</div>', unsafe_allow_html=True)
    pipeline_slot = st.empty()


# ── Run pipeline (live progress) ─────────────────────────────────────────────
if run_btn and topic.strip():
    topic_val = topic.strip()
    results = {}
    st.session_state.results = results
    try:
        render_pipeline(pipeline_slot, results, "search")
        search_agent = build_search_agent()
        sr = search_agent.invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic_val}")]
        })
        results["search"] = sr["messages"][-1].content

        render_pipeline(pipeline_slot, results, "reader")
        reader_agent = build_reader_agent()
        rr = reader_agent.invoke({
            "messages": [("user",
                f"Based on the following search results about '{topic_val}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{results['search'][:800]}"
            )]
        })
        results["reader"] = rr["messages"][-1].content

        render_pipeline(pipeline_slot, results, "writer")
        results["writer"] = writer_chain.invoke({
            "topic": topic_val,
            "research": (
                f"SEARCH RESULTS:\n{results['search']}\n\n"
                f"DETAILED SCRAPED CONTENT:\n{results['reader']}"
            ),
        })

        render_pipeline(pipeline_slot, results, "critic")
        results["critic"] = critic_chain.invoke({"report": results["writer"]})
    except Exception as exc:
        st.error(f"The pipeline stopped: {str(exc)[:300]}")
elif run_btn:
    st.warning("Please enter a research topic first.")

render_pipeline(pipeline_slot, st.session_state.results, None)


# ── Results ──────────────────────────────────────────────────────────────────
r = st.session_state.results

if r:
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Results</div>', unsafe_allow_html=True)

    if "writer" in r:
        with st.container(border=True):
            st.markdown('<div class="panel-label orange">Final research report</div>', unsafe_allow_html=True)
            st.markdown(r["writer"])
            st.download_button(
                label="Download report (.md)",
                data=r["writer"],
                file_name=f"research_report_{int(time.time())}.md",
                mime="text/markdown",
            )

    if "critic" in r:
        with st.container(border=True):
            st.markdown('<div class="panel-label green">Critic feedback</div>', unsafe_allow_html=True)
            st.markdown(r["critic"])

    if "search" in r:
        with st.expander("Search results (raw)"):
            st.markdown(r["search"])

    if "reader" in r:
        with st.expander("Scraped content (raw)"):
            st.markdown(r["reader"])


# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="notice">ResearchMind · LangChain multi-agent pipeline · Streamlit</div>
""", unsafe_allow_html=True)
