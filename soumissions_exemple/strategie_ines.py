PRENOM = "Inès"

def phase1(places_visibles, longueur_rue):
    # Gourmand : uniquement les 2 dernières places, comme Jules et Mathis
    if len(places_visibles) >= longueur_rue - 1 and places_visibles[-1]:
        return "PARK"
    return "CONTINUE"


def phase2(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)


def phase3(places_visibles, longueur_rue, places_libres):
    return phase1(places_visibles, longueur_rue)


def phase4(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)
