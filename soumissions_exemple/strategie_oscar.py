PRENOM = "Oscar"

def niveau1(places_visibles, longueur_rue):
    # Vise les 4 dernières places, comme Emma
    if len(places_visibles) >= longueur_rue - 3 and places_visibles[-1]:
        return "park"
    return "continue"


def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)


def niveau3(places_visibles, longueur_rue, places_libres):
    return niveau1(places_visibles, longueur_rue)


def niveau4(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)
