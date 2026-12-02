// The street: slot numbers, optional summary of earlier groups, one lane per car.
import { animate } from './clock.js';
import { boomSVG, carSVG, esc, initials, neighbourSVG } from './cars.js';

const START = 0.6;      // width of the start zone, in slot units
const WALL = 0.6;       // width of the wall, in slot units
const CAR = 0.94;       // car length, in slot units
const ROAD_Y = 75, BAY_Y = 27;   // vertical positions (% of the lane)

export class StreetView {
  /**
   * opts: { n, lanes: [{id, name, color}], laneHeight, color (of the "?"),
   *         summary: [{slot, color, crash}] for earlier groups (or null) }
   */
  constructor(root, { n, lanes, laneHeight = 96, color = '#4da3ff', summary = null }) {
    this.n = n;
    this.lanes = new Map();
    const U = START + n + WALL;
    this.pct = (units) => (units / U) * 100;
    const cols = `grid-template-columns:${START}fr repeat(${n}, 1fr) ${WALL}fr`;

    root.className = 'street';
    root.style.cssText = `--lane-h:${laneHeight}px; --q:${color}; --car-w-pct:${this.pct(CAR)}; --wall-pct:${this.pct(WALL)}%`;

    let html = `<div class="row numbers"><div class="name-cell"></div><div class="track"><div class="grid" style="${cols}">
      <div></div>${Array.from({ length: n }, (_, i) => `<div>${i + 1}</div>`).join('')}<div></div></div></div></div>`;
    if (summary) {
      const dots = (slot) => summary.filter((s) => s.slot === slot)
        .map((s) => `<span class="dot${s.crash ? ' crash' : ''}" style="--c:${s.color}"></span>`).join('');
      html += `<div class="row summary"><div class="name-cell"></div><div class="track"><div class="grid" style="${cols}">
        <div></div>${Array.from({ length: n }, (_, i) => `<div>${dots(i + 1)}</div>`).join('')}<div>${dots(n + 1)}</div>
        </div></div></div>`;
    }
    for (const lane of lanes) {
      html += `<div class="row lane${lane.name.length > 9 ? ' long' : ''}" data-id="${esc(lane.id)}">
        <div class="name-cell" title="${esc(lane.name)}"><span class="swatch" style="background:${lane.color}"></span><span class="pname">${esc(lane.name)}</span></div>
        <div class="track">
          <div class="bays grid" style="${cols}"><div></div>${'<div class="bay">?</div>'.repeat(n)}<div></div></div>
          <div class="wall" style="width:${this.pct(WALL)}%"></div>
          <div class="car" style="left:${this.pct(START / 2)}%; top:${ROAD_Y}%">
            <div class="body">${carSVG(lane.color, initials(lane.name))}</div>
            <div class="boom">${boomSVG()}</div><div class="badge"></div>
          </div>
        </div></div>`;
    }
    root.innerHTML = html;

    this.numbers = [...root.querySelectorAll('.numbers .grid > div')];
    for (const el of root.querySelectorAll('.lane')) {
      this.lanes.set(el.dataset.id, {
        el, car: el.querySelector('.car'), badge: el.querySelector('.badge'),
        bays: [...el.querySelectorAll('.bay')], wall: el.querySelector('.wall'),
        track: el.querySelector('.track'), x: this.pct(START / 2),
      });
    }
    const track = root.querySelector('.track');
    new ResizeObserver(() => root.style.setProperty('--unit-px', `${track.clientWidth / U}px`)).observe(track);
  }

  xSlot(slot) { return this.pct(START + slot - 0.5); }

  setCurrent(slot) {
    this.numbers.forEach((el, i) => el.classList.toggle('cur', i === slot));
    for (const lane of this.lanes.values()) lane.bays.forEach((b, i) => b.classList.toggle('cur', i + 1 === slot));
  }

  reveal(slot, free) {
    for (const lane of this.lanes.values()) {
      const bay = lane.bays[slot - 1];
      if (!bay || bay.classList.contains('free') || bay.classList.contains('occ')) continue;
      bay.className = `bay flip ${free ? 'free' : 'occ'}`;
      bay.innerHTML = `<div class="in">${free ? 'P' : neighbourSVG()}</div>`;
    }
  }

  revealAll(free) { free.forEach((f, i) => this.reveal(i + 1, f)); }

  _move(lane, to, ms, easing) {
    lane.car.classList.add('moving');
    animate(lane.car, [{ left: `${lane.x}%` }, { left: `${to}%` }], ms, easing)
      .finished.then(() => lane.car.classList.remove('moving')).catch(() => {});
    lane.x = to;
  }

  moveCars(ids, slot, ms) {
    ids.forEach((id) => this._move(this.lanes.get(id), this.xSlot(slot), ms, 'cubic-bezier(.45,.05,.35,1)'));
  }

  moveToWall(ids, ms) {
    for (const id of ids) {
      const lane = this.lanes.get(id);
      const carPct = (lane.car.offsetWidth / lane.track.clientWidth) * 100;
      this._move(lane, this.pct(START + this.n) - carPct * 0.42, ms, 'cubic-bezier(.5,0,1,1)');
    }
  }

  _badge(lane, text, kind, above = false) {
    lane.badge.textContent = text;
    lane.badge.className = `badge ${kind}${above ? ' above' : ''} pop`;
  }

  park(id, slot, points, ms) {
    const lane = this.lanes.get(id);
    const x = `${this.xSlot(slot)}%`;
    animate(lane.car, [{ left: x, top: `${ROAD_Y}%` }, { left: x, top: `${BAY_Y}%` }], ms, 'ease-out')
      .finished.then(() => { lane.car.classList.add('parked'); this._badge(lane, `+${points}`, 'ok'); }).catch(() => {});
  }

  crashOccupied(id, slot, ms) {
    const lane = this.lanes.get(id);
    const x = `${this.xSlot(slot)}%`;
    animate(lane.car, [{ left: x, top: `${ROAD_Y}%` }, { left: x, top: `${BAY_Y + 14}%` }], ms * 0.6, 'cubic-bezier(.6,0,1,1)')
      .finished.then(() => lane.car.classList.add('crash', 'boom-on')).catch(() => {});
  }

  error(id, label) {
    const lane = this.lanes.get(id);
    lane.car.classList.add('error');
    this._badge(lane, `⚠️ ${label}`, 'warn', true);
  }

  crashWall(id) {
    const lane = this.lanes.get(id);
    lane.car.classList.add('wall', 'boom-on');
    lane.wall.classList.add('shake');
  }
}
