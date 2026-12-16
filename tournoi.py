"""Le tournoi (enseignant·e) : calcule toutes les courses d'un niveau, puis les rejoue au projecteur.

    python3 tournoi.py                       demande 1, 2, 3, 4 ou final
                                             niveau K : soumissions/niveauK/ -> resultats/niveauK.json
                                             final    : additionne resultats/
    python3 tournoi.py soumissions_exemple   essai : tous les niveaux lisent ce dossier -> resultats_essai/
Options : --config fichier.py   --port 8800   --sans-navigateur

Tout est calculé AVANT l'animation : le navigateur ne fait que rejouer les résultats.
Il signale chaque round montré, pour que le classement final s'arrête là où la classe s'est arrêtée.
Le moteur (règles, exécution isolée du code élève, vérification) est celui du kit élève,
kit_eleve/parking_challenge_eleve/parking/ : une seule version du code.
"""
from __future__ import annotations

import argparse
import json
import random
import runpy
import sys
import threading
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from typing import Any, Dict, List, Tuple

HERE = Path(__file__).resolve().parent
KIT = HERE / "kit_eleve" / "parking_challenge_eleve"
sys.path.insert(0, str(KIT))
sys.dont_write_bytecode = True          # pas de __pycache__ dans le kit élève

from parking.check import check                                              # noqa: E402
from parking.rules import (LEVELS, drive, is_shared, random_street,          # noqa: E402
                           split_groups, standings, street_with_free)
from parking.runner import TIMEOUT, StrategyRunner                           # noqa: E402
from parking.server import WEB_DIR, serve, wait_forever                      # noqa: E402

CHALLENGE = "Ça passe ou ça gare"
ROUND_COLORS = ["#4da3ff", "#b26bff", "#2fd2b0", "#ff8a3d", "#ff6ec7", "#ffcc4d", "#8be04e", "#ff5a5f"]


class ConfigError(Exception):
    pass


# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------

def load_config(path: Path) -> Dict[str, Any]:
    try:
        values = runpy.run_path(str(path))
    except FileNotFoundError:
        raise ConfigError(f"Fichier de configuration introuvable : {path}")
    except Exception as e:  # noqa: BLE001
        raise ConfigError(f"{Path(path).name} : {type(e).__name__} : {e}")
    size = values.get("VOITURES_PAR_GROUPE", 8)
    if not isinstance(size, int) or not 1 <= size <= 12:
        raise ConfigError("VOITURES_PAR_GROUPE doit être un nombre entier entre 1 et 12.")
    speed = values.get("SECONDES_PAR_PLACE", 1.6)
    if not isinstance(speed, (int, float)) or not 0.2 <= speed <= 5:
        raise ConfigError("SECONDES_PAR_PLACE doit être un nombre entre 0.2 et 5.")
    title, snow = values.get("TITRE", "Tournoi"), values.get("NEIGE", False)
    if not isinstance(title, str) or not isinstance(snow, bool):
        raise ConfigError('TITRE doit être un texte entre guillemets et NEIGE doit valoir True ou False.')
    teams = values.get("EQUIPES", False)
    if not isinstance(teams, bool):
        raise ConfigError("EQUIPES doit valoir True (par équipes) ou False (individuel).")
    config = {"group_size": size, "speed": float(speed), "seed": values.get("GRAINE", 2026), "teams": teams,
              "event": {"title": title, "challenge": CHALLENGE, "snow": snow}}
    for level in LEVELS:
        spec = values.get(f"NIVEAU_{level}")
        if not isinstance(spec, dict):
            raise ConfigError(f"NIVEAU_{level} manquant (voir CONFIG_TOURNOI.py).")
        config[level] = _level_config(level, spec)
    return config


