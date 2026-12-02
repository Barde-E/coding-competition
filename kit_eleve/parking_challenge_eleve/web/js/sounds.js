// Small cartoon sound effects, synthesised with the Web Audio API (no audio files).
const VOLUME = 0.1;
let ctx = null;

// Browsers only allow sound after a click or a key press.
const unlock = () => {
  if (!ctx) { const C = window.AudioContext || window.webkitAudioContext; if (C) ctx = new C(); }
  if (ctx && ctx.state === 'suspended') ctx.resume();
};
addEventListener('pointerdown', unlock);
addEventListener('keydown', unlock);

function tone(freq, dur, { type = 'sine', vol = 1, to = null, delay = 0 } = {}) {
  if (!ctx) return;
  const t = ctx.currentTime + delay;
  const osc = ctx.createOscillator(), gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t);
  if (to) osc.frequency.exponentialRampToValueAtTime(to, t + dur);
  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.exponentialRampToValueAtTime(VOLUME * vol, t + 0.01);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  osc.connect(gain).connect(ctx.destination);
  osc.start(t);
  osc.stop(t + dur + 0.05);
}

function noise(dur, { vol = 1, freq = 900, delay = 0 } = {}) {
  if (!ctx) return;
  const t = ctx.currentTime + delay;
  const buffer = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * dur), ctx.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / data.length);
  const src = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), gain = ctx.createGain();
  src.buffer = buffer;
  filter.type = 'lowpass';
  filter.frequency.value = freq;
  gain.gain.value = VOLUME * vol;
  src.connect(filter).connect(gain).connect(ctx.destination);
  src.start(t);
}

export const sfx = {
  tick: () => tone(1000, 0.06, { type: 'triangle', vol: 0.9 }),
  park: () => { tone(660, 0.12, { type: 'triangle' }); tone(990, 0.2, { type: 'triangle', delay: 0.09 }); },
  crash: () => { noise(0.35, { vol: 1.4 }); tone(160, 0.3, { type: 'square', vol: 0.35, to: 55 }); },
  boing: () => tone(180, 0.45, { type: 'sine', vol: 0.9, to: 520 }),
  beep: (high) => tone(high ? 880 : 520, high ? 0.35 : 0.14, { type: 'square', vol: 0.3 }),
  pop: () => tone(500, 0.08, { vol: 0.6, to: 950 }),
  count: (p) => tone(600 + 700 * p, 0.05, { type: 'triangle', vol: 0.6 }),
  fanfare: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, i === 3 ? 0.6 : 0.2, { type: 'triangle', vol: 0.8, delay: i * 0.13 })),
};
