"""Tous les tests automatiques :   python3 tests.py

Règles du jeu, exécution isolée du code élève, vérification (tester.py), corrigé, tournoi.
"""
import random
import runpy
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
from tournoi import (HERE as ROOT, KIT, ConfigError, Tournament, final_ranking,  # noqa: E402
                     load_config, make_streets, mark_played, run_level, save_results, tenths)
from parking.check import check, find_student_file, render                        # noqa: E402
from parking.demo import DEMO_STREETS, run_demo                                    # noqa: E402
from parking.rules import (Decision, arguments, drive, normalize_decision,         # noqa: E402
                           parse_street, random_street, split_groups, standings, street_with_free)
from parking.runner import StrategyRunner                                          # noqa: E402

C = runpy.run_path(str(ROOT / "corrige" / "strategie_corrige.py"))


def write_strategy(folder, name, body, prenom="Test"):
    """Écrit un fichier élève : PRENOM puis `body` (indenté ou non)."""
    path = Path(folder) / name
    code = f'PRENOM = "{prenom}"\n\n' if prenom is not None else ""
    path.write_text(code + textwrap.dedent(body), encoding="utf-8")
    return path


def tempdir():
    return tempfile.TemporaryDirectory(prefix="parking_test_")


# ----------------------------------------------------------------------------
# Règles du jeu (parking/rules.py)
# ----------------------------------------------------------------------------

def car(rule):
    """Une voiture de test : rule(places_visibles) -> réponse."""
    return lambda visible: Decision(value=rule(visible), shown=repr(rule(visible)))


class TestRules(unittest.TestCase):
    def test_decisions(self):
        for text in ("PARK", " park ", "Parc", "PARQUE"):
            self.assertEqual(normalize_decision(text), "PARK")
        for text in ("continue", "CONTINUER"):
            self.assertEqual(normalize_decision(text), "CONTINUE")
        for value in (None, True, 1, "STOP"):
            self.assertIsNone(normalize_decision(value))

    def test_arguments(self):
        free = parse_street("..L.L")
        self.assertEqual(arguments(1, free[:2], free), [[False, False], 5])
        self.assertEqual(arguments(3, free[:2], free), [[False, False], 5, 2])

    def test_streets(self):
        rng = random.Random(1)
        self.assertEqual(sum(street_with_free(30, 9, rng)), 9)
        street = random_street(2000, 0.3, rng)
        self.assertAlmostEqual(sum(street) / 2000, 0.3, delta=0.04)

    def test_drive_alone(self):
        free = parse_street("..L.L")
        first = car(lambda v: "PARK" if v[-1] else "CONTINUE")
        self.assertEqual(drive(free, {"a": first})["a"], {"outcome": "parked", "slot": 3, "points": 3, "crash": False})
        res = drive(free, {"wall": car(lambda v: "CONTINUE"), "occ": car(lambda v: "PARK"),
                           "bad": car(lambda v: None)})
        self.assertEqual((res["wall"]["outcome"], res["wall"]["slot"]), ("crash_wall", 6))
        self.assertEqual((res["occ"]["outcome"], res["occ"]["points"]), ("crash_occupied", 0))
        self.assertEqual(res["bad"]["label"], "Réponse invalide")

    def test_drive_together_draw(self):
        # 3 voitures veulent la place 2 : une gagne, les 2 autres continuent et prennent 4 puis 5.
        free = parse_street(".L.LL")
        greedy = car(lambda v: "PARK" if v[-1] else "CONTINUE")
        res = drive(free, {"a": greedy, "b": greedy, "c": greedy}, random.Random(3))
        self.assertEqual(sorted(r["slot"] for r in res.values()), [2, 4, 5])
        self.assertTrue(all(r["outcome"] == "parked" for r in res.values()))
        by_slot = {r["slot"]: r for r in res.values()}
        self.assertNotIn("missed", by_slot[2])
        self.assertEqual(by_slot[4]["missed"], [2])
        self.assertEqual(by_slot[5]["missed"], [2, 4])

    def test_drive_together_crash_and_wall(self):
        free = parse_street("L..")
        res = drive(free, {"a": car(lambda v: "PARK"), "b": car(lambda v: "PARK"),
                           "c": car(lambda v: "PARK" if len(v) == 2 else "CONTINUE")}, random.Random(0))
        loser = "a" if res["b"]["outcome"] == "parked" else "b"
        self.assertEqual((res[loser]["outcome"], res[loser]["slot"]), ("crash_occupied", 2))   # perd, puis accident
        self.assertEqual(res["c"]["outcome"], "crash_occupied")

    def test_draw_is_reproducible(self):
        free = parse_street(".L.L")
        greedy = car(lambda v: "PARK" if v[-1] else "CONTINUE")
        runs = [drive(free, {k: greedy for k in "abcd"}, random.Random("x")) for _ in range(2)]
        self.assertEqual(runs[0], runs[1])

    def test_standings_ties_share_rank(self):
        table = standings(["a", "b", "c", "d"], {"a": 5, "b": 9, "c": 5, "d": 1}, {"a": 1, "b": 0, "c": 0, "d": 0})
        self.assertEqual([(r["id"], r["rank"]) for r in table], [("b", 1), ("c", 2), ("a", 2), ("d", 3)])
        # trois premiers ex aequo : les suivants sont 2e et 3e (médailles d'argent et de bronze)
        table = standings(list("abcde"), dict(a=9, b=9, c=9, d=5, e=1), dict.fromkeys("abcde", 0))
        self.assertEqual([r["rank"] for r in table], [1, 1, 1, 2, 3])

    def test_split_groups(self):
        self.assertEqual([len(g) for g in split_groups(range(18), 8)], [6, 6, 6])
        self.assertEqual([len(g) for g in split_groups(range(17), 8)], [6, 6, 5])
        self.assertEqual(split_groups([], 8), [])


