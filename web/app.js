'use strict';
const $ = (s) => document.querySelector(s);
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ── wish for the time of day ── */
const now = new Date();
const today = now.toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
$('#date').textContent = today;
$('#wish').innerHTML = 'Welcome, <em>what would you like to explore?</em>';

/* ── backend ── */
const PHASES = {
  search: 'Searching today’s news',
  reader: 'Reading the top sources',
  writer: 'Writing your report',
};
let phase = null;
function setPhase(key) {
  const text = key ? PHASES[key] : 'Finishing up';
  if (text === phase) return;
  phase = text;
  const el = $('#phase');
  el.textContent = text;
  el.style.animation = 'none'; void el.offsetWidth; el.style.animation = '';   // replay the fade-in
}

// The whole pipeline runs in one request (it must, on serverless hosts), so the
// loading messages advance on a timer that roughly matches a typical run.
let phaseTimers = [];
function startPhases() {
  setPhase('search');
  phaseTimers = [setTimeout(() => setPhase('reader'), 3000), setTimeout(() => setPhase('writer'), 6000)];
}
function stopPhases() { phaseTimers.forEach(clearTimeout); phaseTimers = []; }

const btn = $('#gen'), label = $('#gen-label'), input = $('#topic');
let lastReport = '';
$('#ask').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (btn.disabled) return;
  const topic = input.value.trim() || `the most important science, technology and world news on ${today}`;
  btn.disabled = true; btn.classList.add('busy'); label.textContent = 'Generating…';
  $('#error').hidden = true; $('#report').hidden = true; phase = null;
  $('#loader').hidden = false; startPhases();
  try {
    const res = await fetch('/api/run', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic }),
    });
    // a host timeout can return an HTML error page instead of JSON
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || (res.status === 504 ? 'The report took too long. Please try again.' : `Request failed (${res.status})`));
    showReport(data.report || '');
  } catch (err) {
    $('#error').textContent = err.message; $('#error').hidden = false;
  } finally {
    stopPhases();
    $('#loader').hidden = true; btn.disabled = false; btn.classList.remove('busy');
    label.textContent = 'Generate report';
  }
});

/* close (x): back to the home view, ready for the next question */
function closeReport() {
  $('#report').hidden = true; $('#error').hidden = true; input.value = '';
  scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  setTimeout(() => input.focus({ preventScroll: true }), 300);
}
$('#close').addEventListener('click', closeReport);
addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#report').hidden) closeReport(); });
$('#download').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([lastReport], { type: 'text/markdown' }));
  Object.assign(document.createElement('a'), { href: url, download: `report_${Date.now()}.md` }).click();
  URL.revokeObjectURL(url);
});

function showReport(text) {
  lastReport = text;
  const prose = $('#prose');
  prose.innerHTML = md(text);
  [...prose.children].forEach((el, i) => { el.style.animationDelay = `${Math.min(i, 14) * 70}ms`; });   // staggered reveal
  $('#report').hidden = false;
  $('#report').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
}

/* ── markdown (escapes everything; no raw HTML from the model) ── */
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function inline(raw) {
  let s = esc(raw);
  s = s.replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/\*([^*\s][^*]*)\*/g, '<em>$1</em>');
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  return s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
}
function table(rows) {
  const cells = (r) => r.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim());
  const sep = (r) => r.includes('-') && /^\s*\|?[\s:|-]+\|?\s*$/.test(r);
  return '<div class="tw"><table><thead><tr>' + cells(rows[0]).map((c) => `<th>${inline(c)}</th>`).join('') + '</tr></thead><tbody>'
    + rows.slice(1).filter((r) => !sep(r)).map(cells).map((r) => '<tr>' + r.map((c) => `<td>${inline(c)}</td>`).join('') + '</tr>').join('') + '</tbody></table></div>';
}
function md(src) {
  const L = String(src).replace(/\r/g, '').split('\n'), out = [];
  const BLOCK = /^(#{1,4}\s|\s*\||\s*[-*•]\s|\s*\d+[.)]\s|>)/;
  for (let i = 0; i < L.length;) {
    const line = L[i]; let m;
    if (!line.trim()) { i++; continue; }
    if ((m = line.match(/^(#{1,4})\s+(.*)$/))) { const n = m[1].length + 1; out.push(`<h${n}>${inline(m[2])}</h${n}>`); i++; continue; }
    if (/^\s*([-*_])\1{2,}\s*$/.test(line)) { out.push('<hr>'); i++; continue; }
    if (/^\s*\|/.test(line)) { const rows = []; while (i < L.length && /^\s*\|/.test(L[i])) rows.push(L[i++]); out.push(table(rows)); continue; }
    if (/^\s*[-*•]\s+/.test(line)) { const it = []; while (i < L.length && /^\s*[-*•]\s+/.test(L[i])) it.push(L[i++].replace(/^\s*[-*•]\s+/, '')); out.push('<ul>' + it.map((t) => `<li>${inline(t)}</li>`).join('') + '</ul>'); continue; }
    if (/^\s*\d+[.)]\s+/.test(line)) { const it = []; while (i < L.length && /^\s*\d+[.)]\s+/.test(L[i])) it.push(L[i++].replace(/^\s*\d+[.)]\s+/, '')); out.push('<ol>' + it.map((t) => `<li>${inline(t)}</li>`).join('') + '</ol>'); continue; }
    if (/^>\s?/.test(line)) { const q = []; while (i < L.length && /^>\s?/.test(L[i])) q.push(L[i++].replace(/^>\s?/, '')); out.push(`<blockquote>${inline(q.join(' '))}</blockquote>`); continue; }
    const p = [line]; i++;
    while (i < L.length && L[i].trim() && !BLOCK.test(L[i])) p.push(L[i++]);
    out.push(`<p>${inline(p.join(' '))}</p>`);
  }
  return out.join('');
}
