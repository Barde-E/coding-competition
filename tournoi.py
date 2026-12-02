"""Le tournoi (enseignant·e) : calcule toutes les courses d'une phase, puis les rejoue au projecteur.

    python tournoi.py 1                          phase 1 : soumissions/phase1/ -> resultats/phase1.json
    python tournoi.py 3 soumissions_exemple      essai -> resultats_essai/phase3.json
    python tournoi.py final                      classement final (resultats/)
    python tournoi.py final resultats_essai      classement final des essais
Options : --config fichier.py   --port 8800   --sans-navigateur

Tout est calculé AVANT l'animation : le navigateur ne fait que rejouer les résultats.
Le moteur (règles, exécution isolée du code élève, vérification) est celui du kit élève,
kit_eleve/parking_challenge_eleve/parking/ : une seule version du code.
"""
from __future__ import annotations

import argparse
import json
import random
import runpy
import sys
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
from parking.rules import (PHASES, drive, is_shared, random_street,          # noqa: E402
                           split_groups, standings, street_with_free)
from parking.runner import TIMEOUT, StrategyRunner                           # noqa: E402
from parking.server import WEB_DIR, serve, wait_forever                      # noqa: E402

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
    config = {"group_size": size, "speed": float(speed), "seed": values.get("GRAINE", 2026)}
    for phase in PHASES:
        spec = values.get(f"PHASE_{phase}")
        if not isinstance(spec, dict):
            raise ConfigError(f"PHASE_{phase} manquante (voir CONFIG_TOURNOI.py).")
        config[phase] = _phase_config(phase, spec)
    return config


def _phase_config(phase: int, spec: Dict[str, Any]) -> Dict[str, Any]:
    where = f"PHASE_{phase}"
    n = spec.get("longueur")
    if not isinstance(n, int) or not 2 <= n <= 60:
        raise ConfigError(f'{where} : "longueur" doit être un nombre entier entre 2 et 60.')
    if phase == 2:
        probas = spec.get("probas")
        if not isinstance(probas, (list, tuple)) or not probas:
            raise ConfigError(f'{where} : "probas" doit être une liste, par ex. [0.2, 0.9, 0.5].')
    else:
        rounds = spec.get("rounds")
        if not isinstance(rounds, int) or rounds < 1:
            raise ConfigError(f'{where} : "rounds" doit être un nombre entier ≥ 1.')
        probas = [spec.get("proba")] * rounds if phase != 3 else []
    if not all(isinstance(p, (int, float)) and 0 < p < 1 for p in probas):
        raise ConfigError(f"{where} : une probabilité doit être entre 0 et 1, par ex. 0.3.")
    cfg = {"length": n, "probas": [float(p) for p in probas], "rounds": len(probas)}
    if phase == 3:
        free = spec.get("libres")
        if not (isinstance(free, (list, tuple)) and len(free) == 2 and all(isinstance(k, int) for k in free)
                and 1 <= free[0] <= free[1] <= n):
            raise ConfigError(f'{where} : "libres" doit être (min, max), avec 1 ≤ min ≤ max ≤ longueur.')
        cfg.update(free_range=tuple(free), rounds=spec["rounds"])
    return cfg


def config_warnings(config: Dict[str, Any], phase: int) -> List[str]:
    """Réglages qui marchent mais qui sont sûrement une erreur."""
    cfg, size = config[phase], config["group_size"]
    if phase == 3 and cfg["free_range"][0] < size:
        return [f"⚠️  PHASE_3 : parfois moins de places libres ({cfg['free_range'][0]}) que de voitures ({size})."]
    if phase == 4 and cfg["length"] * cfg["probas"][0] < size + 2:
        return [f"⚠️  PHASE_4 : en moyenne {cfg['length'] * cfg['probas'][0]:g} places libres "
                f"pour {size} voitures : augmentez la longueur ?"]
    return []


def tenths(p: float) -> str:
    """0.3 -> "3", 0.75 -> "7,5" (pour « 3 places libres sur 10 »)."""
    return f"{p * 10:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def phase_texts(config: Dict[str, Any], phase: int) -> Tuple[str, str]:
    """(titre, sous-titre) de la phase, rappel de ce que savaient les élèves."""
    size = config["group_size"]
    if phase == 1:
        return "Une voiture par rue", f"En moyenne {tenths(config[1]['probas'][0])} places libres sur 10"
    if phase == 2:
        return "Une voiture par rue", "Des rues parfois vides, parfois pleines"
    if phase == 3:
        return "Rue partagée", f"Jusqu'à {size} voitures · on connaît le nombre de places libres"
    return "Rue partagée", f"Jusqu'à {size} voitures · en moyenne {tenths(config[4]['probas'][0])} places libres sur 10"


