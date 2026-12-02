// Démo élève : sa voiture sur une des 3 rues fixes de la phase choisie dans tester.py (1 ou 2).
// « Rejouer » relance le code actuel du fichier (après l'avoir modifié et enregistré).
import { Cancelled, Clock, spaceKey } from './clock.js';
import { CAR_COLORS, esc } from './cars.js';
import { playRace } from './race.js';
import { StreetView } from './street.js';

const clock = new Clock();
const box = document.getElementById('street');
const params = new URLSearchParams(location.search);
let rue = ['1', '2', '3'].includes(params.get('rue')) ? Number(params.get('rue')) : 1;

document.querySelectorAll('#rues button').forEach((b) => {
  b.onclick = () => { rue = Number(b.dataset.rue); history.replaceState(null, '', `?rue=${rue}`); load(); };
});
document.getElementById('replay').onclick = () => load();
addEventListener('click', () => document.activeElement?.blur?.());
addEventListener('keydown', (e) => spaceKey(clock, e));

async function load() {
  clock.cancel();
  document.querySelectorAll('#rues button').forEach((b) => b.classList.toggle('active', Number(b.dataset.rue) === rue));
  let data;
  try {
    data = await (await fetch(`/api/demo?rue=${rue}`)).json();
  } catch (e) {
    box.className = '';
    box.innerHTML = '<div class="card problem"><h2>tester.py est arrêté</h2>Relance « python tester.py » dans le terminal.</div>';
    return;
  }
  if (data.problem) {
    box.className = '';
    box.innerHTML = `<div class="card problem"><pre>${esc(data.problem)}</pre><p>Puis clique sur ↺ Rejouer.</p></div>`;
    return;
  }
  document.getElementById('phase').textContent = `Phase ${data.phase}`;
  const { street, result } = data;
  const view = new StreetView(box, {
    n: street.free.length, color: street.color, laneHeight: 150,
    lanes: [{ id: 'me', name: data.name, color: CAR_COLORS[0] }],
  });
  try {
    await playRace({ view, free: street.free, clock, cars: [{ id: 'me', result }] });
  } catch (e) {
    if (!(e instanceof Cancelled)) throw e;
  }
}

load();
