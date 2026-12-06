import * as THREE from 'three';

const $ = (sel, root = document) => root.querySelector(sel);
const STEP_KEYS = ['search', 'reader', 'writer', 'critic'];
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ───────────── 3D background ───────────── */
let energy = 0;       // eased towards `energyTarget`; speeds the scene up while a run is active
let energyTarget = 0;

function initScene() {
  const canvas = $('#bg');
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  } catch {
    return; // no WebGL: the page still works without the background
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 100);
  camera.position.z = 9;

  const group = new THREE.Group();
  scene.add(group);

  const wire = (geo, color, opacity) =>
    new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color, wireframe: true, transparent: true, opacity }));
  const outer = wire(new THREE.IcosahedronGeometry(2.6, 1), 0x22d3ee, 0.32);
  const inner = wire(new THREE.IcosahedronGeometry(1.6, 0), 0xa78bfa, 0.55);
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(3.9, 0.014, 8, 180),
    new THREE.MeshBasicMaterial({ color: 0xf472b6, transparent: true, opacity: 0.65 })
  );
  ring.rotation.x = Math.PI / 2.3;
  const ring2 = ring.clone();
  ring2.scale.setScalar(1.25);
  ring2.rotation.set(Math.PI / 3.1, 0.6, 0);
  ring2.material = ring.material.clone();
  ring2.material.color.set(0x22d3ee);
  ring2.material.opacity = 0.35;
  group.add(outer, inner, ring, ring2);

  // star field
  const COUNT = 1600;
  const positions = new Float32Array(COUNT * 3);
  const colors = new Float32Array(COUNT * 3);
  const palette = [new THREE.Color(0x22d3ee), new THREE.Color(0xa78bfa), new THREE.Color(0xf472b6)];
  for (let i = 0; i < COUNT; i++) {
    const r = 6 + Math.random() * 16;
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    positions.set([r * Math.sin(phi) * Math.cos(theta), r * Math.sin(phi) * Math.sin(theta), r * Math.cos(phi)], i * 3);
    const c = palette[i % 3];
    colors.set([c.r, c.g, c.b], i * 3);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  starGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const stars = new THREE.Points(
    starGeo,
    new THREE.PointsMaterial({
      size: 0.045, vertexColors: true, transparent: true, opacity: 0.9,
      depthWrite: false, blending: THREE.AdditiveBlending,
    })
  );
  scene.add(stars);

  const mouse = { x: 0, y: 0 };
  addEventListener('pointermove', (e) => {
    mouse.x = (e.clientX / innerWidth) * 2 - 1;
    mouse.y = (e.clientY / innerHeight) * 2 - 1;
  });

  function resize() {
    const w = innerWidth, h = innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  addEventListener('resize', () => { resize(); if (reduceMotion) renderer.render(scene, camera); });
  resize();

  if (reduceMotion) {
    renderer.render(scene, camera);
    return;
  }

  const clock = new THREE.Clock();
  (function frame() {
    const t = clock.getElapsedTime();
    energy += (energyTarget - energy) * 0.04;
    const speed = 1 + energy * 4;

    outer.rotation.x = t * 0.12 * speed;
    outer.rotation.y = t * 0.18 * speed;
    inner.rotation.x = -t * 0.2 * speed;
    inner.rotation.y = -t * 0.25 * speed;
    ring.rotation.z = t * 0.2 * speed;
    ring2.rotation.z = -t * 0.14 * speed;
    stars.rotation.y = t * 0.012 * speed;

    const pulse = 1 + Math.sin(t * 2.2) * 0.04 * (1 + energy * 3);
    inner.scale.setScalar(pulse);

    // parallax toward the pointer, and drift with page scroll
    group.rotation.y += (mouse.x * 0.45 - group.rotation.y) * 0.05;
    group.rotation.x += (mouse.y * 0.3 - group.rotation.x) * 0.05;
    camera.position.y += ((-scrollY * 0.0025) - camera.position.y) * 0.08;
    camera.lookAt(0, camera.position.y, 0);

    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  })();
}
initScene();

/* ───────────── hero title letters ───────────── */
function splitTitle() {
  const title = $('#title');
  let index = 0;
  const letters = (word) =>
    [...word].map((ch) => `<span class="ch" style="--d:${60 * index++ + 150}ms">${ch}</span>`).join('');
  title.innerHTML = `${letters('Research')}<span class="accent">${letters('Mind')}</span>`;
}
splitTitle();

/* ───────────── scroll reveal ───────────── */
const io = new IntersectionObserver(
  (entries) => entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }),
  { threshold: 0.12 }
);
document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

