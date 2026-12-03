// Rejoue une course solo déjà calculée (niveaux 1 et 2, et la démo) : une voie par voiture.
//   cars: [{ id, result: {outcome, slot, points, label} }]   step: ms par place
import { sfx } from './sounds.js';

export async function playRace({ view, free, cars, clock, step = 1000 }) {
  const n = free.length;
  const active = new Set(cars.map((c) => c.id));
  const result = new Map(cars.map((c) => [c.id, c.result]));

  await clock.wait(250);
  view.moveCars([...active], 1, step * 0.5);
  await clock.wait(step * 0.5);

  for (let slot = 1; slot <= n; slot++) {
    const fast = active.size === 0;          // tout le monde est arrêté : on dévoile vite la fin
    const t = fast ? 200 : step;

    // 1. on découvre la place pour tout le monde
    view.setCurrent(slot);
    view.reveal(slot, free[slot - 1]);
    if (!fast) sfx.tick();
    await clock.wait(t * 0.3);
    if (fast) continue;

    // 2. toutes les voitures décident en même temps
    const sounds = new Set();
    for (const id of [...active]) {
      const res = result.get(id);
      if (res.slot !== slot) continue;
      if (res.outcome === 'parked') { view.park(id, slot, res.points, t * 0.3); sounds.add('park'); }
      if (res.outcome === 'crash_occupied') { view.crashOccupied(id, slot, t * 0.3); sounds.add('crash'); }
      if (res.outcome === 'error') { view.error(id, res.label || 'Erreur'); sounds.add('boing'); }
      active.delete(id);
    }
    if (sounds.size) setTimeout(() => sounds.forEach((s) => sfx[s]()), t * 0.2);
    await clock.wait(t * 0.3);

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
