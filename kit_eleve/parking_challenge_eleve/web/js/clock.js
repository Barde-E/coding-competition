// Timing shared by every animation: pausable, cancellable waits and "wait for a click".
export class Cancelled extends Error {}

export class Clock {
  constructor() {
    this.gen = 0;
    this.paused = false;
    this.frozen = [];
    this.userWaits = [];
    this.badge = null;
  }

  get waitingUser() { return this.userWaits.length > 0; }

  pause() {
    if (this.paused) return;
    this.paused = true;
    this.frozen = document.getAnimations().filter((a) => a.playState === 'running');
    this.frozen.forEach((a) => a.pause());
    this.badge = document.body.appendChild(Object.assign(document.createElement('div'), { className: 'paused', textContent: '⏸ Pause' }));
  }

  resume() {
    if (!this.paused) return;
    this.paused = false;
    this.frozen.forEach((a) => { try { a.play(); } catch (e) { /* removed */ } });
    this.frozen = [];
    this.badge?.remove();
  }

  toggle() { this.paused ? this.resume() : this.pause(); }

  /** Abort everything currently waiting (demo: replay). */
  cancel() {
    this.gen++;
    const waits = this.userWaits; this.userWaits = [];
    waits.forEach((w) => w.reject(new Cancelled()));
    this.resume();
  }

  /** Calls fn(progress 0..1) every frame during `ms` of playing time (pauses not counted). */
  tween(ms, fn = () => {}) {
    const gen = this.gen;
    return new Promise((resolve, reject) => {
      let elapsed = 0, last = performance.now();
      const tick = (now) => {
        if (gen !== this.gen) return reject(new Cancelled());
        if (!this.paused) elapsed += now - last;
        last = now;
        const t = Math.min(1, elapsed / ms);
        fn(t);
        if (t < 1) requestAnimationFrame(tick); else resolve();
      };
      requestAnimationFrame(tick);
    });
  }

  wait(ms) { return this.tween(ms); }

  waitUser() { return new Promise((resolve, reject) => this.userWaits.push({ resolve, reject })); }
  proceed() {
    const waits = this.userWaits; this.userWaits = [];
    waits.forEach((w) => w.resolve());
  }
}

/** Web animation that keeps its final state (paused together with the clock). */
export function animate(el, keyframes, ms, easing = 'ease-in-out') {
  const anim = el.animate(keyframes, { duration: Math.max(1, ms), easing, fill: 'forwards' });
  anim.finished.then(() => { try { anim.commitStyles(); anim.cancel(); } catch (e) { /* removed */ } }).catch(() => {});
  return anim;
}

/** Space = press the waiting button, otherwise pause / resume. */
export function spaceKey(clock, e) {
  if (e.code !== 'Space') return;
  e.preventDefault();
  if (clock.waitingUser && !clock.paused) clock.proceed(); else clock.toggle();
}
