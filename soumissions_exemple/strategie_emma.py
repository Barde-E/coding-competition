PRENOM = "Emma"

def phase1(places_visibles, longueur_rue):
    # Vise les 4 dernières places, comme Oscar
    if len(places_visibles) >= longueur_rue - 3 and places_visibles[-1]:
        return "park"
    return "continue"


def phase2(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)


def phase3(places_visibles, longueur_rue, places_libres):
    return phase1(places_visibles, longueur_rue)


def phase4(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)
