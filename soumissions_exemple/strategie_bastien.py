PRENOM = "Bastien"

def phase1(places_visibles, longueur_rue):
    # Règle des 37 % : observer, puis prendre la première place libre.
    place = len(places_visibles)
    if place < 0.37 * longueur_rue:
        return "continuer"
    if places_visibles[-1]:
        return "Parc"
    return "continuer"


def phase2(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)


def phase3(places_visibles, longueur_rue, places_libres):
    return phase1(places_visibles, longueur_rue)


def phase4(places_visibles, longueur_rue):
    return phase1(places_visibles, longueur_rue)
