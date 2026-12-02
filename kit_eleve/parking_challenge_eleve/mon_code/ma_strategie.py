
PRENOM = "Ton prénom ici"

def phase1(places_visibles, longueur_rue):
    # Stratégie prudente : se parquer à la première place libre

    # soit true (libre) soit false (occupée)
    place_actuelle = places_visibles[-1]

    if place_actuelle:
        return "PARK"
    else:
        return "CONTINUE"


def phase2(places_visibles, longueur_rue):
    pass


def phase3(places_visibles, longueur_rue, places_libres):
    pass


def phase4(places_visibles, longueur_rue):
    pass
