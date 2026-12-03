PRENOM = "Mathis"

def niveau1(places_visibles, longueur_rue):
    # Gourmand : uniquement les 2 dernières places, comme Jules et Inès
    if len(places_visibles) >= longueur_rue - 1 and places_visibles[-1]:
        return "PARK"
    return "CONTINUE"


def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)


def niveau3(places_visibles, longueur_rue, places_libres):
    return niveau1(places_visibles, longueur_rue)


def niveau4(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)
