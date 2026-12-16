// Classement final : podium dévoilé place par place (3e, 2e, puis 1re), puis le classement complet.
// Ex aequo (même total de points) = même rang, et les rangs se suivent sans trou :
// trois premiers ex aequo montent ensemble sur la 1re marche (« Alice, Bob et Chloé »),
// le suivant est 2e.
import { esc } from './cars.js';
import { confetti } from './leaderboard.js';
import { sfx } from './sounds.js';

const noel = () => document.body.classList.contains('noel');

/** ["Alice"] -> "Alice" ; ["Alice", "Bob"] -> "Alice et Bob" ; 3 noms -> "Alice, Bob et Chloé". */
export function joinNames(list) {
  return list.length < 2 ? list.join('') : `${list.slice(0, -1).join(', ')} et ${list[list.length - 1]}`;
}

export async function playFinal(stage, T, clock, button) {
  const names = new Map(T.players.map((p) => [p.id, p.name]));
  stage.innerHTML = `<div class="podium-page"><h2>🏆 Classement final</h2><div class="podium">
    ${[2, 1, 3].map((r) => `<div class="step s${r}"><div class="who"></div><div class="block">${r}</div></div>`).join('')}
    </div></div>`;
  const page = stage.firstChild;

  for (const rank of [3, 2, 1]) {
    const winners = T.standings.filter((s) => s.rank === rank);
    const step = page.querySelector(`.step.s${rank}`);
    if (!winners.length) { step.classList.add('empty'); continue; }
    await button(`${rank === 1 ? '1re' : `${rank}e`} place ▶`, page);
    step.classList.add('drum');                       // roulement de tambour
    for (let k = 0; k < 16; k++) { sfx.count(k / 16); await clock.wait(110); }
    step.classList.remove('drum');
    const many = winners.length > 3 ? ' many' : '';
    step.querySelector('.who').innerHTML = `<div class="winner${many}">
      ${esc(joinNames(winners.map((s) => names.get(s.id))))}<small>${winners[0].points} ${noel() ? 'cadeaux' : 'points'}</small></div>`;
    step.classList.add('shown');
    if (rank === 1) { confetti(); sfx.fanfare(); } else sfx.park();
  }
  await button('Classement complet ▶', page);
  showTable(stage, T, names);
}

function showTable(stage, T, names) {
  const rows = T.standings;
  const half = rows.length > 16 ? Math.ceil(rows.length / 2) : rows.length;
  const medal = (rank) => (rank <= 3 ? ['gold', 'silver', 'bronze'][rank - 1] : '');
  // Une colonne par niveau joué ; un niveau arrêté en cours de route indique ses rounds.
  const head = T.levels.map((k) => `<th>Niveau ${k.level}${k.played < k.total
    ? `<small>${k.played}/${k.total} rounds</small>` : ''}</th>`).join('');
  const table = (list) => `<table class="final-table">
    <thead><tr><th></th><th>Nom</th>${head}<th>${noel() ? 'Cadeaux 🎁' : 'Total'}</th></tr></thead>
    <tbody>${list.map((s) => `<tr class="${medal(s.rank)}"><td>${s.rank}</td><td>${esc(names.get(s.id))}</td>
      ${T.levels.map((k) => `<td>${s.levels[k.level] ?? '–'}</td>`).join('')}<td>${s.points}</td></tr>`).join('')}</tbody></table>`;
  stage.innerHTML = `<div class="final-page"><h2>Classement final</h2>
    <div class="tables">${table(rows.slice(0, half))}${half < rows.length ? table(rows.slice(half)) : ''}</div></div>`;
}
