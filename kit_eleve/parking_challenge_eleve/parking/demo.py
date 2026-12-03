"""Démo élève : la voiture de l'élève sur 3 rues fixes, pour les niveaux 1 et 2.

Les rues doivent correspondre à l'énoncé (longueur et proportion de places libres) :
si vous changez NIVEAU_1 ou NIVEAU_2 dans CONFIG_TOURNOI.py, adaptez-les ici.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .check import PLACEHOLDERS, find_student_file
from .rules import drive, parse_street
from .runner import StrategyRunner

# L = place libre, . = place occupée
DEMO_STREETS = {
    1: [                                   # niveau 1 : en général 3 places libres sur 10
        "..L....L.L..L...L.L.",
        ".L..L.L.......L....L",
        "L.L..L.L..L.........",
    ],
    2: [                                   # niveau 2 : entre 2 et 9 places libres sur 10
        "...L.....L.......L..",
        "L.LL..L.L.LL..L.L.L.",
        "LLLLL.LLLLLLLL.LLLLL",
    ],
}
COLORS = ["#4da3ff", "#b26bff", "#2fd2b0"]


def run_demo(kit_root: Path, level: int, query: Dict[str, str]) -> Dict[str, Any]:
    """Réponse de /api/demo?rue=2 : la course de l'élève (niveau 1 ou 2), calculée maintenant."""
    rue = int(query["rue"]) if query.get("rue") in ("1", "2", "3") else 1
    path, problem = find_student_file(kit_root)
    if problem:
        return {"problem": problem}
    free = parse_street(DEMO_STREETS[level][rue - 1])
    with StrategyRunner(path) as runner:
        info = runner.inspect()
        prenom = info.extra.get("prenom", {}) if info.ok else {}
        name = prenom.get("text", "").strip() if prenom.get("type") == "str" else ""
        if name.lower() in PLACEHOLDERS:
            name = "Ma voiture"
        result = drive(free, {"me": runner.car(level, free)})["me"]
    return {"name": name or path.stem, "level": level, "rue": rue,
            "street": {"free": free, "color": COLORS[rue - 1]}, "result": result}
