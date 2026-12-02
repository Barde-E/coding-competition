// Classement cumulé animé (après chaque round).
// Même nombre de points = même rang (s.rank, calculé en Python).
import { animate } from './clock.js';
import { esc } from './cars.js';
import { sfx } from './sounds.js';

const easeInOut = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);

function layout(box, count) {
  const width = box.clientWidth, height = box.clientHeight;
  const cols = count <= 12 ? 1 : count <= 28 ? 2 : 3;
  const perCol = Math.ceil(count / cols);
  const rowH = Math.max(34, Math.min(70, Math.floor(height / perCol)));
  const gap = 26;
  const colW = cols === 1 ? Math.min(900, width) : (width - gap * (cols - 1)) / cols;
  const left = cols === 1 ? (width - colW) / 2 : 0;
  box.style.setProperty('--row-h', `${rowH}px`);
  box.style.setProperty('--row-font', `${Math.max(14, Math.min(26, rowH * 0.42, colW / 21))}px`);
  return (i) => ({ x: left + Math.floor(i / perCol) * (colW + gap), y: (i % perCol) * rowH, w: colW });
}

/**
 * names: Map id -> name; prev / next: [{id, points, crashes, rank}] in ranking order;
 * gains: {id: {points, crash}}
 */
export async function playLeaderboard(root, { title, names, prev, next, gains, clock, final }) {
  root.innerHTML = `<div class="lb"><h2>${esc(title)}</h2><div class="lb-rows"></div></div>`;
  const box = root.querySelector('.lb-rows');
  const pos = layout(box, prev.length);
  const rows = new Map();
  prev.forEach((p, i) => {
    const el = document.createElement('div');
    el.className = 'lb-row';
    el.innerHTML = `<div class="rk">${p.rank ?? '–'}</div><div class="nm">${esc(names.get(p.id))}</div>
      <div class="cr">💥 <span>${p.crashes}</span></div><div class="pt">${p.points}</div><div class="gain"><span></span></div>`;
    const { x, y, w } = pos(i);
    el.style.width = `${w}px`;
    el.style.transform = `translate(${x}px, ${y}px)`;
    box.appendChild(el);
    rows.set(p.id, { el, from: i });
  });
  const nextById = new Map(next.map((s) => [s.id, s]));

  // 1. previous standings
  await clock.wait(1000);

  // 2. the round's gains and crash counters
  for (const [k, p] of prev.entries()) {
    const { el } = rows.get(p.id);
    const g = gains[p.id];
    const chip = el.querySelector('.gain span');
    chip.textContent = `+${g.points}`;
    chip.className = `${g.points ? 'plus' : 'zero'} pop`;
    if (g.crash) {
      el.querySelector('.cr span').textContent = nextById.get(p.id).crashes;
      el.querySelector('.cr').classList.add('bump');
    }
    if (k % 4 === 3) { sfx.pop(); await clock.wait(70); }
  }
  await clock.wait(1200);

  // 3. points count up (with a rising "tick" for each point), rows stay in place
  const maxGain = Math.max(0, ...prev.map((p) => nextById.get(p.id).points - p.points));
  let lastStep = 0, lastSound = 0;
  await clock.tween(1400, (t) => {
    const step = Math.round(easeInOut(t) * maxGain);
    if (step !== lastStep && performance.now() - lastSound > 45) {
      lastStep = step; lastSound = performance.now();
      sfx.count(step / maxGain);
    }
    for (const p of prev) {
      const target = nextById.get(p.id).points;
      rows.get(p.id).el.querySelector('.pt').textContent = Math.round(p.points + (target - p.points) * easeInOut(t));
    }
  });
  await clock.wait(500);

  // 4. smooth reorder
  next.forEach((s, i) => {
    const row = rows.get(s.id);
    const a = pos(row.from), b = pos(i);
    animate(row.el, [{ transform: `translate(${a.x}px, ${a.y}px)` }, { transform: `translate(${b.x}px, ${b.y}px)` }],
      1300, 'cubic-bezier(.6,0,.25,1)');
    row.el.querySelector('.rk').textContent = final && s.rank <= 3 ? ['🥇', '🥈', '🥉'][s.rank - 1] : s.rank;
    if (final && s.rank <= 3) row.el.classList.add(['gold', 'silver', 'bronze'][s.rank - 1]);
  });
  await clock.wait(1400);
  if (final) { confetti(); sfx.fanfare(); }
}

export function confetti() {
  const canvas = document.createElement('canvas');
  canvas.className = 'confetti';
  document.body.appendChild(canvas);
  const ctx = canvas.getContext('2d');
  const w = (canvas.width = innerWidth), h = (canvas.height = innerHeight);
  const colors = ['#ffcc4d', '#ff4d5e', '#2fd27a', '#4da3ff', '#b26bff', '#ffffff'];
  const parts = Array.from({ length: 260 }, () => ({
    x: w / 2 + (Math.random() - 0.5) * w * 0.3, y: h * 0.35, vx: (Math.random() - 0.5) * 16,
    vy: -Math.random() * 15 - 4, r: 4 + Math.random() * 6, c: colors[Math.floor(Math.random() * colors.length)],
    a: Math.random() * Math.PI, va: (Math.random() - 0.5) * 0.3,
  }));
  const start = performance.now();
  const tick = (now) => {
    const t = now - start;
    ctx.clearRect(0, 0, w, h);
    for (const p of parts) {
      p.vy += 0.32; p.x += p.vx *= 0.99; p.y += p.vy; p.a += p.va;
      ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.a);
      ctx.globalAlpha = Math.max(0, 1 - t / 4500);
      ctx.fillStyle = p.c; ctx.fillRect(-p.r / 2, -p.r / 4, p.r, p.r / 2); ctx.restore();
    }
    if (t < 4500) requestAnimationFrame(tick); else canvas.remove();
  };
  requestAnimationFrame(tick);
}