def _level_config(level: int, spec: Dict[str, Any]) -> Dict[str, Any]:
    where = f"NIVEAU_{level}"
    n = spec.get("longueur")
    if not isinstance(n, int) or not 2 <= n <= 60:
        raise ConfigError(f'{where} : "longueur" doit être un nombre entier entre 2 et 60.')
    if level == 2:
        probas = spec.get("probas")
        if not isinstance(probas, (list, tuple)) or not probas:
            raise ConfigError(f'{where} : "probas" doit être une liste, par ex. [0.2, 0.9, 0.5].')
    else:
        rounds = spec.get("rounds")
        if not isinstance(rounds, int) or rounds < 1:
            raise ConfigError(f'{where} : "rounds" doit être un nombre entier ≥ 1.')
        probas = [spec.get("proba")] * rounds if level != 3 else []
    if not all(isinstance(p, (int, float)) and 0 < p < 1 for p in probas):
        raise ConfigError(f"{where} : une probabilité doit être entre 0 et 1, par ex. 0.3.")
    cfg = {"length": n, "probas": [float(p) for p in probas], "rounds": len(probas)}
    if level == 3:
        free = spec.get("libres")
        if not (isinstance(free, (list, tuple)) and len(free) == 2 and all(isinstance(k, int) for k in free)
                and 1 <= free[0] <= free[1] <= n):
            raise ConfigError(f'{where} : "libres" doit être (min, max), avec 1 ≤ min ≤ max ≤ longueur.')
        cfg.update(free_range=tuple(free), rounds=spec["rounds"])
    return cfg


def config_warnings(config: Dict[str, Any], level: int) -> List[str]:
    """Réglages qui marchent mais qui sont sûrement une erreur."""
    cfg, size = config[level], config["group_size"]
    if level == 3 and cfg["free_range"][0] < size:
        return [f"⚠️  NIVEAU_3 : parfois moins de places libres ({cfg['free_range'][0]}) que de voitures ({size})."]
    if level == 4 and cfg["length"] * cfg["probas"][0] < size + 2:
        return [f"⚠️  NIVEAU_4 : en moyenne {cfg['length'] * cfg['probas'][0]:g} places libres "
                f"pour {size} voitures : augmentez la longueur ?"]
    return []


def tenths(p: float) -> str:
    """0.3 -> "3", 0.75 -> "7,5" (pour « 3 places libres sur 10 »)."""
    return f"{p * 10:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def cars_text(sizes: List[int]) -> str:
    """Tailles des groupes -> « 10 voitures » ou « 9 ou 10 voitures » (le nombre annoncé aux élèves)."""
    sizes = sorted(set(sizes))
    numbers = " ou ".join(str(k) for k in sizes) if sizes else "0"
    return f"{numbers} voiture{'s' if sizes and sizes[-1] > 1 else ''}"


def level_texts(config: Dict[str, Any], level: int, sizes: List[int]) -> Tuple[str, str]:
    """(titre, sous-titre) du niveau, rappel de ce que savaient les élèves.

    sizes = tailles des groupes (niveaux 3 et 4 : le nombre de voitures par rue, annoncé aux élèves).
    """
    cars = cars_text(sizes)
    if level == 1:
        return "Une voiture par rue", f"En moyenne {tenths(config[1]['probas'][0])} places libres sur 10"
    if level == 2:
        return "Une voiture par rue", "Des rues parfois vides, parfois pleines"
    if level == 3:
        return "Rue partagée", f"{cars} par rue · on connaît le nombre de places libres"
    return "Rue partagée", f"{cars} par rue · en moyenne {tenths(config[4]['probas'][0])} places libres sur 10"


