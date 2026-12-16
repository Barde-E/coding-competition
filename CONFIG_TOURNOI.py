# ============================================================
#  Configuration du tournoi — à modifier à la main
# ============================================================
#
#  Les valeurs connues des élèves (longueur, « 3 places sur 10 »...) doivent
#  correspondre à l'énoncé PDF, aux rues de démo (kit_eleve/parking_challenge_eleve/parking/demo.py) et au corrigé.

# Titre affiché au projecteur, et neige qui tombe en fond (pour Noël).
TITRE = "Tournoi de Noël"
NEIGE = True

# Tournoi par équipes (True) ou individuel (False).
#   True  : chaque fichier donne le nom de l'équipe dans NOM_EQUIPE = "...".
#   False : chaque fichier donne le prénom de l'élève dans PRENOM = "...".
# creer_kit_eleve.py adapte la première ligne de mon_code/ma_strategie.py en conséquence
# (pensez aussi à l'énoncé). Le tournoi accepte les deux variables dans les fichiers rendus.
EQUIPES = True

# Niveaux 3 et 4 : nombre maximum de voitures dans la même rue (12 au plus, pour l'affichage).
# Niveaux 1 et 2 : nombre maximum de voitures affichées en même temps.
# Les groupes sont équilibrés : 20 élèves -> 2 groupes de 10 ; 30 élèves -> 3 groupes de 10.
# Le nombre de voitures par rue est annoncé aux élèves avant les niveaux 3 et 4 (voir le README).
VOITURES_PAR_GROUPE = 12

# Vitesse de l'animation (secondes pour avancer d'une place).
SECONDES_PAR_PLACE = 1.6

# Même graine = mêmes rues et mêmes tirages au sort à chaque lancement.
GRAINE = 2026

# Niveau 1 : une voiture par rue ; chaque place est libre avec la probabilité "proba".
NIVEAU_1 = {"longueur": 20, "proba": 0.3, "rounds": 5}

# Niveau 2 : une voiture par rue ; une probabilité par round (les élèves ne la connaissent pas).
NIVEAU_2 = {"longueur": 20, "probas": [0.2, 0.9, 0.5, 0.75, 0.35]}

# Niveau 3 : rue partagée ; nombre de places libres tiré entre min et max (donné aux élèves).
NIVEAU_3 = {"longueur": 25, "libres": (12, 20), "rounds": 5}

# Niveau 4 : rue partagée ; chaque place est libre avec la probabilité "proba".
NIVEAU_4 = {"longueur": 25, "proba": 0.6, "rounds": 5}