# ----------------------------------------------------------------------------
# Exécution isolée du code élève (parking/runner.py)
# ----------------------------------------------------------------------------

class TestRunner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_one(self, body, visible=(True,), n=20, timeout=2.0):
        path = write_strategy(self.tmp.name, "s.py", body)
        with StrategyRunner(path, timeout=timeout, grace=0.3) as r:
            return r.call("niveau1", [list(visible), n])

    def test_normal_call(self):
        out = self.run_one('''
            def niveau1(places_visibles, longueur_rue):
                print("bonjour")
                return "PARK" if places_visibles[-1] else "CONTINUE"
        ''')
        self.assertTrue(out.ok)
        self.assertEqual(out.value["text"], "PARK")

    def test_exception_with_line(self):
        out = self.run_one('''
            def niveau1(places_visibles, longueur_rue):
                return places_visibles[10]
        ''')
        self.assertEqual((out.kind, out.exc_type, out.line), ("exception", "IndexError", 5))

    def test_timeout_killed_and_recovers(self):
        path = write_strategy(self.tmp.name, "s.py", '''
            def niveau1(places_visibles, longueur_rue):
                while len(places_visibles) == 2:
                    pass
                return "CONTINUE"
        ''')
        with StrategyRunner(path, timeout=0.5, grace=0.3) as r:
            t0 = time.time()
            self.assertEqual(r.call("niveau1", [[True, True], 20]).kind, "timeout")
            self.assertLess(time.time() - t0, 3)
            self.assertTrue(r.call("niveau1", [[True], 20]).ok)

    def test_slow_answer_is_timeout(self):
        out = self.run_one('''
            import time
            def niveau1(places_visibles, longueur_rue):
                time.sleep(0.6)
                return "PARK"
        ''', timeout=0.4)
        self.assertEqual(out.kind, "timeout")

    def test_stateless(self):
        path = write_strategy(self.tmp.name, "s.py", '''
            compteur = 0
            def niveau1(places_visibles, longueur_rue):
                global compteur
                compteur += 1
                d = __builtins__
                d["memo"] = d.get("memo", 0) + 1
                return "PARK" if compteur >= 2 or d["memo"] >= 2 else "CONTINUE"
        ''')
        with StrategyRunner(path) as r:
            answers = [r.call("niveau1", [[True] * i, 20]).value["text"] for i in range(1, 5)]
        self.assertEqual(answers, ["CONTINUE"] * 4)

    def test_random_reproducible(self):
        path = write_strategy(self.tmp.name, "s.py", '''
            import random
            def niveau1(places_visibles, longueur_rue):
                return "PARK" if random.random() < 0.5 else "CONTINUE"
        ''')
        runs = []
        for _ in range(2):
            with StrategyRunner(path) as r:
                runs.append([r.call("niveau1", [[True] * i, 20]).value["text"] for i in range(1, 10)])
        self.assertEqual(runs[0], runs[1])

    def test_forbidden(self):
        for line in ['open("x.txt", "w")', 'open(__file__).read()', 'import subprocess',
                     'import os; os.system("echo hi")', 'import socket', 'import os; os.listdir("/")',
                     'input("?")', 'import turtle']:
            out = self.run_one(f'''
                def niveau1(places_visibles, longueur_rue):
                    {line}
                    return "PARK"
            ''')
            self.assertEqual(out.kind, "forbidden", line)

    def test_exit_crash_syntax_bool(self):
        self.assertEqual(self.run_one('def niveau1(v, n):\n    exit()\n').kind, "exit")
        self.assertEqual(self.run_one('import os\ndef niveau1(v, n):\n    os._exit(3)\n').kind, "crash")
        out = self.run_one('def niveau1(v, n)\n    return "PARK"\n')
        self.assertEqual((out.kind, out.extra["line"]), ("syntax", 3))
        self.assertEqual(self.run_one('def niveau1(v, n):\n    return True\n').value["type"], "bool")

    def test_car_on_street(self):
        path = write_strategy(self.tmp.name, "s.py", '''
            def niveau1(places_visibles, longueur_rue):
                places_visibles.append(True)
                if len(places_visibles) == 4:
                    raise ValueError("oups")
                return "CONTINUE"
        ''')
        free = [False, False, True, True]
        with StrategyRunner(path) as r:
            res = drive(free, {"me": r.car(1, free)})["me"]
        self.assertEqual(free, [False, False, True, True])          # arguments are copies
        self.assertEqual((res["outcome"], res["slot"], res["label"]), ("error", 3, "ValueError"))
        self.assertEqual(res["message"], "ValueError ligne 7")

    def test_niveau3_gets_free_count_and_missing_function(self):
        path = write_strategy(self.tmp.name, "s.py", '''
            def niveau3(places_visibles, longueur_rue, places_libres):
                return "PARK" if places_libres == 2 else "CONTINUE"
        ''')
        free = [True, False, True]
        with StrategyRunner(path) as r:
            self.assertEqual(drive(free, {"me": r.car(3, free)})["me"]["outcome"], "parked")
            res = drive(free, {"me": r.car(4, free)})["me"]
        self.assertEqual((res["label"], res["message"]), ("Fonction absente", "fonction niveau4 introuvable"))


