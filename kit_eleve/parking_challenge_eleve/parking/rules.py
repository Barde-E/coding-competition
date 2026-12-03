"""Règles du jeu : les niveaux, les rues, une course, le classement.

Aucun code d'élève ici : chaque voiture est représentée par une fonction
`decide(places_visibles) -> Decision` fournie par runner.py (ou par les tests).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence

LEVELS = (1, 2, 3, 4)
PARK, CONTINUE = "PARK", "CONTINUE"
_ACCEPTED = {"PARK": PARK, "PARC": PARK, "PARQUE": PARK, "CONTINUE": CONTINUE, "CONTINUER": CONTINUE}


# ----------------------------------------------------------------------------
# Les 4 niveaux
# ----------------------------------------------------------------------------

def function_name(level: int) -> str:
    return f"niveau{level}"


def parameters(level: int) -> List[str]:
    """Niveau 3 : on donne en plus le nombre de places libres de la rue."""
    names = ["places_visibles", "longueur_rue"]
    return names + ["places_libres"] if level == 3 else names


def arguments(level: int, visible: List[bool], free: List[bool]) -> List[Any]:
    """Les valeurs passées à la fonction de l'élève (dans l'ordre de parameters()).

    visible = les places déjà vues ; free = toute la rue (pour sa longueur et ses places libres).
    """
    args = [list(visible), len(free)]
    return args + [sum(free)] if level == 3 else args


def is_shared(level: int) -> bool:
    """Niveaux 3 et 4 : toutes les voitures d'un groupe partagent la même rue."""
    return level >= 3


# ----------------------------------------------------------------------------
# Rues
# ----------------------------------------------------------------------------

def random_street(n: int, p: float, rng: random.Random) -> List[bool]:
    """Chaque place est libre avec la probabilité p, indépendamment des autres."""
    return [rng.random() < p for _ in range(n)]


def street_with_free(n: int, k: int, rng: random.Random) -> List[bool]:
    """Exactement k places libres, placées au hasard."""
    chosen = set(rng.sample(range(n), k))
    return [i in chosen for i in range(n)]


def parse_street(text: str) -> List[bool]:
    """ "..L..L" -> [False, False, True, False, False, True] (L = libre)."""
    return [c == "L" for c in text.replace(" ", "")]


# ----------------------------------------------------------------------------
# Une course
# ----------------------------------------------------------------------------

@dataclass
class Decision:
    """La réponse d'une voiture pour une place (ou l'erreur de son programme)."""
    value: Any = None          # valeur renvoyée par la fonction
    shown: str = ""            # forme affichable, ex. '"Parc"' ou 'None'
    error: str = ""            # étiquette courte de l'erreur, ex. "IndexError" ("" = pas d'erreur)
    message: str = ""          # description courte de l'erreur


def normalize_decision(value: Any) -> Optional[str]:
    """PARK / CONTINUE (+ PARC, PARQUE, CONTINUER ; majuscules et espaces ignorés), sinon None."""
    if not isinstance(value, str):
        return None
    return _ACCEPTED.get(value.strip().upper())


def drive(free: List[bool], cars: Dict[str, Callable[[List[bool]], Decision]],
          rng: Optional[random.Random] = None) -> Dict[str, Dict[str, Any]]:
    """Fait rouler des voitures ensemble, place par place, dans la même rue.

    Avec une seule voiture, c'est une course en solo (niveaux 1 et 2).
    À chaque place, chaque voiture encore en route répond PARK ou CONTINUE :
      - PARK sur une place occupée : accident ;
      - plusieurs PARK sur la même place libre : tirage au sort, les perdantes
        continuent (la place reste « libre » dans places_visibles) ;
      - au bout de la rue : le mur, accident.
    Résultat par voiture : outcome ("parked", "crash_occupied", "crash_wall", "error"),
    slot (place où elle s'arrête, n + 1 = le mur), points, crash, et selon le cas
    label/message (erreur) et missed (places perdues au tirage au sort).
    """
    rng = rng or random.Random(0)
    n = len(free)
    results: Dict[str, Dict[str, Any]] = {}
    missed: Dict[str, List[int]] = {car: [] for car in cars}
    for slot in range(1, n + 1):
        wanting = []
        for car, decide in cars.items():
            if car in results:
                continue
            d = decide(list(free[:slot]))
            answer = normalize_decision(d.value) if not d.error else None
            if d.error:
                results[car] = _result("error", slot, d.error, d.message)
            elif answer is None:
                results[car] = _result("error", slot, "Réponse invalide",
                                       f'renvoie {d.shown or "rien"} au lieu de "PARK" ou "CONTINUE"')
            elif answer == PARK:
                wanting.append(car)
        if wanting and not free[slot - 1]:
            for car in wanting:
                results[car] = _result("crash_occupied", slot)
        elif wanting:
            winner = rng.choice(wanting)
            results[winner] = _result("parked", slot)
            for car in wanting:
                if car != winner:
                    missed[car].append(slot)
    for car in cars:
        results.setdefault(car, _result("crash_wall", n + 1))
        if missed[car]:
            results[car]["missed"] = missed[car]
    return results


def _result(outcome: str, slot: int, label: str = "", message: str = "") -> Dict[str, Any]:
    res = {"outcome": outcome, "slot": slot,
           "points": slot if outcome == "parked" else 0, "crash": outcome != "parked"}
    if label:
        res["label"], res["message"] = label, message
    return res


# ----------------------------------------------------------------------------
# Classement et groupes
# ----------------------------------------------------------------------------

def standings(previous_order: Sequence[str], points: Dict[str, int],
              crashes: Dict[str, int]) -> List[Dict[str, Any]]:
    """Plus de points d'abord. Même nombre de points = même rang.

    Les rangs se suivent sans trou : avec trois premiers ex aequo, le suivant est 2e
    (médaille d'argent), pas 4e. Entre ex aequo, l'ordre d'affichage est : moins
    d'accidents, puis l'ordre précédent.
    """
    position = {pid: i for i, pid in enumerate(previous_order)}
    order = sorted(previous_order, key=lambda p: (-points[p], crashes[p], position[p]))
    rows: List[Dict[str, Any]] = []
    for i, pid in enumerate(order):
        tied = i > 0 and points[pid] == points[order[i - 1]]
        rank = rows[-1]["rank"] + (0 if tied else 1) if rows else 1
        rows.append({"id": pid, "points": points[pid], "crashes": crashes[pid], "rank": rank})
    return rows


def split_groups(ids: Sequence[str], size: int) -> List[List[str]]:
    """Groupes consécutifs équilibrés d'au plus `size` joueurs (ex. 18 joueurs, size 8 -> 6, 6, 6)."""
    ids = list(ids)
    if not ids:
        return []
    count = math.ceil(len(ids) / max(1, size))
    base, extra = divmod(len(ids), count)
    groups, start = [], 0
    for g in range(count):
        end = start + base + (1 if g < extra else 0)
        groups.append(ids[start:end])
        start = end
    return groups
