"""
Teste ta stratégie :   python tester.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from parking.check import check, find_student_file, render  # noqa: E402
from parking.demo import run_demo                            # noqa: E402
from parking.server import serve, wait_forever               # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


def ask_phase():
    """Demande la phase à tester (1, 2, 3 ou 4)."""
    while True:
        try:
            answer = input("\nQuelle phase veux-tu tester ? (1, 2, 3 ou 4) : ").strip()
        except (EOFError, KeyboardInterrupt):
            sys.exit()
        if answer in ("1", "2", "3", "4"):
            return int(answer)
        print("→ Tape juste un chiffre : 1, 2, 3 ou 4.")


def main():
    path, problem = find_student_file(HERE)
    if problem:
        sys.exit(problem)
    phase = ask_phase()
    print(f"\n🔎 Vérification de phase{phase} dans {path.name}…\n", flush=True)
    report = check(path, [phase])
    print(render(report) + "\n")
    if not report.ok:
        sys.exit("→ Corrige l'erreur, enregistre, puis relance tester.py.\n")
    print(f"🎉 Tout est bon{'' if report.warnings else ', ' + report.name} !")
    if phase >= 3:
        print(f"ℹ️  Pas de démo pour la phase {phase} : c'est une course à plusieurs voitures,\n"
              "   elle se jouera en classe, sur le projecteur.\n")
        return
    server = serve({"/api/demo": lambda query: run_demo(HERE, phase, query)}, "demo.html", 8765,
                   "--sans-navigateur" not in sys.argv)
    print(f"🚗 Démo de la phase {phase} : {server.url}demo.html   (Ctrl+C pour arrêter)", flush=True)
    wait_forever(server)


if __name__ == "__main__":
    main()
