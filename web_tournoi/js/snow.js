// Gentle falling snow in the background (purely decorative).
export function startSnow() {
  const canvas = document.body.appendChild(Object.assign(document.createElement('canvas'), { className: 'snow' }));
  const ctx = canvas.getContext('2d');
  let flakes = [], w = 0, h = 0;
  const resize = () => {
    w = canvas.width = innerWidth; h = canvas.height = innerHeight;
    flakes = Array.from({ length: Math.round((w * h) / 22000) }, () => ({
      x: Math.random() * w, y: Math.random() * h, r: 1 + Math.random() * 2.4, s: 0.3 + Math.random() * 0.9, d: Math.random() * 6,
    }));
  };
  resize();
  addEventListener('resize', resize);
  const tick = () => {
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(255,255,255,.8)';
    for (const f of flakes) {
      f.y += f.s; f.d += 0.01; f.x += Math.sin(f.d) * 0.4;
      if (f.y > h + 5) { f.y = -5; f.x = Math.random() * w; }
      ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2); ctx.fill();
    }
    requestAnimationFrame(tick);
  };
  tick();
  return { show(visible) { canvas.style.display = visible ? '' : 'none'; } };
}