def make_streets(config: Dict[str, Any], phase: int) -> List[Dict[str, Any]]:
    """Les rues de la phase, toujours les mêmes pour la même GRAINE."""
    cfg, streets = config[phase], []
    for r in range(cfg["rounds"]):
        rng = random.Random(f"{config['seed']}-phase{phase}-rue{r + 1}")
        n = cfg["length"]
        if phase == 3:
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


def load_players(folder: Path, phase: int, timeout: float = TIMEOUT) -> Tuple[List[Dict], List[str]]:
    """Vérifie chaque fichier (la fonction phaseK existe-t-elle ?) et donne un id à chaque élève."""
    folder = Path(folder)
    files = find_submissions(folder)
    with ThreadPoolExecutor(max_workers=8) as pool:
        reports = list(pool.map(lambda p: check(p, [phase], try_calls=False, timeout=timeout), files))
    players, problems = [], []
    for path, report in zip(files, reports):
        rel = path.relative_to(folder).as_posix()
        if report.problems:
            first = report.problems[0]
            where = f"ligne {first.line} — " if first.line else ""
            problems.append(f"⛔ {rel} (exclu) : {where}{first.message}")
            continue
        if report.warnings:
            problems.append(f"⚠️  {rel} : PRENOM manquant, affiché « {report.name} »")
        players.append({"path": path, "file": rel, "name": report.name})
    names = [p["name"].lower() for p in players]
    for p in players:                    # deux élèves au même prénom : on ajoute le fichier
        if names.count(p["name"].lower()) > 1:
            p["name"] = f"{p['name']} ({Path(p['file']).with_suffix('').as_posix()})"
    players.sort(key=lambda p: (p["name"].lower(), p["file"]))
    for i, p in enumerate(players, 1):
        p["id"] = f"p{i}"
    return players, problems


# ----------------------------------------------------------------------------
# Une phase
# ----------------------------------------------------------------------------

def run_phase(phase: int, folder: Path, config: Dict[str, Any],
              timeout: float = TIMEOUT) -> Tuple[Dict[str, Any], List[str]]:
    """Calcule toutes les courses de la phase. Renvoie (données pour le navigateur, problèmes)."""
    players, problems = load_players(folder, phase, timeout)
    by_id = {p["id"]: p for p in players}
    ids = list(by_id)
    streets = make_streets(config, phase)
    shared = is_shared(phase)

    # Groupes : fixes en phases 1-2 (simple affichage), remélangés à chaque round en phases 3-4.
    groups = []
    for r in range(len(streets)):
        order = list(ids)
        if shared:
            random.Random(f"{config['seed']}-phase{phase}-groupes{r + 1}").shuffle(order)
        groups.append(split_groups(order, config["group_size"]))

    # Une course = une rue + les voitures qui y roulent ensemble (une seule en phases 1-2).
    races = [(r, g, cars) for r, round_groups in enumerate(groups) for g, group in enumerate(round_groups)
             for cars in ([group] if shared else [[pid] for pid in group])]

    def run_race(race):
        r, g, cars = race
        free = streets[r]["free"]
        with ExitStack() as stack:          # un processus neuf par élève et par course
            runners = {pid: stack.enter_context(StrategyRunner(by_id[pid]["path"], timeout=timeout))
                       for pid in cars}
            draw = random.Random(f"{config['seed']}-phase{phase}-tirage{r + 1}-{g + 1}")
            return r, drive(free, {pid: runner.car(phase, free) for pid, runner in runners.items()}, draw)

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
    title, subtitle = phase_texts(config, phase)
    data = {"phase": phase, "title": f"Phase {phase} · {title}", "subtitle": subtitle, "shared": shared,
            "speed": config["speed"], "players": [{"id": p["id"], "name": p["name"]} for p in players],
            "rounds": data_rounds}
    return data, problems


def save_results(data: Dict[str, Any], path: Path):
    """Classement de la phase -> JSON (lu par le classement final)."""
    names = {p["id"]: p["name"] for p in data["players"]}
    final = data["rounds"][-1]["standings"] if data["rounds"] else []
    rows = [{"name": names[s["id"]], "points": s["points"], "crashes": s["crashes"]} for s in final]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"phase": data["phase"], "players": rows}, ensure_ascii=False, indent=1),
                    encoding="utf-8")


