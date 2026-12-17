![Ça passe ou ça gare : une voiture rouge s'apprête à se garer sur la seule place libre](images/affiche.png)

**Un défi de programmation en classe.** Une voiture avance dans une rue à sens unique, place après place,
sans jamais pouvoir reculer. À chaque place, le programme de l'élève répond `"PARK"` ou `"CONTINUE"`.

- Se garer sur une place libre rapporte **le numéro de la place** en points.
- Se garer sur une place occupée, arriver au mur ou planter rapporte 0 point.

Il faut donc se garer le plus loin possible… sans rater la dernière place libre. Le tournoi se joue en
**4 niveaux**, de plus en plus difficiles, et chaque niveau est rejoué en grand au projecteur.

| Niveau | Fonction | Ce que l'élève sait | La rue |
|---|---|---|---|
| 1 | `niveau1(places_visibles, longueur_rue)` | la proportion de places libres | une voiture par rue |
| 2 | `niveau2(places_visibles, longueur_rue)` | « entre 2 et 9 places libres sur 10 » | une proportion différente à chaque round |
| 3 | `niveau3(places_visibles, longueur_rue, places_libres)` | le nombre exact de places libres et le nombre de voitures | **rue partagée** par tout un groupe |
| 4 | `niveau4(places_visibles, longueur_rue)` | la proportion de places libres et le nombre de voitures | **rue partagée** |

`places_visibles` contient les places déjà vues (`True` = libre), la dernière étant la place actuelle.
Dans une **rue partagée**, les voitures d'un groupe avancent ensemble ; si plusieurs veulent la même place,
un tirage au sort désigne celle qui se gare, les autres continuent. Le nombre de voitures par rue (entre 8
et 12 en pratique) est **annoncé aux élèves** : ils l'écrivent eux-mêmes dans leur code, il n'est pas
passé à la fonction.

Il faut Python ≥ 3.9 et un navigateur. Tout fonctionne hors ligne, sans rien installer.

## Déroulement

### 1. Préparer la configuration

Tout se règle dans [`CONFIG_TOURNOI.py`](CONFIG_TOURNOI.py) : les 4 niveaux (longueur de la rue,
proportion de places libres, nombre de rounds), la taille des groupes, la vitesse de l'animation, le titre
et la graine (même graine = mêmes rues et mêmes tirages).

**Par équipes ou individuel.** Avec `EQUIPES = True`, chaque fichier donne le nom de l'équipe dans
`NOM_EQUIPE = "..."` ; avec `EQUIPES = False`, le prénom de l'élève dans `PRENOM = "..."`.
`creer_kit_eleve.py` adapte le fichier de départ, et le tournoi accepte les deux variables.
L'énoncé PDF parle d'équipes : adaptez-le si vous jouez en individuel.

Les valeurs que connaissent les élèves doivent être les mêmes dans la config, dans l'énoncé PDF, dans le
corrigé (`corrige/strategie_corrige.py`) et dans les rues de démo (`kit_eleve/parking_challenge_eleve/parking/demo.py`).

**Le nombre de voitures par rue (niveaux 3 et 4).** Annoncez-le aux élèves avant qu'ils codent les
niveaux 3 et 4, et reportez-le dans `VOITURES` du corrigé. Les groupes sont équilibrés, d'au plus
`VOITURES_PAR_GROUPE` voitures : 20 élèves → 2 groupes de 10 ; 23 élèves → 12 et 11 (annoncez « 11 ou 12 »).
Une voiture de plus ou de moins le jour J n'est pas grave.

### 2. Distribuer le kit élève

Lancez `python3 creer_kit_eleve.py`. Les élèves reçoivent deux fichiers :

- **`enonce/enonce.pdf`**, envoyé à part : les règles et les 4 niveaux (il n'est pas dans le zip, car
  un PDF ouvert dans VS Code n'est pas lisible) ;
- **`kit_eleve/parking_challenge_eleve.zip`**, qui contient :
  - **`mon_code/ma_strategie.py`** : le fichier à compléter, avec `NOM_EQUIPE` (ou `PRENOM`, voir `EQUIPES` ci-dessus) et les 4 fonctions ;
  - **`tester.py`** : vérifie le fichier et montre la ligne fautive (syntaxe, plantage, réponse invalide,
    lenteur…), puis ouvre une démo animée pour les niveaux 1 et 2.

Chaque élève n'a qu'**un seul fichier**, qu'il complète et renvoie à chaque niveau.

![Un élève complète niveau1 dans ma_strategie.py, puis tester.py affiche « Tout est bon »](images/etape_code.png)

### 3. Ramasser les fichiers

Copiez les fichiers rendus dans `soumissions/niveauK/`. Le nom affiché vient de `NOM_EQUIPE` (ou `PRENOM`) : le nom du
fichier n'a pas d'importance, et des sous-dossiers sont acceptés (plusieurs `ma_strategie.py`, chacun dans
son dossier, ou `ma_strategie (1).py`, `ma_strategie (2).py`…).

### 4. Jouer un niveau au projecteur

Lancez `python3 tournoi.py` et tapez le numéro du niveau. Le terminal liste les fichiers exclus (⛔), les
codes qui plantent (❌) et les noms manquants (⚠️), puis la page s'ouvre. Chaque round se déroule en
trois temps : chaque groupe traverse la rue, l'écran dévoile ce que la rue contenait, puis le classement
s'anime.

![Au projecteur : quatre voitures dans une rue partagée, l'une garée, l'une accidentée](images/etape_course.png)

Chaque classement affiché est enregistré dans `resultats/niveauK.json`. Si vous arrêtez au round 3, le
niveau compte pour 3 rounds dans le classement final.

### 5. Dévoiler le podium

Lancez `python3 tournoi.py` et tapez `final`. Le podium se dévoile place par place (3e, 2e, puis 1re),
puis le classement complet, avec une colonne par niveau joué. Les ex aequo partagent la même marche
(« Alice et Bob ») et les rangs suivants restent 2e et 3e.

![Le podium final, avec des ex aequo sur la même marche](images/etape_podium.png)

## Commandes utiles

```bash
python3 creer_kit_eleve.py               # crée le zip du kit élève (et signale les oublis)
python3 tournoi.py                       # le tournoi : demande 1, 2, 3, 4 ou final
python3 tournoi.py soumissions_exemple   # essai avec 12 élèves fictifs (résultats dans resultats_essai/)
python3 tests.py                         # tests automatiques
```

Options de `tournoi.py` : `--sans-navigateur` (affiche l'adresse sans ouvrir la page), `--port 8800`,
`--config autre_config.py`.

Au projecteur : `Entrée` = bouton suivant, `Espace` = pause, `F` = plein écran.

## Le corrigé

[`corrige/strategie_corrige.py`](corrige/strategie_corrige.py) est commenté pour les élèves :

- **Niveau 1 :** se garer sur une place libre si son numéro est au moins égal aux points espérés en
  continuant. C'est la stratégie optimale (avec 20 places et p = 0.3 : à partir de la place 15).
- **Niveau 2 :** même règle, mais p est estimée par la proportion de places libres déjà vues.
- **Niveaux 3 et 4 :** se garer dès qu'il reste devant moins de places libres que la moitié des voitures
  annoncées (`SEUIL = VOITURES // 2`) : nombre exact au niveau 3 (`places_libres` moins les places libres
  déjà vues), estimé par `p × places restantes` au niveau 4. Avec 10 voitures : se garer quand il reste au
  plus 4 places libres devant ; au niveau 4 (25 places, p = 0.6), à partir de la place 17.

  C'est un pari sur les autres : les voitures se garent en chemin, et beaucoup attendent les toutes
  dernières places ; on se gare juste avant la cohue. Simulé contre de nombreux mélanges de stratégies
  (avec 8 à 12 voitures), le meilleur seuil est le plus souvent de 4 à 5 places et grandit un peu
  avec le nombre de voitures : `VOITURES // 2` en est très proche. Un seuil fixe de 3 places (attendre davantage) provoque
  beaucoup d'accidents ; un seuil plus prudent (`VOITURES // 2 + 1`, ou `VOITURES` pour être sûr de se
  garer) rapporte moins de points, y compris au niveau 4 où l'on ne fait qu'estimer.

  Mettez `VOITURES` au nombre annoncé en classe (10 par défaut dans le corrigé).

## Le code

```
CONFIG_TOURNOI.py      réglages (à modifier)
tournoi.py             le tournoi : calcul des courses, résultats, classement final
creer_kit_eleve.py     crée le zip du kit élève
tests.py               tests automatiques
web_tournoi/           pages du projecteur (rue partagée, classements, podium)
corrige/               corrigé commenté
soumissions/niveauK/   fichiers rendus par les élèves
soumissions_exemple/   élèves fictifs, dont certains avec des bugs exprès
images/                images pour un mail ou un site (PNG, et SVG modifiables)
enonce/                énoncé élève (HTML -> PDF) et ses illustrations
kit_eleve/parking_challenge_eleve/
  tester.py            vérification + démo (élève)
  mon_code/            fichier de départ ma_strategie.py
  parking/             moteur : règles, exécution isolée du code élève, vérification, serveur web
  web/                 page de démo, animations, sons et styles communs
```

Le tournoi utilise le moteur du kit élève : il n'existe qu'une seule version du code. Chaque fichier
élève tourne dans un processus séparé, ré-exécuté à chaque décision (2 s maximum) : les variables
globales ne servent donc pas de mémoire. Les fichiers, le réseau et `input()` sont bloqués. Cette
isolation suffit pour une classe, pas contre du code malveillant.

## Un tournoi de Noël

Ce défi a été préparé pour un tournoi de Noël. Avec `NEIGE = True`, la neige tombe en fond, le mur au
bout de la rue devient le Grand Bazar et les points s'affichent en cadeaux 🎁. Pour une autre occasion,
changez `TITRE` et mettez `NEIGE = False` dans `CONFIG_TOURNOI.py`.

L'énoncé élève se modifie dans `enonce/enonce.html` (illustrations : `enonce/dessiner_images.py`) ;
`python3 enonce/construire_pdf.py` fabrique `enonce/enonce.pdf` (avec Chrome), à envoyer à côté du zip.
