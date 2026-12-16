"""Vérifie le fichier d'un élève et explique les erreurs graves en français simple.

Utilisé par tester.py (élève) et par le tournoi (qui exclut les fichiers inutilisables).
"""
from __future__ import annotations

import difflib
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .rules import LEVELS, arguments, function_name, normalize_decision, parameters, parse_street
from .runner import TIMEOUT, CallOutcome, StrategyRunner

FOLDER = "mon_code"
PLACEHOLDERS = {"", "ton prénom ici", "ton prenom ici", "ton prénom", "prénom", "prenom",
                "nom de ton équipe ici", "nom de ton equipe ici", "nom de l'équipe", "nom de l'equipe",
                "nom d'équipe", "nom d'equipe", "ton équipe", "équipe", "equipe"}
# Le nom affiché vient de NOM_EQUIPE (tournoi par équipes) ou de PRENOM (tournoi individuel).
NAME_EXAMPLES = {"NOM_EQUIPE": ('Écris le nom de ton équipe en haut du fichier, '
                                'par ex. NOM_EQUIPE = "Les Rennes Turbo".'),
                 "PRENOM": 'Écris ton prénom en haut du fichier, par ex. PRENOM = "Alice".'}

# Rues de test : la fonction est appelée sur chaque début de rue (place 1, places 1-2, ...).
TEST_STREETS = [parse_street(s) for s in (
    "..L...LL...L..L..L..", "L" * 20, "." * 20, ".L.L", "L",
    "....................L...L.......L.....L.",
)]


def signature(level: int) -> str:
    return f"def {function_name(level)}({', '.join(parameters(level))}):"


@dataclass
class Problem:
    message: str
    level: Optional[int] = None        # None = tout le fichier est concerné
    line: Optional[int] = None
    code: str = ""
    caret: Optional[int] = None
    situation: str = ""


@dataclass
class Report:
    name: str                                            # NOM_EQUIPE / PRENOM (ou le nom du fichier)
    problems: List[Problem] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    levels: Sequence[int] = LEVELS                       # niveaux vérifiés

    @property
    def ok(self) -> bool:
        return not self.problems

    def level_ok(self, level: int) -> bool:
        return not any(p.level in (None, level) for p in self.problems)


# ----------------------------------------------------------------------------
# Trouver le fichier de l'élève
# ----------------------------------------------------------------------------

def find_student_file(kit_root: Path) -> Tuple[Optional[Path], str]:
    """(fichier, "") si mon_code/ contient exactement un fichier .py, sinon (None, explication)."""
    folder = Path(kit_root) / FOLDER
    if not folder.is_dir():
        return None, f"❌ Dossier « {FOLDER} » introuvable : il doit être à côté de tester.py."
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix == ".py")
    if len(files) == 1:
        return files[0], ""
    if files:
        names = ", ".join(p.name for p in files)
        return None, (f"❌ {len(files)} fichiers .py dans « {FOLDER} » ({names}) : garde-en un seul.\n"
                      f"→ Range les autres dans un sous-dossier, par ex. « {FOLDER}/brouillons ».")
    others = ", ".join(p.name for p in folder.iterdir() if not p.name.startswith(".")) or "rien"
    return None, (f"❌ Aucun fichier .py dans « {FOLDER} » (il contient : {others}).\n"
                  f"→ Mets-y ton fichier de stratégie, avec l'extension .py.")


# ----------------------------------------------------------------------------
# Explications courtes
# ----------------------------------------------------------------------------

SYNTAX_HINTS = [
    (r"invalid character .*[“”‘’«»]", "guillemets « typographiques » : remplace-les par \" ou '."),
    (r"invalid (non-printable )?character", "caractère invalide : retape cette ligne au clavier."),
    (r"expected ':'", "il manque « : » à la fin de la ligne."),
    (r"was never closed|unexpected eof", "une parenthèse ou un crochet n'est jamais fermé."),
    (r"unmatched|does not match", "parenthèse ou crochet fermant en trop."),
    (r"unterminated string|eol while scanning", "un texte entre guillemets n'est pas fermé."),
    (r"unexpected indent", "ligne trop décalée : aligne-la avec celle du dessus."),
    (r"expected an indented block", "après « : », décale la ligne suivante de 4 espaces."),
    (r"unindent|tab", "décalages incohérents : utilise 4 espaces par niveau."),
    (r"maybe you meant '=='|cannot assign to (comparison|expression)",
     "pour comparer, écris == (un seul = sert à affecter)."),
    (r"'return' outside function", "return doit être dans la fonction (décalé sous def)."),
    (r"invalid decimal literal", "un nom ne peut pas commencer par un chiffre."),
    (r"perhaps you forgot a comma", "il manque probablement une virgule."),
]