def make_streets(config: Dict[str, Any], level: int) -> List[Dict[str, Any]]:
    """Les rues du niveau, toujours les mêmes pour la même GRAINE."""
    cfg, streets = config[level], []
    for r in range(cfg["rounds"]):
        rng = random.Random(f"{config['seed']}-niveau{level}-rue{r + 1}")
        n = cfg["length"]
        if level == 3:
            free = street_with_free(n, rng.randint(*cfg["free_range"]), rng)
            reveal = ["Cette rue contenait", f"{sum(free)} places libres", f"sur {n} places"]
        else:
            p = cfg["probas"][r]
            free = random_street(n, p, rng)
            reveal = ["Cette rue contenait en moyenne", f"{tenths(p)} places libres sur 10",
                      f"(ici : {sum(free)} places libres sur {n})"]
        streets.append({"free": free, "reveal": reveal, "color": ROUND_COLORS[r % len(ROUND_COLORS)]})
    return streets


# ----------------------------------------------------------------------------
# Participants
# ----------------------------------------------------------------------------

def find_submissions(folder: Path) -> List[Path]:
    """Tous les .py du dossier (sous-dossiers compris), sauf ceux qui commencent par _ ou ."""
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return [p for p in sorted(folder.rglob("*.py"))
            if not any(x.startswith((".", "_")) for x in p.relative_to(folder).parts)]


def load_players(folder: Path, level: int, timeout: float = TIMEOUT,
                 teams: bool = False) -> Tuple[List[Dict], List[str]]:
    """Vérifie chaque fichier (la fonction niveauK existe-t-elle ?) et donne un id à chaque élève
    (ou équipe)."""
    folder = Path(folder)
    files = find_submissions(folder)
    with ThreadPoolExecutor(max_workers=8) as pool:
        reports = list(pool.map(lambda p: check(p, [level], try_calls=False, timeout=timeout, teams=teams), files))
    players, problems = [], []
    for path, report in zip(files, reports):
        rel = path.relative_to(folder).as_posix()
        if report.problems:
            first = report.problems[0]
            where = f"ligne {first.line} — " if first.line else ""
            problems.append(f"⛔ {rel} (exclu) : {where}{first.message}")
            continue
        if report.warnings:
            variable = "NOM_EQUIPE" if teams else "PRENOM"
            problems.append(f"⚠️  {rel} : {variable} manquant, affiché « {report.name} »")
        players.append({"path": path, "file": rel, "name": report.name})
    names = [p["name"].lower() for p in players]
    for p in players:                    # deux fichiers au même nom : on ajoute le fichier
        if names.count(p["name"].lower()) > 1:
            p["name"] = f"{p['name']} ({Path(p['file']).with_suffix('').as_posix()})"
    players.sort(key=lambda p: (p["name"].lower(), p["file"]))
    for i, p in enumerate(players, 1):
        p["id"] = f"p{i}"
    return players, problems


# ----------------------------------------------------------------------------
# Un niveau
# ----------------------------------------------------------------------------

