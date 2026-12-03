# ============================================================
#  CORRIGÉ — Ça passe ou ça gare
# ============================================================

PRENOM = "Corrigé"

# Les informations de l'énoncé
PROBA_NIVEAU_1 = 0.3          # « en moyenne 3 places libres sur 10 »
PROBA_MIN = 0.2              # niveau 2 : « entre 2 places libres sur 10...
PROBA_MAX = 0.9              #            ... et 9 places libres sur 10 »
PROBA_NIVEAU_4 = 0.6          # « en moyenne 6 places libres sur 10 »
VOITURES = 12                # niveaux 3 et 4 : jusqu'à 12 voitures dans la rue


# ------------------------------------------------------------
#  L'outil de base : combien de points si je continue ?
# ------------------------------------------------------------
# Imaginons que je passe la place actuelle, puis que je me gare à la
# PREMIÈRE place libre suivante. La place j sera cette première place libre si :
#   - toutes les places entre ici et j sont occupées,
#   - et la place j est libre (probabilité p).
# Elle me rapporterait j points. En additionnant « points x probabilité »
# pour toutes les places j, on obtient les points que j'espère en moyenne.
# (S'il n'y a plus aucune place libre, c'est le mur : 0 point.)

def points_esperes_en_continuant(place, longueur_rue, p):
    total = 0
    proba_tout_occupe = 1        # probabilité que les places depuis ici soient toutes occupées
    for j in range(place + 1, longueur_rue + 1):
        total = total + j * proba_tout_occupe * p
        proba_tout_occupe = proba_tout_occupe * (1 - p)
    return total


# ------------------------------------------------------------
#  Niveau 1 : on connaît la probabilité p
# ------------------------------------------------------------
# Sur une place libre, je compare :
#   - me garer ici : `place` points, à coup sûr ;
#   - continuer : en moyenne points_esperes_en_continuant(...) points.
# Je me gare si me garer rapporte au moins autant.
# Avec 20 places et p = 0.3, cela donne : « je me gare à la première place
# libre à partir de la place 15 ».
#
# Pour les curieux : on peut démontrer qu'aucune stratégie ne fait mieux en
# moyenne. Avec un peu de calcul, la règle devient :
#     (1 - p) ** places_restantes  >=  1 / (1 + p * longueur_rue)

def niveau1(places_visibles, longueur_rue):
    place = len(places_visibles)
    if not places_visibles[-1]:
        return "CONTINUE"
    if place >= points_esperes_en_continuant(place, longueur_rue, PROBA_NIVEAU_1):
        return "PARK"
    return "CONTINUE"


# ------------------------------------------------------------
#  Niveau 2 : on ne connaît pas p... alors on l'estime
# ------------------------------------------------------------
# La meilleure idée simple : la proportion de places libres déjà vues.
# Si j'ai vu 4 places libres sur 10, j'estime p = 0.4.
# L'énoncé dit que p est entre 0.2 et 0.9 : on reste dans ces limites
# (au début, après 1 ou 2 places, l'estimation peut être très fausse).
# Ensuite, on applique exactement la règle du niveau 1.

def estimer_proba(places_visibles):
    p = sum(places_visibles) / len(places_visibles)     # True compte pour 1, False pour 0
    if p < PROBA_MIN:
        p = PROBA_MIN
    if p > PROBA_MAX:
        p = PROBA_MAX
    return p


def niveau2(places_visibles, longueur_rue):
    place = len(places_visibles)
    if not places_visibles[-1]:
        return "CONTINUE"
    p = estimer_proba(places_visibles)
    if place >= points_esperes_en_continuant(place, longueur_rue, p):
        return "PARK"
    return "CONTINUE"


# ------------------------------------------------------------
#  Niveau 3 : rue partagée, on connaît le nombre de places libres
# ------------------------------------------------------------
# Toutes les voitures avancent ensemble : les places libres DEVANT moi
# n'ont encore été prises par personne. Je peux donc les compter :
#     libres_devant = places_libres - places libres déjà vues (celle-ci comprise)
#
# Version très prudente : me garer dès que libres_devant < VOITURES.
#   -> Même si toutes les autres voitures continuent, je suis sûr de me garer...
#      mais je me gare souvent bien trop tôt.
# En réalité, les autres voitures se garent aussi en chemin : vers la fin,
# il en reste moins. On parie qu'il en reste à peu près la moitié.
# Ce n'est qu'un pari : tout dépend de la stratégie des autres !
# (Des simulations montrent que ce pari marche bien contre beaucoup de stratégies.)

def niveau3(places_visibles, longueur_rue, places_libres):
    if not places_visibles[-1]:
        return "CONTINUE"
    libres_devant = places_libres - sum(places_visibles)
    if libres_devant < VOITURES // 2:
        return "PARK"
    return "CONTINUE"


# ------------------------------------------------------------
#  Niveau 4 : rue partagée, sans connaître le nombre de places libres
# ------------------------------------------------------------
# Même idée qu'en niveau 3, mais il faut ESTIMER les places libres devant moi :
# il reste `restantes` places, chacune libre avec la probabilité p,
# donc en moyenne p * restantes places libres.

def niveau4(places_visibles, longueur_rue):
    if not places_visibles[-1]:
        return "CONTINUE"
    restantes = longueur_rue - len(places_visibles)
    libres_devant = PROBA_NIVEAU_4 * restantes
    if libres_devant < VOITURES // 2:
        return "PARK"
    return "CONTINUE"
