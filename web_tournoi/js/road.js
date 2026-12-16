// Rue partagée (niveaux 3 et 4) : une seule rangée de places en haut,
// une voie de circulation par voiture en dessous (séparées par des traitillés).
import { animate } from './clock.js';
import { boomSVG, carSVG, esc, initials, neighbourSVG } from './cars.js';
import { sfx } from './sounds.js';

const START = 0.6;      // largeur de la zone de départ (en places)
const WALL = 0.6;       // largeur du mur (en places)
const CAR = 0.94;       // longueur d'une voiture (en places)
const TILT = -28;       // angle (degrés) d'une voiture qui veut se garer

export class RoadView {
  /** opts: { n, lanes: [{id, name, color}], laneHeight, color (des « ? »),
   *         sign : texte du panneau « places libres » ('--' = éteint ; null = pas de panneau) } */
  constructor(root, { n, lanes, laneHeight = 80, color = '#4da3ff', sign = null }) {
    this.n = n;
    this.laneH = laneHeight;
    this.bayH = Math.round(laneHeight * 1.15);
    const U = START + n + WALL;
    this.pct = (units) => (units / U) * 100;
    const cols = `grid-template-columns:${START}fr repeat(${n}, 1fr) ${WALL}fr`;

    root.className = 'street road';
    root.style.cssText = `--lane-h:${laneHeight}px; --bay-h:${this.bayH}px; --car-h:${Math.round(laneHeight * 0.55)}px;
      --q:${color}; --car-w-pct:${this.pct(CAR)}`;
    root.innerHTML = `
      <div class="row numbers"><div class="name-cell"></div><div class="track"><div class="grid" style="${cols}">
        <div></div>${Array.from({ length: n }, (_, i) => `<div>${i + 1}</div>`).join('')}<div></div></div></div></div>
      <div class="row roadway">
        <div class="name-cell"><div class="bay-label">${sign === null ? 'P'
          : `<div class="sign${sign === '--' ? ' off' : ''}"><small>places libres</small><b>${esc(sign)}</b></div>`}</div>${lanes.map((l) => `<div class="lane-name">
          <span class="swatch" style="background:${l.color}"></span><span class="pname">${esc(l.name)}</span></div>`).join('')}</div>
        <div class="track">
          <div class="bays grid" style="${cols}"><div></div>${'<div class="bay">?</div>'.repeat(n)}<div></div></div>
          ${'<div class="lane-strip"></div>'.repeat(lanes.length)}
          <div class="wall" style="width:${this.pct(WALL)}%"></div>
          ${lanes.map((l, j) => `<div class="car" data-id="${esc(l.id)}" style="--glow:${l.color}; left:${this.pct(START / 2)}%; top:${this.yLane(j)}px">
            <div class="body">${carSVG(l.color, initials(l.name))}</div><div class="boom">${boomSVG()}</div><div class="badge"></div></div>`).join('')}
        </div>
      </div>`;

    this.numbers = [...root.querySelectorAll('.numbers .grid > div')];
    this.bays = [...root.querySelectorAll('.bay')];
    this.wall = root.querySelector('.roadway .wall');
    this.track = root.querySelector('.roadway .track');
    this.cars = new Map();
    root.querySelectorAll('.roadway .car').forEach((el, j) => this.cars.set(el.dataset.id, {
      el, body: el.querySelector('.body'), badge: el.querySelector('.badge'), lane: j,
      x: this.pct(START / 2), y: this.yLane(j), deg: 0,
    }));
  }

  xSlot(slot) { return this.pct(START + slot - 0.5); }
  yLane(j) { return this.bayH + (j + 0.5) * this.laneH; }

  // --- déplacements de base ---
  _move(car, x, y, ms, easing = 'cubic-bezier(.45,.05,.35,1)') {
    car.el.classList.add('moving');
    animate(car.el, [{ left: `${car.x}%`, top: `${car.y}px` }, { left: `${x}%`, top: `${y}px` }], ms, easing)
      .finished.then(() => car.el.classList.remove('moving')).catch(() => {});
    car.x = x; car.y = y;
  }

  _turn(car, deg, ms) {
    animate(car.body, [{ transform: `rotate(${car.deg}deg)` }, { transform: `rotate(${deg}deg)` }], ms)
      .finished.then(() => { if (deg === 0) car.body.style.transform = ''; }).catch(() => {});
    car.deg = deg;
  }

  setCurrent(slot) {
    this.numbers.forEach((el, i) => el.classList.toggle('cur', i === slot));
    this.bays.forEach((b, i) => b.classList.toggle('cur', i + 1 === slot));
  }

  reveal(slot, free) {
    const bay = this.bays[slot - 1];
    if (!bay || bay.classList.contains('free') || bay.classList.contains('occ')) return;
    bay.className = `bay flip ${free ? 'free' : 'occ'}`;
    bay.innerHTML = `<div class="in">${free ? 'P' : neighbourSVG()}</div>`;
  }

  moveCars(ids, slot, ms) {
    ids.forEach((id) => { const car = this.cars.get(id); this._move(car, this.xSlot(slot), this.yLane(car.lane), ms); });
  }

  moveToWall(ids, ms) {
    for (const id of ids) {
      const car = this.cars.get(id);
      const carPct = (car.el.offsetWidth / this.track.clientWidth) * 100;
      this._move(car, this.pct(START + this.n) - carPct * 0.42, car.y, ms, 'cubic-bezier(.5,0,1,1)');
    }
  }

  // --- se garer ---
  /** Les voitures qui veulent se garer avancent un peu de travers, le nez vers le haut. */
  tilt(ids, ms) {
    for (const id of ids) {
      const car = this.cars.get(id);
      this._move(car, car.x + this.pct(0.12), this.yLane(car.lane) - this.laneH * 0.2, ms, 'ease-out');
      this._turn(car, TILT, ms);
    }
  }

