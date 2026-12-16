"""Crée le zip à distribuer aux élèves, à partir du dossier kit_eleve/parking_challenge_eleve/.

    python creer_kit_eleve.py      ->  kit_eleve/parking_challenge_eleve.zip

Pour ajouter l'énoncé, posez enonce.pdf dans kit_eleve/parking_challenge_eleve/.
"""
import re
import sys
import zipfile

sys.dont_write_bytecode = True                         # pas de __pycache__ dans le kit
from tournoi import KIT, ConfigError, load_config      # noqa: E402  (donne aussi accès au moteur du kit)
from parking.check import PLACEHOLDERS, check, find_student_file  # noqa: E402
from parking.demo import DEMO_STREETS                  # noqa: E402

ZIP = KIT.parent / f"{KIT.name}.zip"
IGNORED = {"__pycache__", ".DS_Store"}


def set_name_variable(path, teams):
    """Première ligne du fichier de départ : NOM_EQUIPE (par équipes) ou PRENOM (individuel),
    selon EQUIPES dans CONFIG_TOURNOI.py."""
    wanted = 'NOM_EQUIPE = "Nom de ton équipe ici"' if teams else 'PRENOM = "Ton prénom ici"'
    lines = path.read_text(encoding="utf-8").split("\n")
    for i, line in enumerate(lines):
        if re.match(r"\s*(NOM_EQUIPE|PRENOM)\s*=", line):
            if line.strip() != wanted:
                lines[i] = wanted
                path.write_text("\n".join(lines), encoding="utf-8")
                print(f"✏️  mon_code/{path.name} : {wanted}")
            return
    path.write_text(wanted + "\n\n" + "\n".join(lines), encoding="utf-8")
    print(f"✏️  mon_code/{path.name} : {wanted} ajouté en haut du fichier")


def warnings():
    """Ce qu'il vaut mieux vérifier avant d'envoyer le kit."""
    try:
        config = load_config(KIT.parent.parent / "CONFIG_TOURNOI.py")
    except ConfigError as e:
        sys.exit(f"❌ {e}")
    for level, streets in DEMO_STREETS.items():
        lengths = {len(s) for s in streets}
        if lengths != {config[level]["length"]}:
            yield (f"Rues de démo du niveau {level} : longueur {sorted(lengths)} au lieu de "
                   f"{config[level]['length']} (voir parking/demo.py dans le kit).")
    path, problem = find_student_file(KIT)
    if problem:
        yield problem
        return
    set_name_variable(path, config["teams"])
    if check(path, [1], try_calls=False).name.lower() not in PLACEHOLDERS | {path.stem.lower()}:
        yield f"mon_code/{path.name} contient déjà un nom : est-ce bien le fichier de départ ?"
    if not (KIT / "enonce.pdf").exists():
        yield "Pas d'enonce.pdf dans le kit : le zip ne contient pas l'énoncé."


def main():
    for line in warnings():
        print(f"⚠️  {line}")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(KIT.rglob("*")):
            if path.is_file() and not IGNORED & set(path.relative_to(KIT).parts):
                archive.write(path, path.relative_to(KIT.parent))
    print(f"✅ Kit élève : {ZIP.relative_to(KIT.parent.parent)}")


if __name__ == "__main__":
    main()
