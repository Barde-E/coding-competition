PRENOM = "Gabrielle"

def phase1(places_visibles, longueur_rue):
    # BUG : regarde la première place au lieu de la place actuelle.
    if places_visibles[0] and len(places_visibles) > 8:
        return "PARK"
    return "CONTINUE"


def phase2(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)


def phase3(places_visibles, longueur_rue, places_libres):
    return phase1(places_visibles, longueur_rue)


def phase4(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)
