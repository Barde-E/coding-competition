
NOM_EQUIPE = "Nom de ton équipe ici"

def niveau1(places_visibles, longueur_rue):
    # Stratégie prudente : se parquer à la première place libre

    # soit True (libre) soit False (occupée)
    place_actuelle = places_visibles[-1]

    if place_actuelle:
        return "PARK"
    else:
        return "CONTINUE"


def niveau2(places_visibles, longueur_rue):
    pass


def niveau3(places_visibles, longueur_rue, places_libres):
    pass


def niveau4(places_visibles, longueur_rue):
    pass
