# 🎄 Forward-Only Parking Challenge — guide des enseignant·e·s

## Le principe

Une voiture avance dans une rue à sens unique, sans jamais pouvoir reculer. À chaque place, le programme
de l'élève répond `"PARK"` ou `"CONTINUE"`. Se garer sur une place libre rapporte **le numéro de la
place** en points. Se garer sur une place occupée, arriver au mur ou planter rapporte 0 point. Il faut
donc se garer le plus loin possible, sans rater la dernière place libre.

La compétition se joue en 4 phases, de plus en plus difficiles. Chaque élève a **un seul fichier** avec
4 fonctions, et le renvoie à chaque phase. Le tournoi de la phase K n'appelle que `phaseK`.

| Phase | Fonction | Ce que l'élève sait | La rue |
|---|---|---|---|
| 1 | `phase1(places_visibles, longueur_rue)` | la proportion de places libres (énoncé) | une voiture par rue |
| 2 | `phase2(places_visibles, longueur_rue)` | « entre 2 et 9 places libres sur 10 » | une voiture par rue, une proportion différente à chaque round |
| 3 | `phase3(places_visibles, longueur_rue, places_libres)` | le nombre exact de places libres | **rue partagée** par tout un groupe |
| 4 | `phase4(places_visibles, longueur_rue)` | la proportion de places libres (énoncé) | **rue partagée** |

- `places_visibles` : les places déjà vues, la dernière étant la place actuelle. `True` veut dire libre.
- **Rue partagée :**
  - les voitures d'un groupe avancent ensemble ;
  - si plusieurs voitures veulent la même place, un tirage au sort désigne celle qui se gare, et les autres continuent ;
  - une place prise par une autre voiture reste `True` pour les autres ;
  - les groupes sont remélangés à chaque round.
- **Classement :** total des points, et les ex aequo partagent le rang. Le classement final additionne toutes les phases.

Il faut Python ≥ 3.9 et un navigateur. Tout fonctionne hors ligne, sans rien installer.

## Préparer le cours

1. **Réglez `CONFIG_TOURNOI.py`.** Il contient les 4 phases (longueur, proportion, nombre de rounds), la
   taille des groupes, la vitesse et la graine (même graine = mêmes rues et mêmes tirages).
2. **Gardez les mêmes valeurs partout :**
   - dans la config ;
   - dans l'énoncé PDF ;
   - dans les constantes en haut de `corrige/strategie_corrige.py` ;
   - dans les rues de démo des phases 1 et 2 (`kit_eleve/parking_challenge_eleve/parking/demo.py`).
3. **Préparez le kit élève.** Posez `enonce.pdf` dans `kit_eleve/parking_challenge_eleve/`, puis lancez :
   ```bash
   python3 creer_kit_eleve.py
   ```
   Le script crée `kit_eleve/parking_challenge_eleve.zip`, à distribuer. Il signale aussi les oublis.

Le kit élève est le dossier `kit_eleve/parking_challenge_eleve/` tel quel. Ce dossier contient aussi le
moteur que le tournoi utilise : il n'existe qu'une seule version du code.

Côté élève, `python tester.py` demande quelle phase tester (1 à 4). Il vérifie alors les erreurs graves
de cette fonction : syntaxe, mauvais paramètres, plantage, réponse invalide, lenteur. Il montre la ligne
fautive. Si tout va bien, il ouvre la démo pour les phases 1 et 2 (3 rues fixes). Les phases 3 et 4 n'ont
pas de démo, car elles se jouent à plusieurs.

## Pendant le cours

```bash
python3 tournoi.py 1        # phase 1 : lit soumissions/phase1/, enregistre resultats/phase1.json
python3 tournoi.py final    # podium et classement final, à partir de resultats/
```

1. Copiez les fichiers rendus dans `soumissions/phaseK/`. Le nom affiché vient de `PRENOM`, donc le nom
   du fichier n'a pas d'importance.
2. Lancez `python3 tournoi.py K`. Le terminal liste les fichiers exclus (⛔), les codes qui plantent (❌)
   et les `PRENOM` manquants (⚠️). Puis la page s'ouvre.
3. Au projecteur, chaque round se déroule en trois temps :
   - chaque groupe traverse la rue ;
   - l'écran montre ce que la rue contenait ;
   - le classement s'affiche.

Touches : `Entrée` = bouton suivant, `Espace` = pause, `F` = plein écran.

À la fin, `tournoi.py final` dévoile le podium : 3e, puis 2e, puis 1re place. Il affiche ensuite le
classement complet. Les élèves sont reconnus d'une phase à l'autre par leur `PRENOM`.

**Pour essayer sans élèves :**
```bash
python3 tournoi.py 3 soumissions_exemple
```
Les résultats vont dans `resultats_essai/`, et `python3 tournoi.py final resultats_essai` affiche leur podium.

## Le corrigé (`corrige/strategie_corrige.py`)

- **Phase 1 :** se garer sur une place libre si son numéro est au moins égal aux points espérés en
  continuant. C'est la stratégie optimale (avec 20 places et p = 0.3 : à partir de la place 15).
- **Phase 2 :** même règle, mais p est estimée par la proportion de places libres déjà vues.
- **Phases 3 et 4 :** on se gare dès qu'il reste devant moins de places libres que la moitié des
  voitures. En phase 3, ce nombre est exact ; en phase 4, on l'estime par `p × places restantes`.
  C'est un pari sur le comportement des autres, le plus solide en simulation.

## Le code

```
CONFIG_TOURNOI.py      réglages (à modifier)
tournoi.py             le tournoi : calcul des courses, résultats, classement final
creer_kit_eleve.py     crée le zip du kit élève
tests.py               tests automatiques : python3 tests.py
web_tournoi/           pages du projecteur (rue partagée, classements, podium)
corrige/               corrigé commenté
soumissions/phaseK/    fichiers rendus par les élèves
soumissions_exemple/   élèves fictifs, dont certains avec des bugs exprès
kit_eleve/parking_challenge_eleve/
  tester.py            vérification + démo (élève)
  mon_code/            fichier de départ ma_strategie.py
  parking/             moteur : règles, exécution isolée du code élève, vérification, serveur web
  web/                 page de démo, animations, sons et styles communs
```

Chaque fichier élève tourne dans un processus séparé, ré-exécuté à chaque décision (2 s maximum). Les
variables globales ne servent donc pas de mémoire. Les fichiers, le réseau et `input()` sont bloqués.
Cette isolation suffit pour une classe, pas contre du code malveillant.