def explain_syntax(info: Dict) -> str:
    msg = "tab" if info.get("exc_type") == "TabError" else (info.get("message") or "").lower()
    for pattern, hint in SYNTAX_HINTS:
        if re.search(pattern, msg):
            return "Erreur de syntaxe : " + hint
    return "Erreur de syntaxe : vérifie cette ligne et celle du dessus."


def explain_exception(out: CallOutcome, names: Sequence[str] = ()) -> str:
    if out.kind == "forbidden":
        return f"Opération interdite : {out.message}."
    if out.kind == "exit":
        return "N'appelle pas exit() ni quit()."
    exc, m = out.exc_type, out.message or ""
    if exc == "IndexError":
        return "IndexError : cette case n'existe pas. La place actuelle est places_visibles[-1]."
    if exc == "NameError":
        bad = (re.search(r"name '([^']+)'", m) or [None, ""])[1]
        if bad.upper() in ("PARK", "CONTINUE", "PARC", "PARQUE", "CONTINUER"):
            return f'{bad} sans guillemets : écris "{bad.upper()}".'
        if bad.lower() in ("true", "false"):
            return f"« {bad} » n'existe pas : écris True ou False."
        close = difflib.get_close_matches(bad, list(names) + ["places_visibles", "longueur_rue",
                                                              "places_libres", "len"], n=1, cutoff=0.6)
        return f"« {bad} » n'existe pas" + (f" (voulais-tu écrire « {close[0]} » ?)." if close else ".")
    if exc == "UnboundLocalError":
        return "Variable utilisée avant d'avoir reçu une valeur."
    if exc == "TypeError" and "indices must be integers" in m:
        return "Indice à virgule : utilise // au lieu de /."
    if exc == "TypeError" and "has no len()" in m:
        return "len() sur un nombre : longueur_rue est déjà un nombre."
    if exc == "ZeroDivisionError":
        return "Division par zéro."
    if exc == "RecursionError":
        return "La fonction s'appelle elle-même sans fin."
    if exc in ("ModuleNotFoundError", "ImportError"):
        return "Module introuvable : supprime cet import."
    return f"{exc} : {m}" if m else exc


def explain_value(value: Dict) -> str:
    if value.get("type") == "NoneType":
        return "La fonction ne renvoie rien (None) dans ce cas : il manque un return."
    return f'La fonction renvoie {value.get("shown", "?")} au lieu de "PARK" ou "CONTINUE".'


def situation(level: int, visible: List[bool], free: List[bool]) -> str:
    args = arguments(level, visible, free)
    shown = ", ".join(str(v) for v in visible) if len(visible) <= 6 else \
        f"{visible[0]}, …, {visible[-1]}  ({len(visible)} éléments)"
    text = f"places_visibles = [{shown}], longueur_rue = {args[1]}"
    return text + (f", places_libres = {args[2]}" if level == 3 else "")


# ----------------------------------------------------------------------------
# Vérification
# ----------------------------------------------------------------------------

def check(path, levels: Sequence[int] = LEVELS, try_calls: bool = True,
          timeout: float = TIMEOUT, teams: bool = True) -> Report:
    """Vérifie le fichier : syntaxe, NOM_EQUIPE (ou PRENOM), puis pour chaque niveau la fonction niveauK.

    try_calls=True appelle aussi chaque fonction sur les rues de test (tester.py).
    Le tournoi utilise try_calls=False : une erreur pendant la course se verra sur la voiture.
    teams choisit la variable demandée quand le fichier n'a ni NOM_EQUIPE ni PRENOM.
    """
    path = Path(path)
    report = Report(name=path.stem, levels=levels)
    if not path.read_bytes().strip():
        report.problems.append(Problem("Le fichier est vide (as-tu enregistré ?)."))
        return report
    with StrategyRunner(path, timeout=timeout) as runner:
        try:
            ready = runner.start()
        except Exception as e:  # noqa: BLE001
            report.problems.append(Problem(str(e)))
            return report
        syntax = ready.get("syntax_error")
        if syntax:
            report.problems.append(Problem(explain_syntax(syntax), line=syntax.get("line"),
                                           code=syntax.get("code", ""), caret=syntax.get("offset")))
            return report
        if ready.get("load_error"):
            report.problems.append(Problem("Impossible de lire le fichier."))
            return report
        info = runner.inspect()
        if not info.ok:
            message = ("Le code hors des fonctions tourne trop longtemps." if info.kind == "timeout"
                       else explain_exception(info))
            report.problems.append(Problem(message, line=info.line, code=info.code))
            return report
        _check_name(report, info.extra, teams)
        for level in levels:
            if _check_signature(report, info.extra, level) and try_calls:
                _try_calls(report, runner, level, info.extra.get("names", []))
    return report


