PRENOM = "Chloé"

def phase1(places_visibles, longueur_rue):
    # Prudente : première place libre.
    return "PARK" if places_visibles[-1] else "CONTINUE"


def phase2(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)


def phase3(places_visibles, longueur_rue, places_libres):
    return phase1(places_visibles, longueur_rue)


def phase4(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)