  /** Retour dans sa voie (tirage au sort perdu). */
  straighten(ids, slot, ms) {
    for (const id of ids) {
      const car = this.cars.get(id);
      this._move(car, this.xSlot(slot), this.yLane(car.lane), ms);
      this._turn(car, 0, ms);
    }
  }

  /** Halo de couleur autour d'une seule voiture (null = aucune). */
  glow(id) { this.cars.forEach((car, key) => car.el.classList.toggle('glow', key === id)); }

  park(id, slot, points, ms) {
    const car = this.cars.get(id);
    car.el.classList.add('lift');
    if (car.deg === 0) this._turn(car, TILT, ms * 0.3);
    this._move(car, this.xSlot(slot), this.bayH / 2, ms, 'ease-in-out');
    setTimeout(() => this._turn(car, 0, ms * 0.5), ms * 0.5);
    setTimeout(() => { car.el.classList.add('parked'); this.badge(id, `+${points}`, 'ok'); }, ms);
  }

  crashOccupied(id, slot, ms) {
    const car = this.cars.get(id);
    car.el.classList.add('lift');
    this._turn(car, TILT, ms * 0.5);
    this._move(car, this.xSlot(slot), this.yLane(car.lane) - this.laneH * 0.45, ms * 0.6, 'cubic-bezier(.6,0,1,1)');
    setTimeout(() => car.el.classList.add('crash', 'boom-on'), ms * 0.6);
  }

  error(id, label) {
    this.cars.get(id).el.classList.add('error');
    this.badge(id, `⚠️ ${label}`, 'warn', true);
  }

  crashWall(id) {
    this.cars.get(id).el.classList.add('wall', 'boom-on');
    this.wall.classList.add('shake');
  }

  badge(id, text, kind, above = false) {
    const { badge } = this.cars.get(id);
    badge.textContent = text;
    badge.className = `badge ${kind}${above ? ' above' : ''} pop`;
  }

  clearBadges(ids) { ids.forEach((id) => { this.cars.get(id).badge.className = 'badge'; }); }
}

/** Tirage au sort : le halo passe d'une voiture à l'autre, ralentit et s'arrête sur `winner`. */
async function drawLots(view, ids, winner, clock) {
  const m = ids.length;
  const first = Math.floor(Math.random() * m);
  let steps = 2 * m + ((ids.indexOf(winner) - first + m) % m);
  while (steps < 12) steps += m;
  for (let k = 0; k <= steps; k++) {
    view.glow(ids[(first + k) % m]);
    sfx.tick();
    await clock.wait(k === steps ? 0 : 55 + 420 * (k / steps) ** 2.2);
  }
  sfx.pop();
  await clock.wait(600);
  view.glow(null);
}

/** Rejoue une course partagée déjà calculée. cars: [{ id, result }] ; step : ms par place. */
export async function playSharedRace({ view, free, cars, clock, step = 1000 }) {
  const n = free.length;
  const active = new Set(cars.map((c) => c.id));
  const result = new Map(cars.map((c) => [c.id, c.result]));

  await clock.wait(250);
  view.moveCars([...active], 1, step * 0.5);
  await clock.wait(step * 0.5);

  for (let slot = 1; slot <= n; slot++) {
    const fast = active.size === 0;          // tout le monde est arrêté : on dévoile vite la fin
    const t = fast ? 200 : step;

    // 1. on découvre la place
    view.setCurrent(slot);
    view.reveal(slot, free[slot - 1]);
    if (!fast) sfx.tick();
    await clock.wait(t * 0.3);
    if (fast) continue;

    // 2. les décisions : erreurs, accidents, et celles qui veulent cette place libre
    const stopping = [...active].filter((id) => result.get(id).slot === slot);
    const wanting = [...active].filter((id) => {
      const res = result.get(id);
      return (res.outcome === 'parked' && res.slot === slot) || (res.missed || []).includes(slot);
    });
    const winner = wanting.find((id) => result.get(id).slot === slot);
    let sound = null;
    for (const id of stopping) {
      const res = result.get(id);
      if (res.outcome === 'error') { view.error(id, res.label || 'Erreur'); sound = 'boing'; }
      if (res.outcome === 'crash_occupied') { view.crashOccupied(id, slot, t * 0.4); sound = 'crash'; }
    }
    if (sound) setTimeout(() => sfx[sound](), t * 0.25);

    if (wanting.length > 1) {                // plusieurs voitures : tirage au sort
      view.tilt(wanting, 450);
      await clock.wait(550);
      await drawLots(view, wanting, winner, clock);
      view.park(winner, slot, result.get(winner).points, 700);
      view.straighten(wanting.filter((id) => id !== winner), slot, 500);   // les autres reprennent leur voie
      setTimeout(() => sfx.park(), 500);
      await clock.wait(800);
    } else if (wanting.length === 1) {       // une seule voiture : elle se gare
      view.park(winner, slot, result.get(winner).points, t * 0.4);
      setTimeout(() => sfx.park(), t * 0.3);
      await clock.wait(t * 0.4);
    } else {
      await clock.wait(t * 0.3);
    }
    stopping.forEach((id) => active.delete(id));

    // 3. les autres avancent
    if (active.size) {
      if (slot < n) view.moveCars([...active], slot + 1, t * 0.4);
      else view.moveToWall([...active], t * 0.4);
    }
    await clock.wait(t * 0.4);
  }

  view.setCurrent(null);
  if (active.size) {
    active.forEach((id) => view.crashWall(id));
    sfx.crash();
  }
  await clock.wait(active.size ? 900 : 300);
}
