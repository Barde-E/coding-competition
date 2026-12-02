// SVG drawings (top view, facing right).
export const CAR_COLORS = [
  '#ff4d5e', '#4da3ff', '#ffcc4d', '#b26bff', '#ff8a3d', '#2fe0c7',
  '#ff6ec7', '#a3e635', '#f5f7fb', '#3d7bff', '#e0a370', '#7cf0ff',
];

export function initials(name) {
  const parts = String(name).trim().split(/\s+/);
  const s = parts.length > 1 ? parts[0][0] + parts[1][0] : String(name).slice(0, 2);
  return s.toUpperCase();
}

export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export function carSVG(color, letter = '') {
  const dark = isLight(color) ? '#14213d' : '#ffffff';
  return `<svg viewBox="0 0 120 60" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
  <path class="beam" d="M114 12 L175 -4 L175 64 L114 48 Z" fill="rgba(255,248,196,.16)"/>
  <rect x="62" y="0" width="8" height="7" rx="2" fill="${color}" stroke="rgba(0,0,0,.45)" stroke-width="1.5"/>
  <rect x="62" y="53" width="8" height="7" rx="2" fill="${color}" stroke="rgba(0,0,0,.45)" stroke-width="1.5"/>
  <rect x="4" y="5" width="111" height="50" rx="17" fill="${color}" stroke="rgba(0,0,0,.5)" stroke-width="2.5"/>
  <rect x="80" y="12" width="28" height="36" rx="10" fill="rgba(255,255,255,.14)"/>
  <path d="M71 11 Q81 30 71 49 L61 46 Q65 30 61 14 Z" fill="#14213d" opacity=".92"/>
  <rect x="28" y="12" width="34" height="36" rx="8" fill="rgba(0,0,0,.16)"/>
  <path d="M21 14 Q15 30 21 46 L28 44 Q25 30 28 16 Z" fill="#14213d" opacity=".85"/>
  <text x="45" y="37.5" text-anchor="middle" font-size="21" font-weight="900" font-family="Avenir Next, Segoe UI, sans-serif" fill="${dark}" opacity=".9">${esc(letter)}</text>
  <rect x="107" y="9" width="8" height="11" rx="3" fill="#fff8c4"/>
  <rect x="107" y="40" width="8" height="11" rx="3" fill="#fff8c4"/>
  <rect x="3" y="10" width="5" height="10" rx="2" fill="#ff3348"/>
  <rect x="3" y="40" width="5" height="10" rx="2" fill="#ff3348"/>
  <circle class="hz" cx="9" cy="8" r="6" fill="#ffa53b"/><circle class="hz" cx="9" cy="52" r="6" fill="#ffa53b"/>
  <circle class="hz" cx="111" cy="8" r="6" fill="#ffa53b"/><circle class="hz" cx="111" cy="52" r="6" fill="#ffa53b"/>
</svg>`;
}

// Grey neighbour car that occupies a slot.
export function neighbourSVG() {
  return `<svg viewBox="0 0 120 60" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
  <rect x="5" y="6" width="110" height="48" rx="9" fill="#7d8698" stroke="rgba(0,0,0,.45)" stroke-width="2.5"/>
  <rect x="12" y="12" width="62" height="36" rx="5" fill="#9aa3b5"/>
  <path d="M84 11 Q92 30 84 49 L76 47 Q80 30 76 13 Z" fill="#2b3242" opacity=".9"/>
  <rect x="108" y="10" width="7" height="10" rx="2" fill="#d9dde6"/>
  <rect x="108" y="40" width="7" height="10" rx="2" fill="#d9dde6"/>
</svg>`;
}

export function boomSVG() {
  return `<svg viewBox="0 0 100 100" aria-hidden="true">
  <polygon points="50,2 60,32 92,18 72,46 98,60 66,64 74,96 50,74 26,96 34,64 2,60 28,46 8,18 40,32" fill="#ffcc4d" stroke="#ff4d5e" stroke-width="5" stroke-linejoin="round"/>
  <polygon points="50,24 56,40 74,36 62,50 76,60 58,60 60,78 50,64 40,78 42,60 24,60 38,50 26,36 44,40" fill="#fff4c2"/>
</svg>`;
}

function isLight(hex) {
  const h = hex.replace('#', '');
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  return (0.299 * r + 0.587 * g + 0.114 * b) > 160;
}
