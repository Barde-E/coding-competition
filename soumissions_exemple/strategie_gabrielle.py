PRENOM = "Gabrielle"

def niveau1(places_visibles, longueur_rue):
    # BUG : regarde la première place au lieu de la place actuelle.
    if places_visibles[0] and len(places_visibles) > 8:
        return "PARK"
    return "CONTINUE"


def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)


def niveau3(places_visibles, longueur_rue, places_libres):
    return niveau1(places_visibles, longueur_rue)


def niveau4(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)