def run_level(level: int, folder: Path, config: Dict[str, Any],
              timeout: float = TIMEOUT) -> Tuple[Dict[str, Any], List[str]]:
    """Calcule toutes les courses du niveau. Renvoie (données pour le navigateur, problèmes)."""
    players, problems = load_players(folder, level, timeout, config.get("teams", False))
    by_id = {p["id"]: p for p in players}
    ids = list(by_id)
    streets = make_streets(config, level)
    shared = is_shared(level)

    # Groupes : fixes en niveaux 1-2 (simple affichage), remélangés à chaque round en niveaux 3-4.
    groups = []
    for r in range(len(streets)):
        order = list(ids)
        if shared:
            random.Random(f"{config['seed']}-niveau{level}-groupes{r + 1}").shuffle(order)
        groups.append(split_groups(order, config["group_size"]))

    # Une course = une rue + les voitures qui y roulent ensemble (une seule en niveaux 1-2).
    races = [(r, g, cars) for r, round_groups in enumerate(groups) for g, group in enumerate(round_groups)
             for cars in ([group] if shared else [[pid] for pid in group])]

    def run_race(race):
        r, g, cars = race
        free = streets[r]["free"]
        with ExitStack() as stack:          # un processus neuf par élève et par course
            runners = {pid: stack.enter_context(StrategyRunner(by_id[pid]["path"], timeout=timeout))
                       for pid in cars}
            draw = random.Random(f"{config['seed']}-niveau{level}-tirage{r + 1}-{g + 1}")
            return r, drive(free, {pid: runner.car(level, free) for pid, runner in runners.items()}, draw)

    results = [{} for _ in streets]
    with ThreadPoolExecutor(max_workers=4 if shared else 16) as pool:
        for r, race_results in pool.map(run_race, races):
            results[r].update(race_results)

    for p in players:                       # erreurs pendant les courses, pour le terminal
        errors = [(r, res[p["id"]]) for r, res in enumerate(results, 1) if res[p["id"]]["outcome"] == "error"]
        if errors:
            rounds = ", ".join(str(r) for r, _ in errors)
            problems.append(f"❌ {p['name']} ({p['file']}) : {errors[0][1]['message']} — "
                            f"round{'s' if len(errors) > 1 else ''} {rounds}")

    points, crashes = dict.fromkeys(ids, 0), dict.fromkeys(ids, 0)
    order, data_rounds = list(ids), []
    for r, street in enumerate(streets):
        for pid, res in results[r].items():
            points[pid] += res["points"]
            crashes[pid] += res["crash"]
        table = standings(order, points, crashes)
        order = [row["id"] for row in table]
        data_rounds.append({
            **street, "groups": groups[r], "standings": table,
            "results": {pid: {k: v for k, v in res.items() if k != "message"} for pid, res in results[r].items()},
        })
    title, subtitle = level_texts(config, level, [len(g) for g in groups[0]] if groups else [])
    data = {"level": level, "title": f"Niveau {level} · {title}", "subtitle": subtitle, "shared": shared,
            "speed": config["speed"], "players": [{"id": p["id"], "name": p["name"]} for p in players],
            "rounds": data_rounds}
    return data, problems


# ----------------------------------------------------------------------------
# Résultats enregistrés (resultats/niveauK.json)
# ----------------------------------------------------------------------------
#
# Le fichier contient le classement cumulé après chaque round, et le nombre de rounds
# déjà montrés au projecteur ("rounds_played"). Le navigateur le met à jour à chaque
# classement affiché : si l'on s'arrête au round 3, le classement final compte 3 rounds.

_lock = threading.Lock()


def _read(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_results(data: Dict[str, Any], path: Path) -> int:
    """Classements du niveau -> JSON. Renvoie le nombre de rounds déjà montrés.

    Relancer un niveau déjà montré, avec exactement les mêmes résultats, garde sa progression.
    """
    names = {p["id"]: p["name"] for p in data["players"]}
    rounds = [[{"name": names[s["id"]], "points": s["points"], "crashes": s["crashes"]} for s in rnd["standings"]]
              for rnd in data["rounds"]]
    old = _read(path)
    played = old.get("rounds_played", 0) if old.get("standings") == rounds else 0
    saved = {"level": data["level"], "rounds_total": len(rounds), "rounds_played": played, "standings": rounds}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
    return played


def mark_played(path: Path, round_number: int) -> bool:
    """Le classement du round `round_number` vient d'être montré. True si c'est nouveau."""
    with _lock:
        saved = _read(path)
        if not saved or not 0 < round_number <= saved["rounds_total"] or round_number <= saved["rounds_played"]:
            return False
        saved["rounds_played"] = round_number
        Path(path).write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
        return True


# ----------------------------------------------------------------------------
# Classement final
# ----------------------------------------------------------------------------

def name_key(name: str) -> str:
    """« Léa », « lea » et « LEA » sont la même personne."""
    text = unicodedata.normalize("NFD", name)
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).lower().split())


