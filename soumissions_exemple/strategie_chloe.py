PRENOM = "Chloé"

def niveau1(places_visibles, longueur_rue):
    # Prudente : première place libre.
    return "PARK" if places_visibles[-1] else "CONTINUE"


def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)


def niveau3(places_visibles, longueur_rue, places_libres):
    return niveau1(places_visibles, longueur_rue)


def niveau4(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)
