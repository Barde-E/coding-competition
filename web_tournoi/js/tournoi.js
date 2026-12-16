// Le spectacle au projecteur.
//   Niveau : titre -> pour chaque round : chaque groupe roule -> la rue est dévoilée -> classement.
//   Final : podium (3e, 2e, 1re) -> classement complet.
import { Clock, spaceKey } from './clock.js';
import { CAR_COLORS, carSVG, esc, initials } from './cars.js';
import { playLeaderboard } from './leaderboard.js';
import { playFinal } from './podium.js';
import { playRace } from './race.js';
import { playSharedRace, RoadView } from './road.js';
import { sfx } from './sounds.js';
import { startSnow } from './snow.js';
import { StreetView } from './street.js';

const clock = new Clock();
let snow = { show() {} };
const stage = document.getElementById('stage');
const info = document.getElementById('info');
const groupName = (g) => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[g] || `G${g + 1}`;
let T, names;

const fullscreen = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
document.getElementById('fs').onclick = fullscreen;
addEventListener('click', () => document.activeElement?.blur?.());
addEventListener('keydown', (e) => {
  spaceKey(clock, e);
  if (e.key === 'Enter') clock.proceed();
  if (e.key === 'f' || e.key === 'F') fullscreen();
});

/** Affiche un bouton et attend un clic (ou Entrée / Espace). */
async function button(label, where = stage) {
  where.insertAdjacentHTML('beforeend', `<div class="bottom"><button class="btn primary big">${esc(label)}</button></div>`);
  const box = where.lastElementChild;
  box.querySelector('button').onclick = () => clock.proceed();
  await clock.waitUser();
  box.remove();
}

async function title() {
  snow.show(true);
  stage.innerHTML = `<div class="overlay"><div class="card"><div class="kicker">${esc(T.event.challenge)}</div>
    <h1>${esc(T.title)}</h1><p class="sub">${esc(T.subtitle)}</p></div></div>`;
  info.textContent = T.title;
  await button('Départ ▶', stage.querySelector('.card'));
}

async function race(r, g) {
  const round = T.rounds[r];
  const ids = round.groups[g];
  const several = round.groups.length > 1;
  const lanes = ids.map((id, i) => ({ id, name: names.get(id), color: CAR_COLORS[i % CAR_COLORS.length] }));
  info.textContent = `Niveau ${T.level} · Round ${r + 1}/${T.rounds.length}${several ? ` · Groupe ${groupName(g)}` : ''}`;
  stage.innerHTML = '<div></div>';
  let view;
  if (T.shared) {
    // Voies assez hautes pour les noms, mais pas trop par rapport à la taille des voitures.
    const room = stage.clientHeight - 50;
    const slotPx = (stage.clientWidth - 240) / (round.free.length + 1.2);
    view = new RoadView(stage.firstChild, {
      n: round.free.length, color: round.color, lanes,
      // Panneau « places libres » à l'entrée : allumé au niveau 3 (nombre exact), éteint au niveau 4.
      sign: T.level === 3 ? String(round.free.filter(Boolean).length) : '--',
      laneHeight: Math.max(44, Math.min(110, Math.floor(room / (ids.length + 1.15)), Math.round(slotPx * 1.6))),
    });
  } else {
    // Points des groupes précédents (même couleur que leur voiture) : plein = garé, creux = accident.
    const summary = g === 0 ? null : round.groups.slice(0, g).flatMap((gIds) => gIds.map((id, i) => ({
      slot: round.results[id].slot, crash: round.results[id].crash, color: CAR_COLORS[i % CAR_COLORS.length],
    })));
    const room = stage.clientHeight - 40 - 30 - (summary ? 40 : 0);
    view = new StreetView(stage.firstChild, {
      n: round.free.length, color: round.color, summary, lanes,
      laneHeight: Math.max(60, Math.min(130, Math.floor(room / ids.length) - 8)),
    });
  }

  stage.insertAdjacentHTML('beforeend', `<div class="overlay dim"><div class="card">
    <div class="kicker">Niveau ${T.level} · Round ${r + 1}/${T.rounds.length}</div><h1>${several ? `Groupe ${groupName(g)}` : 'C\'est parti !'}</h1>
    <div class="names">${lanes.map((l) => `<span class="chip">${carSVG(l.color, initials(l.name))}${esc(l.name)}</span>`).join('')}</div>
    <div class="countdown"></div></div></div>`);
  await clock.wait(1500);
  const box = stage.querySelector('.countdown');
  for (const t of ['3', '2', '1', 'Partez !']) {
    box.textContent = t;
    box.classList.remove('tick'); void box.offsetWidth; box.classList.add('tick');
    sfx.beep(t.length > 1);
    await clock.wait(t.length > 1 ? 600 : 750);
  }
  stage.querySelector('.overlay').remove();

  const play = T.shared ? playSharedRace : playRace;
  await play({ view, free: round.free, clock, step: T.speed * 1000,
               cars: ids.map((id) => ({ id, result: round.results[id] })) });
  await clock.wait(1500);
}

/** Une fois que tous les groupes ont traversé la rue : ce qu'elle contenait.
 *  Niveau 3 : le panneau l'affichait déjà, on passe directement au classement. */
async function reveal(r) {
  if (T.level === 3) { await button('Classement ▶'); return; }
  const [lead, big, small] = T.rounds[r].reveal;
  stage.insertAdjacentHTML('beforeend', `<div class="overlay dim"><div class="card">
    <div class="kicker">Round ${r + 1}/${T.rounds.length}</div><p class="lead">${esc(lead)}</p>
    <h1 class="reveal">${esc(big)}</h1><p class="sub">${esc(small)}</p></div></div>`);
  await button('Classement ▶', stage.querySelector('.overlay .card'));
}

async function board(r) {
  const round = T.rounds[r];
  const last = r === T.rounds.length - 1;
  snow.show(true);
  info.textContent = `Niveau ${T.level} · Round ${r + 1}/${T.rounds.length}`;
  // Ce classement est montré : le classement final comptera ce niveau jusqu'à ce round.
  fetch(`/api/progression?round=${r + 1}`).catch(() => {});
  const prev = r === 0 ? T.players.map((p) => ({ id: p.id, points: 0, crashes: 0 })) : T.rounds[r - 1].standings;
  stage.innerHTML = '';
  await playLeaderboard(stage, {
    title: last ? `Classement du niveau ${T.level}` : `Round ${r + 1}/${T.rounds.length}`,
    names, prev, next: round.standings, gains: round.results, clock, final: last,
  });
  if (!last) await button(`Round ${r + 2}/${T.rounds.length} ▶`);
}

async function main() {
  T = await (await fetch('/api/tournoi')).json();
  document.title = T.event.title;
  document.querySelector('.brand').textContent = T.event.title;
  if (T.event.snow) { snow = startSnow(); document.body.classList.add('noel'); }   // neige, cadeaux, Grand Bazar
  names = new Map(T.players.map((p) => [p.id, p.name]));
  if (T.final) {
    info.textContent = 'Classement final';
    await playFinal(stage, T, clock, button);
    return;
  }
  await title();
  for (let r = 0; r < T.rounds.length; r++) {
    for (let g = 0; g < T.rounds[r].groups.length; g++) await race(r, g);
    await reveal(r);
    await board(r);
  }
}

main();