# ----------------------------------------------------------------------------
# Vérification du fichier élève et démo (tester.py)
# ----------------------------------------------------------------------------

GOOD = '''
def niveau1(places_visibles, longueur_rue):
    return "PARK" if places_visibles[-1] else "CONTINUE"

def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)

def niveau3(places_visibles, longueur_rue, places_libres):
    return niveau1(places_visibles, longueur_rue)

def niveau4(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)
'''


class TestCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempdir()

    def tearDown(self):
        self.tmp.cleanup()

    def report(self, body, prenom="Alice"):
        return check(write_strategy(self.tmp.name, "s.py", body, prenom))

    def test_good_file(self):
        report = self.report(GOOD)
        self.assertTrue(report.ok)
        self.assertEqual((report.name, report.warnings), ("Alice", []))

    def test_team_name(self):
        path = Path(self.tmp.name) / "e.py"
        path.write_text('NOM_EQUIPE = "Les Rennes"\n\n' + textwrap.dedent(GOOD), encoding="utf-8")
        self.assertEqual((check(path).name, check(path).warnings), ("Les Rennes", []))
        path.write_text(textwrap.dedent(GOOD), encoding="utf-8")
        self.assertIn("NOM_EQUIPE", check(path, teams=True).warnings[0])
        self.assertIn("PRENOM", check(path, teams=False).warnings[0])

    def test_starter_and_corrige_are_ok(self):
        starter = check(KIT / "mon_code" / "ma_strategie.py", [1])
        self.assertTrue(starter.ok)
        self.assertEqual(len(starter.warnings), 1)                        # PRENOM à remplir
        self.assertTrue(check(ROOT / "corrige" / "strategie_corrige.py").ok)

    def test_syntax_error(self):
        report = self.report("def niveau1(v, n)\n    return 'PARK'\n")
        self.assertEqual((report.problems[0].level, report.problems[0].line), (None, 3))
        self.assertIn("« : »", report.problems[0].message)

    def test_missing_or_wrong_function(self):
        report = self.report(GOOD.replace("def niveau3(places_visibles, longueur_rue, places_libres)",
                                          "def niveau3(places_visibles, longueur_rue)"))
        self.assertEqual([p.level for p in report.problems], [3])
        self.assertIn("3 paramètres", report.problems[0].message)
        report = self.report(GOOD.replace("def niveau4(", "def niveau_4("))
        self.assertIn("niveau_4", report.problems[0].message)
        self.assertTrue(report.level_ok(1) and not report.level_ok(4))

    def test_errors_during_calls(self):
        report = self.report(GOOD.replace('return niveau1(places_visibles, longueur_rue)\n\ndef niveau4',
                                          'return places_visibles[places_libres]\n\ndef niveau4'))
        problem = report.problems[0]
        self.assertEqual((problem.level, problem.line), (3, 11))
        self.assertIn("IndexError", problem.message)
        self.assertIn("places_libres =", problem.situation)
        self.assertIn("❌ niveau3", render(report, color=False))
        report = self.report(GOOD.replace('return "PARK" if places_visibles[-1] else "CONTINUE"',
                                          'if places_visibles[-1]:\n        return "PARK"'))
        self.assertIn("None", report.problems[0].message)

    def test_tournament_mode_does_not_call(self):
        report = check(write_strategy(self.tmp.name, "s.py", GOOD.replace('"PARK" if', 'None if')), [2],
                       try_calls=False)
        self.assertTrue(report.ok)

    def test_find_student_file(self):
        root = Path(self.tmp.name)
        self.assertIn("introuvable", find_student_file(root)[1])
        (root / "mon_code").mkdir()
        self.assertIn("Aucun fichier", find_student_file(root)[1])
        write_strategy(root / "mon_code", "a.py", GOOD)
        self.assertEqual(find_student_file(root)[0].name, "a.py")
        write_strategy(root / "mon_code", "b.py", GOOD)
        self.assertIn("garde-en un seul", find_student_file(root)[1])

    def test_demo(self):
        root = Path(self.tmp.name)
        (root / "mon_code").mkdir()
        write_strategy(root / "mon_code", "a.py", GOOD, prenom="Ton prénom ici")
        data = run_demo(root, 2, {"rue": "3"})
        self.assertEqual((data["name"], data["result"]["outcome"]), ("Ma voiture", "parked"))
        self.assertEqual(len(data["street"]["free"]), len(DEMO_STREETS[2][2]))