# ----------------------------------------------------------------------------
# Classement final
# ----------------------------------------------------------------------------

def name_key(name: str) -> str:
    """« Léa », « lea » et « LEA » sont la même personne."""
    text = unicodedata.normalize("NFD", name)
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).lower().split())


def final_ranking(folder: Path) -> Tuple[Dict[str, Any], List[str]]:
    """Additionne les points de toutes les phases enregistrées dans `folder`."""
    files = sorted(Path(folder).glob("phase*.json"))
    phases, totals = [], {}
    for file in files:
        saved = json.loads(file.read_text(encoding="utf-8"))
        phases.append(saved["phase"])
        for row in saved["players"]:
            entry = totals.setdefault(name_key(row["name"]), {"name": row["name"], "points": 0,
                                                             "crashes": 0, "phases": {}})
            entry["name"] = row["name"]
            entry["points"] += row["points"]
            entry["crashes"] += row["crashes"]
            entry["phases"][saved["phase"]] = row["points"]
    problems = [f"⚠️  {e['name']} : absent·e de la phase {', '.join(str(k) for k in phases if k not in e['phases'])}"
                for e in totals.values() if len(e["phases"]) < len(phases)]
    entries = sorted(totals.values(), key=lambda e: name_key(e["name"]))
    ids = [f"p{i}" for i in range(1, len(entries) + 1)]
    by_id = dict(zip(ids, entries))
    table = standings(ids, {i: e["points"] for i, e in by_id.items()}, {i: e["crashes"] for i, e in by_id.items()})
    for row in table:
        row["phases"] = by_id[row["id"]]["phases"]
    data = {"final": True, "phases": phases, "standings": table,
            "players": [{"id": i, "name": e["name"]} for i, e in by_id.items()]}
    return data, problems

# ----------------------------------------------------------------------------
# Ligne de commande
# ----------------------------------------------------------------------------

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


def phase_show(phase, folder, config_path):
    try:
        config = load_config(Path(config_path))
    except ConfigError as e:
        sys.exit(f"❌ {e}")
    real = folder is None                  # dossier par défaut = vrai tournoi
    folder = Path(folder) if folder else HERE / "soumissions" / f"phase{phase}"
    for line in config_warnings(config, phase):
        print(line)
    print(f"⏳ Phase {phase} : calcul des courses ({folder.name}/)…", flush=True)
    data, problems = run_phase(phase, folder, config)
    if not data["players"]:
        sys.exit(f"❌ Aucun participant valide dans {folder}")
    groups = len(data["rounds"][0]["groups"])
    print(f"🏁 {len(data['players'])} participants · {len(data['rounds'])} rounds · "
          f"{groups} groupe{'s' if groups > 1 else ''}")
    for line in problems:
        print("   " + line)
    out = HERE / ("resultats" if real else "resultats_essai") / f"phase{phase}.json"
    save_results(data, out)
    print(f"💾 Classement enregistré : {out.relative_to(HERE)}")
    return data


def final_show(folder):
    folder = Path(folder) if folder else HERE / "resultats"
    data, problems = final_ranking(folder)
    if not data["phases"]:
        sys.exit(f"❌ Aucun résultat dans {folder} : lancez d'abord les phases.")
    print(f"🏆 Classement final : phases {', '.join(map(str, data['phases']))} · {len(data['players'])} élèves")
    for line in problems:
        print("   " + line)
    return data


def main():
    parser = argparse.ArgumentParser(description="Tournoi du Parking Challenge")
    parser.add_argument("phase", choices=["1", "2", "3", "4", "final"])
    parser.add_argument("dossier", nargs="?", help="soumissions (phases) ou résultats (final)")
    parser.add_argument("--config", default=str(HERE / "CONFIG_TOURNOI.py"))
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("--sans-navigateur", action="store_true")
    args = parser.parse_args()

    if args.phase == "final":
        data = final_show(args.dossier)
    else:
        data = phase_show(int(args.phase), args.dossier, args.config)
    server = serve({"/api/tournoi": lambda query: data}, "tournoi.html", args.port, not args.sans_navigateur,
                   web_dirs=[HERE / "web_tournoi", WEB_DIR])
    print(f"▶ {server.url}   (Ctrl+C pour arrêter)", flush=True)
    wait_forever(server)


if __name__ == "__main__":
    main()
