PRENOM = "Léa"

compteur = 0


def niveau1(places_visibles, longueur_rue):
    # Essaie de garder une mémoire entre les appels (ne marche pas : remise à zéro).
    global compteur
    compteur += 1
    if places_visibles[-1] and compteur >= 3:
        return "PARK"
    if places_visibles[-1] and len(places_visibles) > 14:
        return "PARK"
    return "CONTINUE"


def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)


def niveau3(places_visibles, longueur_rue, places_libres):
    return niveau1(places_visibles, longueur_rue)


def niveau4(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)