# ----------------------------------------------------------------------------
# Corrigé
# ----------------------------------------------------------------------------

def best_threshold(n, p):
    """Seuil optimal exact (programmation dynamique), pour vérifier le corrigé."""
    value, threshold = 0.0, n + 1          # value = points espérés si l'on passe `place` (jeu optimal)
    for place in range(n, 0, -1):
        if place >= value:                 # se garer ici est optimal
            threshold = place
        value = p * max(place, value) + (1 - p) * value
    return threshold


class TestCorrige(unittest.TestCase):
    def first_park(self, function, n, *extra):
        """Première place libre où la fonction se gare, dans une rue entièrement libre."""
        return next(k for k in range(1, n + 1) if function([True] * k, n, *extra) == "PARK")

    def test_niveau1_is_optimal_threshold(self):
        self.assertEqual(self.first_park(C["niveau1"], 20), 15)
        for n, p in [(20, 0.3), (40, 0.3), (20, 0.8)]:
            C["niveau1"].__globals__["PROBA_NIVEAU_1"] = p
            self.assertEqual(self.first_park(C["niveau1"], n), best_threshold(n, p), (n, p))
        C["niveau1"].__globals__["PROBA_NIVEAU_1"] = 0.3

    def test_niveau1_matches_closed_formula(self):
        p, n = 0.3, 20
        for place in range(1, n + 1):
            by_formula = (1 - p) ** (n - place) >= 1 / (1 + p * n)
            self.assertEqual(C["niveau1"]([True] * place, n) == "PARK", by_formula)

    def test_niveau2_estimate(self):
        self.assertEqual(C["estimer_proba"]([True, False, False, False]), 0.25)
        self.assertEqual(C["estimer_proba"]([False] * 5), 0.2)
        self.assertEqual(C["estimer_proba"]([True] * 5), 0.9)

    def test_niveau3_and_4(self):
        half = C["SEUIL"]
        self.assertEqual(half, C["VOITURES"] // 2)
        self.assertTrue(8 <= C["VOITURES"] <= 12)     # nombre annoncé en classe
        # 20 places libres : on se gare dès qu'il en reste moins de `half` devant
        self.assertEqual(C["niveau3"]([True] * (21 - half), 40, 20), "PARK")
        self.assertEqual(C["niveau3"]([True] * (20 - half), 40, 20), "CONTINUE")
        self.assertEqual(C["niveau3"]([True] * (20 - half) + [False], 40, 20), "CONTINUE")
        # niveau 4 : libres devant estimées par p * restantes
        p, n = C["PROBA_NIVEAU_4"], 40
        expected = next(k for k in range(1, n + 1) if p * (n - k) < half)
        self.assertEqual(self.first_park(C["niveau4"], n), expected)


# ----------------------------------------------------------------------------
# Tournoi (tournoi.py)
# ----------------------------------------------------------------------------

CONFIG = '''
VOITURES_PAR_GROUPE = 2
GRAINE = 7
NIVEAU_1 = {"longueur": 10, "proba": 0.5, "rounds": 2}
NIVEAU_2 = {"longueur": 10, "probas": [0.2, 0.9]}
NIVEAU_3 = {"longueur": 12, "libres": (3, 5), "rounds": 2}
NIVEAU_4 = {"longueur": 12, "proba": 0.4, "rounds": 2}
'''


def strategy(rule3="v[-1]"):
    return f'''
def niveau1(v, n):
    return "PARK" if v[-1] else "CONTINUE"
def niveau2(v, n):
    return niveau1(v, n)
def niveau3(v, n, libres):
    return "PARK" if {rule3} else "CONTINUE"
def niveau4(v, n):
    return niveau1(v, n)
'''


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.tmp = tempdir()

    def tearDown(self):
        self.tmp.cleanup()

    def config(self, text):
        path = Path(self.tmp.name) / "config.py"
        path.write_text(text, encoding="utf-8")
        return load_config(path)

    def test_real_config(self):
        config = load_config(ROOT / "CONFIG_TOURNOI.py")
        self.assertEqual(len(make_streets(config, 2)), len(config[2]["probas"]))

    def test_streets(self):
        config = self.config(CONFIG)
        self.assertEqual(make_streets(config, 1), make_streets(config, 1))       # même graine, mêmes rues
        for street in make_streets(config, 3):
            self.assertTrue(3 <= sum(street["free"]) <= 5)
            self.assertEqual(street["reveal"][1], f"{sum(street['free'])} places libres")
        self.assertEqual(make_streets(config, 2)[1]["reveal"][1], "9 places libres sur 10")
        self.assertNotEqual(make_streets(config, 1), make_streets(self.config(CONFIG.replace("= 7", "= 8")), 1))
        self.assertEqual((tenths(0.3), tenths(0.75)), ("3", "7,5"))

    def test_errors(self):
        for old, new in [('"proba": 0.5', '"proba": 5'), ('"probas": [0.2, 0.9]', '"probas": []'),
                         ('(3, 5)', '(6, 5)'), ('"longueur": 12, "proba"', '"proba"'),
                         ("VOITURES_PAR_GROUPE = 2", "VOITURES_PAR_GROUPE = 50"), ("NIVEAU_4 =", "X =")]:
            with self.assertRaises(ConfigError, msg=new):
                self.config(CONFIG.replace(old, new))
        with self.assertRaises(ConfigError):
            load_config(Path(self.tmp.name) / "absent.py")


class TestTournament(unittest.TestCase):
    def setUp(self):
        self.tmp = tempdir()
        self.subs = Path(self.tmp.name) / "subs"
        self.subs.mkdir()
        cfg = Path(self.tmp.name) / "config.py"
        cfg.write_text(CONFIG, encoding="utf-8")
        self.config = load_config(cfg)
        write_strategy(self.subs, "zoe.py", strategy(), "Zoé")
        write_strategy(self.subs, "adam.py", strategy("v[-1] and len(v) > 6"), "Adam")
        write_strategy(self.subs, "bug.py", strategy("v[99]"), "Bug")
        write_strategy(self.subs, "noniveau3.py", strategy().replace("def niveau3", "def niveau_3"), "Sans")
        write_strategy(self.subs, "_ignored.py", "x = ", "X")

    def tearDown(self):
        self.tmp.cleanup()

    def test_solo_level(self):
        data, problems = run_level(1, self.subs, self.config)
        self.assertEqual([p["name"] for p in data["players"]], ["Adam", "Bug", "Sans", "Zoé"])
        self.assertFalse(data["shared"])
        self.assertEqual(data["rounds"][0]["groups"], data["rounds"][1]["groups"])
        self.assertEqual(problems, [])

    def test_shared_level(self):
        data, problems = run_level(3, self.subs, self.config)
        self.assertTrue(data["shared"])
        self.assertEqual(len(data["players"]), 3)                          # « Sans » est exclu
        self.assertTrue(any("noniveau3.py (exclu)" in p for p in problems))
        self.assertTrue(any(p.startswith("❌ Bug") for p in problems))
        for rnd in data["rounds"]:
            self.assertEqual(sorted(sum(rnd["groups"], [])), sorted(rnd["results"]))
            self.assertTrue(all("message" not in res for res in rnd["results"].values()))
            for group in rnd["groups"]:         # deux voitures d'un même groupe : jamais la même place
                parked = [rnd["results"][pid]["slot"] for pid in group if rnd["results"][pid]["outcome"] == "parked"]
                self.assertEqual(len(parked), len(set(parked)))

    def test_save_and_final(self):
        results = Path(self.tmp.name) / "resultats"
        for level in (1, 3):
            data, _ = run_level(level, self.subs, self.config)
            self.assertEqual(save_results(data, results / f"niveau{level}.json"), 0)
            for r in (1, 2):                                   # le navigateur montre les 2 rounds
                self.assertTrue(mark_played(results / f"niveau{level}.json", r))
        self.assertFalse(mark_played(results / "niveau1.json", 2))          # déjà montré
        self.assertFalse(mark_played(results / "niveau1.json", 9))          # n'existe pas
        final, problems = final_ranking(results)
        self.assertEqual([k["level"] for k in final["levels"]], [1, 3])
        self.assertEqual(problems, ["⚠️  Sans : absent·e du niveau 3"])
        totals = {final["players"][int(s["id"][1:]) - 1]["name"]: s for s in final["standings"]}
        self.assertEqual(totals["Zoé"]["points"], sum(totals["Zoé"]["levels"].values()))
        self.assertEqual(final["standings"][0]["rank"], 1)
        # relancer un niveau identique garde sa progression
        data, _ = run_level(1, self.subs, self.config)
        self.assertEqual(save_results(data, results / "niveau1.json"), 2)

    def test_final_with_partial_levels(self):
        results = Path(self.tmp.name) / "resultats"
        rounds = {}
        for level in (1, 2, 4):
            data, _ = run_level(level, self.subs, self.config)
            save_results(data, results / f"niveau{level}.json")
            rounds[level] = data["rounds"]
        mark_played(results / "niveau1.json", 2)               # niveau 1 : complet
        mark_played(results / "niveau2.json", 1)               # niveau 2 : arrêté après le round 1
        final, problems = final_ranking(results)               # niveau 4 : jamais montré ; 3 : absent
        self.assertEqual(final["levels"], [{"level": 1, "played": 2, "total": 2},
                                           {"level": 2, "played": 1, "total": 2}])
        self.assertIn("ℹ️  Niveau 2 : arrêté après 1/2 rounds, compté tel quel", problems)
        self.assertTrue(any("Niveau 4" in p and "jamais montré" in p for p in problems))
        names = {p["id"]: p["name"] for p in data["players"]}
        expected = {names[s["id"]]: s["points"] for s in rounds[1][1]["standings"]}
        for s in rounds[2][0]["standings"]:                    # niveau 2 : seulement le round 1
            expected[names[s["id"]]] += s["points"]
        got = {final["players"][int(s["id"][1:]) - 1]["name"]: s["points"] for s in final["standings"]}
        self.assertEqual(got, expected)
        self.assertEqual(final_ranking(Path(self.tmp.name) / "vide")[0]["levels"], [])

    def test_folders(self):
        real, trial = Tournament(), Tournament(self.subs)
        self.assertEqual(real.submissions(2), ROOT / "soumissions" / "niveau2")
        self.assertEqual(real.results_file(2), ROOT / "resultats" / "niveau2.json")
        self.assertEqual((trial.submissions(2), trial.results), (self.subs, ROOT / "resultats_essai"))
        self.assertIn("4 fichiers", trial.summary(1))


if __name__ == "__main__":
    unittest.main(verbosity=1)