def final_ranking(folder: Path) -> Tuple[Dict[str, Any], List[str]]:
    """Additionne les points des niveaux enregistrés dans `folder`, jusqu'au dernier round montré.

    Les niveaux absents ou jamais montrés sont ignorés : le tableau n'a une colonne que pour
    les niveaux joués.
    """
    levels, totals, problems = [], {}, []
    for file in sorted(Path(folder).glob("niveau*.json")):
        saved = _read(file)
        if "standings" not in saved:
            problems.append(f"⚠️  {file.name} illisible : ignoré")
            continue
        level, played, total = saved["level"], saved["rounds_played"], saved["rounds_total"]
        if not played:
            problems.append(f"ℹ️  Niveau {level} : calculé mais jamais montré au projecteur, ignoré")
            continue
        if played < total:
            problems.append(f"ℹ️  Niveau {level} : arrêté après {played}/{total} rounds, compté tel quel")
        levels.append({"level": level, "played": played, "total": total})
        for row in saved["standings"][played - 1]:
            entry = totals.setdefault(name_key(row["name"]), {"name": row["name"], "points": 0,
                                                             "crashes": 0, "levels": {}})
            entry["name"] = row["name"]
            entry["points"] += row["points"]
            entry["crashes"] += row["crashes"]
            entry["levels"][level] = row["points"]
    numbers = [k["level"] for k in levels]
    for e in totals.values():
        missing = [str(k) for k in numbers if k not in e["levels"]]
        if missing:
            problems.append(f"⚠️  {e['name']} : absent·e du niveau {', '.join(missing)}")
    entries = sorted(totals.values(), key=lambda e: name_key(e["name"]))
    ids = [f"p{i}" for i in range(1, len(entries) + 1)]
    by_id = dict(zip(ids, entries))
    table = standings(ids, {i: e["points"] for i, e in by_id.items()}, {i: e["crashes"] for i, e in by_id.items()})
    for row in table:
        row["levels"] = by_id[row["id"]]["levels"]
    data = {"final": True, "levels": levels, "standings": table,
            "players": [{"id": i, "name": e["name"]} for i, e in by_id.items()]}
    return data, problems

# ----------------------------------------------------------------------------
# Ligne de commande
# ----------------------------------------------------------------------------

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


EXAMPLE_COMMAND = "python3 tournoi.py soumissions_exemple"


def rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(HERE).as_posix() + ("" if Path(path).suffix else "/")
    except ValueError:
        return str(path)


class Tournament:
    """Où lire les soumissions et écrire les résultats : le vrai tournoi, ou un essai."""

    def __init__(self, folder=None):
        self.trial = folder is not None
        self.folder = Path(folder) if folder else None
        self.results = HERE / ("resultats_essai" if self.trial else "resultats")

    def submissions(self, level: int) -> Path:
        return self.folder if self.trial else HERE / "soumissions" / f"niveau{level}"

    def results_file(self, level: int) -> Path:
        return self.results / f"niveau{level}.json"

    def summary(self, level: int) -> str:
        count = len(find_submissions(self.submissions(level)))
        saved = _read(self.results_file(level))
        text = f"{count} fichier{'s' if count > 1 else ''}" if count else "aucun fichier"
        if saved.get("rounds_played"):
            text += f" · {saved['rounds_played']}/{saved['rounds_total']} rounds montrés"
        return text


