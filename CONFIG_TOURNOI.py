# ============================================================
#  Configuration du tournoi — à modifier à la main
# ============================================================
#
#  Les valeurs connues des élèves (longueur, « 3 places sur 10 »...) doivent
#  correspondre à l'énoncé PDF, aux rues de démo (kit_eleve/parking_challenge_eleve/parking/demo.py) et au corrigé.

# Phases 3 et 4 : nombre maximum de voitures dans la même rue.
# Phases 1 et 2 : nombre maximum de voitures affichées en même temps.
# Les groupes sont équilibrés : 18 élèves -> 3 groupes de 6.
VOITURES_PAR_GROUPE = 12

# Vitesse de l'animation (secondes pour avancer d'une place).
SECONDES_PAR_PLACE = 1.6

# Même graine = mêmes rues et mêmes tirages au sort à chaque lancement.
GRAINE = 2026

# Phase 1 : une voiture par rue ; chaque place est libre avec la probabilité "proba".
PHASE_1 = {"longueur": 20, "proba": 0.3, "rounds": 5}

# Phase 2 : une voiture par rue ; une probabilité par round (les élèves ne la connaissent pas).
PHASE_2 = {"longueur": 20, "probas": [0.2, 0.9, 0.5, 0.75, 0.35]}

# Phase 3 : rue partagée ; nombre de places libres tiré entre min et max (donné aux élèves).
PHASE_3 = {"longueur": 25, "libres": (12, 20), "rounds": 5}

# Phase 4 : rue partagée ; chaque place est libre avec la probabilité "proba".
PHASE_4 = {"longueur": 25, "proba": 0.6, "rounds": 5}