/* ───────────── markdown (small, escaping, no HTML passthrough) ───────────── */
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function inline(raw) {
  let s = esc(raw);
  s = s.replace(/`([^`]+)`/g, '<code>$1</code>');
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/\*([^*\s][^*]*)\*/g, '<em>$1</em>');
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
  return s;
}

function table(rows) {
  const cells = (r) => r.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim());
  const isSep = (r) => r.includes('-') && /^\s*\|?[\s:|-]+\|?\s*$/.test(r);
  const head = cells(rows[0]);
  const body = rows.slice(1).filter((r) => !isSep(r)).map(cells);
  return '<div class="tablewrap"><table><thead><tr>'
    + head.map((c) => `<th>${inline(c)}</th>`).join('')
    + '</tr></thead><tbody>'
    + body.map((r) => '<tr>' + r.map((c) => `<td>${inline(c)}</td>`).join('') + '</tr>').join('')
    + '</tbody></table></div>';
}

function md(src) {
  const lines = String(src).replace(/\r/g, '').split('\n');
  const BLOCK = /^(#{1,4}\s|\s*\||\s*[-*•]\s|\s*\d+[.)]\s|>)/;
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    let m;
    if ((m = line.match(/^(#{1,4})\s+(.*)$/))) { const n = m[1].length + 1; out.push(`<h${n}>${inline(m[2])}</h${n}>`); i++; continue; }
    if (/^\s*([-*_])\1{2,}\s*$/.test(line)) { out.push('<hr>'); i++; continue; }
    if (/^\s*\|/.test(line)) {
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(lines[i++]);
      out.push(table(rows)); continue;
    }
    if (/^\s*[-*•]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) items.push(lines[i++].replace(/^\s*[-*•]\s+/, ''));
      out.push('<ul>' + items.map((t) => `<li>${inline(t)}</li>`).join('') + '</ul>'); continue;
    }
    if (/^\s*\d+[.)]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) items.push(lines[i++].replace(/^\s*\d+[.)]\s+/, ''));
      out.push('<ol>' + items.map((t) => `<li>${inline(t)}</li>`).join('') + '</ol>'); continue;
    }
    if (/^>\s?/.test(line)) {
      const quote = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) quote.push(lines[i++].replace(/^>\s?/, ''));
      out.push(`<blockquote>${inline(quote.join(' '))}</blockquote>`); continue;
    }
    const para = [line];
    i++;
    while (i < lines.length && lines[i].trim() && !BLOCK.test(lines[i])) para.push(lines[i++]);
    out.push(`<p>${inline(para.join(' '))}</p>`);
  }
  return out.join('');
}

/* ───────────── pipeline UI ───────────── */
const form = $('#form');
const input = $('#topic');
const runBtn = $('#run');
const runLabel = $('#run-label');
const errorBox = $('#error');
const resultsEl = $('#results');
const bar = $('#bar');
const meta = $('#meta');
const progress = $('#progress');
const PILL = { waiting: 'Waiting', running: 'Running', done: 'Done' };
let lastReport = '';

function setSteps(done = [], current = null) {
  STEP_KEYS.forEach((key) => {
    const el = $(`.step[data-step="${key}"]`);
    const state = done.includes(key) ? 'done' : key === current ? 'running' : 'waiting';
    if (el.dataset.state !== state) {
      el.dataset.state = state;
      $('.pill', el).textContent = PILL[state];
    }
  });
  const n = STEP_KEYS.filter((k) => done.includes(k)).length;
  bar.style.width = `${(n / STEP_KEYS.length) * 100}%`;
  meta.textContent = `${n}/${STEP_KEYS.length} steps complete`;
  progress.setAttribute('aria-valuenow', String(n));
}

function setBusy(busy) {
  runBtn.disabled = busy;
  runLabel.textContent = busy ? 'Researching…' : 'Run research pipeline';
  energyTarget = busy ? 1 : 0;
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function renderResults(r) {
  lastReport = r.writer || '';
  $('#report').innerHTML = md(lastReport);
  $('#critic').innerHTML = md(r.critic || '');
  $('#raw-search').textContent = r.search || '';
  $('#raw-reader').textContent = r.reader || '';
  resultsEl.hidden = false;
  resultsEl.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
}

async function pollJob(jobId) {
  for (;;) {
    const res = await fetch(`/api/status/${jobId}`);
    const job = await res.json();
    if (!res.ok) throw new Error(job.error || 'Status check failed');
    setSteps(job.done, job.current);
    if (job.status === 'done') { renderResults(job.results); return; }
    if (job.status === 'error') throw new Error(job.error || 'The pipeline failed');
    await new Promise((resolve) => setTimeout(resolve, 800));
  }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const topic = input.value.trim();
  if (!topic) return;
  errorBox.hidden = true;
  resultsEl.hidden = true;
  setSteps([], null);
  setBusy(true);
  try {
    const res = await fetch('/api/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Request failed');
    setSteps([], 'search');
    await pollJob(data.job_id);
  } catch (err) {
    showError(err.message);
  } finally {
    setBusy(false);
  }
});

document.querySelectorAll('.chip').forEach((chip) =>
  chip.addEventListener('click', () => { input.value = chip.textContent; input.focus(); })
);

$('#download').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([lastReport], { type: 'text/markdown' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: `research_report_${Date.now()}.md` });
  a.click();
  URL.revokeObjectURL(url);
});
