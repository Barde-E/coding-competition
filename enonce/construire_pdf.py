"""Fabrique enonce.pdf à partir de enonce.html, avec Google Chrome (ou Chromium / Edge).

    python3 enonce/construire_pdf.py          ->  enonce/enonce.pdf
    python3 enonce/construire_pdf.py --kit    ->  et le copie dans kit_eleve/parking_challenge_eleve/

Sans ce script : ouvrez enonce.html dans Chrome, Fichier > Imprimer > Enregistrer au format PDF
(marges : par défaut ; décochez « En-têtes et pieds de page », cochez « Graphiques d'arrière-plan »).

Les illustrations SVG sont d'abord converties en PNG (images/*.png, 3× la taille) : l'énoncé utilise
les PNG, car Aperçu (Mac) affiche mal les ombres et les fondus des SVG une fois dans le PDF.
"""
import shutil
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "kit_eleve" / "parking_challenge_eleve"
CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
]


def find_chrome():
    for candidate in CHROMES:
        found = shutil.which(candidate) or (candidate if Path(candidate).is_file() else None)
        if found:
            return found
    return None


def svg_to_png(chrome, svg, scale=3):
    """images/x.svg -> images/x.png (fond transparent, scale × la taille du SVG)."""
    head = svg.read_text(encoding="utf-8")[:300]
    w, h = (int(float(v)) for v in re.search(r'width="([\d.]+)" height="([\d.]+)"', head).groups())
    png = svg.with_suffix(".png")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "image.html"
        page.write_text(f'<html><body style="margin:0;background:transparent">'
                        f'<img src="{svg.as_uri()}" width="{w}" height="{h}" style="display:block"></body></html>',
                        encoding="utf-8")
        subprocess.run([chrome, "--headless", "--disable-gpu", "--hide-scrollbars",
                        "--default-background-color=00000000", f"--force-device-scale-factor={scale}",
                        f"--window-size={w},{h}", "--virtual-time-budget=3000",
                        f"--screenshot={png}", page.as_uri()], check=True, capture_output=True)
    print(f"✅ {png.relative_to(HERE.parent)}")


def main():
    chrome = find_chrome()
    if not chrome:
        sys.exit("❌ Chrome introuvable : ouvrez enonce.html dans Chrome et imprimez-le en PDF.")
    for svg in sorted((HERE / "images").glob("*.svg")):
        svg_to_png(chrome, svg)
    pdf = HERE / "enonce.pdf"
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    "--print-to-pdf-no-header", "--virtual-time-budget=5000",
                    f"--print-to-pdf={pdf}", (HERE / "enonce.html").as_uri()],
                   check=True, capture_output=True)
    print(f"✅ {pdf.relative_to(HERE.parent)}")
    if "--kit" in sys.argv:
        shutil.copy(pdf, KIT / "enonce.pdf")
        print(f"✅ copié dans {(KIT / 'enonce.pdf').relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