def _check_name(report: Report, info: Dict, teams: bool = True):
    variable = info.get("name_variable") or ("NOM_EQUIPE" if teams else "PRENOM")
    value = info.get("name_value") or {}
    if value.get("type") != "str" or value.get("text", "").strip().lower() in PLACEHOLDERS:
        report.warnings.append(NAME_EXAMPLES[variable])
    else:
        report.name = " ".join(value["text"].split())[:20]


def _check_signature(report: Report, info: Dict, level: int) -> bool:
    name, functions = function_name(level), info.get("functions", {})
    target = functions.get(name)
    if target is None:
        close = difflib.get_close_matches(name, list(functions), n=1, cutoff=0.6)
        hint = f" (tu as écrit « {close[0]} » ?)" if close else f" : ajoute {signature(level)}"
        report.problems.append(Problem(f"Fonction {name} introuvable" + hint, level))
        return False
    params = target.get("params")
    if not target.get("is_function"):
        report.problems.append(Problem(f"{name} doit être une fonction : {signature(level)}", level))
        return False
    if params is not None:
        positional = [p for p in params if p["kind"] in ("POSITIONAL_ONLY", "POSITIONAL_OR_KEYWORD")]
        required = [p for p in positional if not p["default"]]
        varargs = any(p["kind"] == "VAR_POSITIONAL" for p in params)
        expected = len(parameters(level))
        if len(required) > expected or (len(positional) < expected and not varargs):
            report.problems.append(Problem(
                f"{name} doit avoir {expected} paramètres : {signature(level)}", level))
            return False
    return True


def _try_calls(report: Report, runner: StrategyRunner, level: int, names: List[str]):
    """Appelle la fonction sur chaque début de chaque rue de test ; s'arrête à la 1re erreur."""
    for free in TEST_STREETS:
        for slot in range(1, len(free) + 1):
            visible = free[:slot]
            out = runner.call(function_name(level), arguments(level, visible, free))
            where = situation(level, visible, free)
            if out.ok and normalize_decision(out.value.get("text") if out.value.get("type") == "str" else None):
                continue
            if out.ok:
                problem = Problem(explain_value(out.value), level, situation=where)
            elif out.kind == "timeout":
                problem = Problem(f"Trop lente (plus de {TIMEOUT:g} s) : boucle infinie ?", level, situation=where)
            elif out.kind in ("exception", "forbidden", "exit"):
                problem = Problem(explain_exception(out, names), level, out.line, out.code, situation=where)
            else:
                problem = Problem("Le programme s'est arrêté brutalement.", level, situation=where)
            report.problems.append(problem)
            return


# ----------------------------------------------------------------------------
# Affichage dans le terminal
# ----------------------------------------------------------------------------

def render(report: Report, color: Optional[bool] = None) -> str:
    if color is None:
        color = hasattr(sys.stdout, "isatty") and sys.stdout.isatty() and not os.environ.get("NO_COLOR")
        if color and os.name == "nt":
            os.system("")          # active les couleurs dans la console Windows

    def c(code, text):
        return f"\033[{code}m{text}\033[0m" if color else text

    def show(problem: Problem, title: str):
        where = f"ligne {problem.line} — " if problem.line else ""
        lines.append(c("31", f"❌ {title}{where}{problem.message}"))
        if problem.code:
            lines.append(c("2", "   │ ") + problem.code.rstrip())
            if problem.caret:
                lines.append(c("2", "   │ ") + " " * max(0, problem.caret - 1) + c("31", "^"))
        if problem.situation:
            lines.append(c("2", f"   Situation : {problem.situation}"))

    lines: List[str] = []
    for problem in report.problems:
        if problem.level is None:
            show(problem, "")
    if not any(p.level is None for p in report.problems):
        for level in report.levels:
            problem = next((p for p in report.problems if p.level == level), None)
            if problem:
                show(problem, f"{function_name(level)} : ")
            else:
                lines.append(c("32", f"✅ {function_name(level)}"))
    for warning in report.warnings:
        lines.append(c("33", f"⚠️  {warning}"))
    return "\n".join(lines)