def ask_choice(tournament: Tournament) -> str:
    """Demande ce qu'il faut lancer : 1, 2, 3, 4 ou final."""
    where = rel(tournament.folder) if tournament.trial else "soumissions/niveauK/"
    print(f"\n🏁 {CHALLENGE}{' — essai' if tournament.trial else ''} ({where})")
    for level in LEVELS:
        print(f"   Niveau {level} : {tournament.summary(level)}")
    while True:
        try:
            answer = input("\nQue veux-tu lancer ? (1, 2, 3, 4 ou final) : ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            sys.exit()
        if answer in ("1", "2", "3", "4", "final", "f"):
            return "final" if answer == "f" else answer
        print("→ Tape juste 1, 2, 3, 4 ou final.")


def example_hint(tournament: Tournament) -> str:
    return "" if tournament.trial else (f"\n💡 Pour essayer avec les stratégies d'exemple :\n"
                                        f"     {EXAMPLE_COMMAND}")


def level_show(level: int, tournament: Tournament, config: Dict[str, Any]):
    folder = tournament.submissions(level)
    if not find_submissions(folder):
        sys.exit(f"❌ Aucun fichier .py dans {rel(folder)} : copiez-y les fichiers des élèves."
                 + example_hint(tournament))
    for line in config_warnings(config, level):
        print(line)
    print(f"⏳ Niveau {level} : calcul des courses ({rel(folder)})…", flush=True)
    data, problems = run_level(level, folder, config)
    if not data["players"]:
        sys.exit(f"❌ Aucun participant valide dans {rel(folder)}")
    groups = data["rounds"][0]["groups"]
    cars = f" de {cars_text([len(g) for g in groups])}" if data["shared"] else ""
    print(f"🏁 {len(data['players'])} participants · {len(data['rounds'])} rounds · "
          f"{len(groups)} groupe{'s' if len(groups) > 1 else ''}{cars}")
    for line in problems:
        print("   " + line)
    out = tournament.results_file(level)
    played = save_results(data, out)
    already = f" (déjà {played}/{len(data['rounds'])} rounds montrés)" if played else ""
    print(f"💾 Classement enregistré dans {rel(out)} à chaque round montré{already}")
    total = len(data["rounds"])

    def progress(query):
        r = int(query.get("round", 0)) if str(query.get("round", "")).isdigit() else 0
        if mark_played(out, r):
            print(f"   ✔ Round {r}/{total} montré", flush=True)
        return {"ok": True}
    return data, {"/api/progression": progress}


def final_show(tournament: Tournament):
    data, problems = final_ranking(tournament.results)
    if not data["levels"]:
        sys.exit(f"❌ Aucun niveau montré dans {rel(tournament.results)} : lancez d'abord un niveau."
                 + example_hint(tournament))
    shown = ", ".join(str(k["level"]) for k in data["levels"])
    print(f"🏆 Classement final : niveau{'x' if len(data['levels']) > 1 else ''} {shown} · "
          f"{len(data['players'])} élèves")
    for line in problems:
        print("   " + line)
    return data, {}


def main():
    parser = argparse.ArgumentParser(description=f"Tournoi « {CHALLENGE} ». Le niveau se choisit au lancement.")
    parser.add_argument("dossier", nargs="?",
                        help="essai : dossier de soumissions pour tous les niveaux, ex. soumissions_exemple")
    parser.add_argument("--config", default=str(HERE / "CONFIG_TOURNOI.py"))
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("--sans-navigateur", action="store_true")
    args = parser.parse_args()

    if args.dossier in ("1", "2", "3", "4", "final"):
        sys.exit(f"❌ Le niveau se choisit maintenant après le lancement : python3 tournoi.py"
                 f"\n   (ou {EXAMPLE_COMMAND} pour un essai)")
    if args.dossier and not Path(args.dossier).is_dir():
        sys.exit(f"❌ Dossier introuvable : {args.dossier}")
    try:
        config = load_config(Path(args.config))
    except ConfigError as e:
        sys.exit(f"❌ {e}")
    tournament = Tournament(args.dossier)
    choice = ask_choice(tournament)
    data, routes = final_show(tournament) if choice == "final" else level_show(int(choice), tournament, config)
    data["event"] = config["event"]
    server = serve({"/api/tournoi": lambda query: data, **routes}, "tournoi.html", args.port,
                   not args.sans_navigateur, web_dirs=[HERE / "web_tournoi", WEB_DIR])
    print(f"▶ {server.url}   (Ctrl+C pour arrêter)", flush=True)
    wait_forever(server)


if __name__ == "__main__":
    main()
