PRENOM = "David"

def niveau1(places_visibles, longueur_rue):
    # Estime la proportion de places libres et attend selon le risque.
    place = len(places_visibles)
    densite = sum(places_visibles) / place
    restantes = longueur_rue - place
    risque = (1 - densite) ** restantes if densite < 1 else 0
    if places_visibles[-1] and (risque > 0.25 or restantes == 0):
        return "PARK"
    return "CONTINUE"


def niveau2(places_visibles, longueur_rue):
    return niveau1(places_visibles, longueur_rue)


def niveau3(places_visibles, longueur_rue, places_libres):
    # Se gare quand il reste moins de 3 places libres devant.
    if places_visibles[-1] and places_libres - sum(places_visibles) < 3:
        return "PARK"
    return "CONTINUE"


def niveau4(places_visibles, longueur_rue):
    restantes = longueur_rue - len(places_visibles)
    if places_visibles[-1] and 0.3 * restantes < 5:
        return "PARK"
    return "CONTINUE"
