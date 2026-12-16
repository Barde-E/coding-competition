"""Dessine les illustrations de l'énoncé (fichiers SVG dans enonce/images/).

    python3 enonce/dessiner_images.py

Même style que les images du README (voitures vues de dessus, places vertes « P »,
places inconnues « ? »), en version Noël : neige, guirlandes, et au bout de la rue
le Grand Bazar (le mur de briques du projecteur).
Trois images : la couverture, ce que voit le programme, la rue partagée (niveaux 3 et 4).
Pour changer un dessin (numéros, places libres, prénoms…), modifiez la fonction
correspondante plus bas, puis relancez le script.
"""
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent / "images"
FONT = "'Avenir Next', 'Nunito', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "Menlo, Consolas, 'DejaVu Sans Mono', monospace"

WHITE, MUTED, GOLD = "#eef3fb", "#98a9c7", "#ffcc4d"
GREEN, BLUE, RED = "#2fd27a", "#4da3ff", "#ff4d5e"
YELLOW, PURPLE = "#ffc53d", "#b26bff"
ROAD = "#2a2f3a"

DEFS = f"""<defs>
  <radialGradient id="bg" cx="20%" cy="-10%" r="90%"><stop offset="0" stop-color="#1b2a4d"/><stop offset=".6" stop-color="#0d1424"/></radialGradient>
  <filter id="shadow" x="-30%" y="-40%" width="160%" height="190%"><feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".45"/></filter>
  <filter id="gold-glow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="0" stdDeviation="6" flood-color="{GOLD}" flood-opacity=".6"/></filter>
  <filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="led" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="0" stdDeviation="7" flood-color="#ffb020" flood-opacity=".9"/></filter>
  <pattern id="bricks" width="22" height="28" patternUnits="userSpaceOnUse">
    <rect width="22" height="28" fill="#b6513c"/><path d="M0 0H22M0 14H22M0 0V14M11 14V28" stroke="#5b2a20" stroke-width="2"/></pattern>
  <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse">
    <path d="M0 0 L10 5 L0 10 Z" fill="{GOLD}"/></marker>
  <marker id="arrow-white" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse">
    <path d="M0 0 L10 5 L0 10 Z" fill="rgba(255,255,255,.45)"/></marker>
  <linearGradient id="fade-left" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".12" stop-color="#fff"/></linearGradient>
  <mask id="fade-mask"><rect width="1200" height="2000" fill="url(#fade-left)"/></mask>
</defs>"""


# ----------------------------------------------------------------------------
# Petits morceaux réutilisables
# ----------------------------------------------------------------------------

def text(x, y, s, size=24, weight=800, fill=WHITE, anchor="middle", family=FONT, extra=""):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{family}" '
            f'font-weight="{weight}" font-size="{size}" fill="{fill}" {extra}>{s}</text>')


def card(w, h, body, rx=28):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'{DEFS}<clipPath id="card"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>'
            f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#bg)"/>'
            f'<g clip-path="url(#card)">{body}</g>'
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="none" '
            f'stroke="rgba(255,255,255,.09)" stroke-width="2"/></svg>')


def parked_car(cx, cy, s):
    """Voiture grise déjà garée (vue de dessus), centrée en (cx, cy)."""
    return f"""<g transform="translate({cx} {cy}) scale({s}) translate(-60 -30)">
  <rect x="5" y="6" width="110" height="48" rx="9" fill="#7d8698" stroke="rgba(0,0,0,.45)" stroke-width="2.5"/>
  <rect x="12" y="12" width="62" height="36" rx="5" fill="#9aa3b5"/>
  <path d="M84 11 Q92 30 84 49 L76 47 Q80 30 76 13 Z" fill="#2b3242" opacity=".9"/>
  <rect x="108" y="10" width="7" height="10" rx="2" fill="#d9dde6"/>
  <rect x="108" y="40" width="7" height="10" rx="2" fill="#d9dde6"/>
</g>"""


def car(cx, cy, s, color, rot=0, letter="", light=True):
    """Voiture d'un·e élève (vue de dessus), qui regarde vers la droite."""
    beam = '<path d="M114 12 L170 0 L170 60 L114 48 Z" fill="rgba(255,248,196,.16)"/>' if light else ""
    roof = (f'<text x="45" y="37.5" text-anchor="middle" font-size="21" font-weight="900" '
            f'font-family="{FONT}" fill="#fff" opacity=".9">{letter}</text>')
    return f"""<g transform="translate({cx} {cy}) rotate({rot}) scale({s}) translate(-60 -30)" filter="url(#shadow)">
  {beam}
  <rect x="62" y="0" width="8" height="7" rx="2" fill="{color}" stroke="rgba(0,0,0,.45)" stroke-width="1.5"/>
  <rect x="62" y="53" width="8" height="7" rx="2" fill="{color}" stroke="rgba(0,0,0,.45)" stroke-width="1.5"/>
  <rect x="4" y="5" width="111" height="50" rx="17" fill="{color}" stroke="rgba(0,0,0,.5)" stroke-width="2.5"/>
  <rect x="80" y="12" width="28" height="36" rx="10" fill="rgba(255,255,255,.14)"/>
  <path d="M71 11 Q81 30 71 49 L61 46 Q65 30 61 14 Z" fill="#14213d" opacity=".92"/>
  <rect x="28" y="12" width="34" height="36" rx="8" fill="rgba(0,0,0,.16)"/>
  <path d="M21 14 Q15 30 21 46 L28 44 Q25 30 28 16 Z" fill="#14213d" opacity=".85"/>
  {roof}
  <rect x="107" y="9" width="8" height="11" rx="3" fill="#fff8c4"/>
  <rect x="107" y="40" width="8" height="11" rx="3" fill="#fff8c4"/>
  <rect x="3" y="10" width="5" height="10" rx="2" fill="#ff3348"/>
  <rect x="3" y="40" width="5" height="10" rx="2" fill="#ff3348"/>
</g>"""


def cell(x, y, w, h, state, current=False, frame=GOLD):
    """Une place de parking : "occ" (occupée), "free" (libre, P), "unk" (pas encore vue, ?).
    current=True l'entoure d'un cadre lumineux de couleur frame."""
    out = ""
    if current:
        out += (f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="11" fill="none" '
                f'stroke="{frame}" stroke-opacity=".35" stroke-width="11"/>'
                f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="11" fill="none" '
                f'stroke="{frame}" stroke-width="5"/>')
    big = h * 0.62
    if state == "occ":
        out += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="rgba(0,0,0,.18)" '
                f'stroke="rgba(255,255,255,.12)" stroke-width="3"/>')
        out += parked_car(x + w / 2, y + h / 2, min(w * 0.82 / 120, h * 0.8 / 60))
    elif state == "free":
        out += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="rgba(47,210,122,.12)" '
                f'stroke="rgba(47,210,122,.75)" stroke-width="3"/>')
        out += text(x + w / 2, y + h / 2 + big * 0.36, "P", big, 900, "rgba(47,210,122,.85)")
    elif state == "unk":
        out += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{BLUE}" fill-opacity=".16" '
                f'stroke="{BLUE}" stroke-width="3" stroke-dasharray="9 7"/>')
        out += text(x + w / 2, y + h / 2 + big * 0.36, "?", big, 900, BLUE)
    return out


def badge(cx, cy, label, fill=GREEN, color="#0d1424", size=20, w=None):
    w = w or (len(label) * size * 0.62 + 26)
    return (f'<rect x="{cx - w / 2}" y="{cy - size * 0.8}" width="{w}" height="{size * 1.6}" rx="{size * 0.8}" '
            f'fill="{fill}"/>' + text(cx, cy + size * 0.36, label, size, 900, color))


def snow(w, h, n, seed=1, top=0):
    rng = random.Random(seed)
    flakes = []
    for _ in range(n):
        x, y, r = rng.uniform(0, w), rng.uniform(top, h), rng.uniform(1.3, 3.8)
        flakes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#fff" opacity="{rng.uniform(.3, .85):.2f}"/>')
    return "".join(flakes)


def garland(x0, x1, y, sag=34, spans=4, bulb=7, seed=3, dark=()):
    """Guirlande lumineuse qui pend entre des crochets."""
    colors = [RED, GOLD, GREEN, BLUE]
    step = (x1 - x0) / spans
    path, bulbs, k = f"M{x0} {y}", "", 0
    for i in range(spans):
        a = x0 + i * step
        path += f" Q{a + step / 2} {y + 2 * sag} {a + step} {y}"
        for j in range(1, 6):
            t = j / 6
            bx = a + t * step
            by = y + 4 * sag * t * (1 - t)          # sur la courbe : creux de « sag » au milieu
            on = k not in dark
            c = colors[k % 4] if on else "#3a4150"
            glow = ' filter="url(#glow)"' if on else ""
            bulbs += (f'<ellipse cx="{bx:.1f}" cy="{by + bulb:.1f}" rx="{bulb * .7:.1f}" ry="{bulb:.1f}" '
                      f'fill="{c}"{glow}/>')
            k += 1
    return f'<path d="{path}" fill="none" stroke="#1d2433" stroke-width="3"/>{bulbs}'


def bazar(x, y, w, h, sign=True, sign_size=18, top_window=True):
    """Le Grand Bazar au bout de la rue : façade en briques, fenêtres allumées, couronne."""
    out = f'<rect x="{x - 5}" y="{y}" width="5" height="{h}" fill="{GOLD}"/>'
    out += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#bricks)"/>'
    cx = x + w / 2
    win_w, win_h = w * 0.5, min(46, h * 0.16)
    for wy in ((y + h * 0.16,) if top_window else ()) + (y + h * 0.84 - win_h,):
        out += (f'<rect x="{cx - win_w / 2}" y="{wy}" width="{win_w}" height="{win_h}" rx="5" fill="#ffd98a" '
                f'stroke="#5b2a20" stroke-width="4" filter="url(#glow)"/>')
    r = min(w * 0.22, 26)
    out += (f'<circle cx="{cx}" cy="{y + h / 2}" r="{r}" fill="none" stroke="#1f9d55" stroke-width="{r * 0.45}"/>'
            f'<circle cx="{cx - r * .5}" cy="{y + h / 2 - r * .6}" r="{r * .12}" fill="{RED}"/>'
            f'<circle cx="{cx + r * .6}" cy="{y + h / 2 + r * .3}" r="{r * .12}" fill="{RED}"/>'
            f'<path d="M{cx} {y + h / 2 + r} l-{r * .45} {r * .35} l0 -{r * .7} Z M{cx} {y + h / 2 + r} '
            f'l{r * .45} {r * .35} l0 -{r * .7} Z" fill="{RED}"/>')
    if sign:
        sw = sign_size * 8.4
        out += (f'<rect x="{cx - sw / 2}" y="{y - sign_size * 2.3}" width="{sw}" height="{sign_size * 1.8}" rx="8" '
                f'fill="{GOLD}" filter="url(#gold-glow)"/>')
        out += text(cx, y - sign_size * 0.95, "GRAND BAZAR", sign_size, 900, "#3a2208")
    return out


def street_cells(x0, y, n, w, h, gap, states, current=None, numbers_y=None, number_size=22, frames=None):
    """frames = {n° de place: couleur du cadre} ; par défaut, la place current en doré."""
    frames = frames if frames is not None else ({current: GOLD} if current else {})
    out = ""
    for i in range(n):
        x = x0 + i * (w + gap)
        if numbers_y is not None:
            color = frames.get(i + 1, "#c7d2e6")
            out += text(x + w / 2, numbers_y, str(i + 1), number_size, 900, color)
        out += cell(x, y, w, h, states[i], i + 1 in frames, frames.get(i + 1, GOLD))
    return out


def cx_of(x0, i, w, gap):
    """Centre horizontal de la place n° i (numérotées à partir de 1)."""
    return x0 + (i - 1) * (w + gap) + w / 2


# ----------------------------------------------------------------------------
# Les illustrations
# ----------------------------------------------------------------------------

def couverture():
    """Comme images/affiche.svg, en version Noël : la voiture fonce vers la place libre devant elle."""
    W, H = 1200, 640
    b = garland(-20, 1220, 6, sag=30, spans=5, bulb=8)
    b += text(600, 120, "SPÉCIAL NOËL", 24, 800, GOLD, extra='letter-spacing="6"')
    b += text(600, 205, "Ça passe ou ça gare", 88, 900)
    b += text(600, 258, "Gare-toi au plus près du Grand Bazar… sans jamais reculer.", 28, 700, MUTED)
    road = f'<rect x="0" y="290" width="965" height="360" fill="{ROAD}"/>'
    road += '<rect x="0" y="446" width="965" height="3" fill="rgba(255,255,255,.28)"/>'
    road += ('<line x1="0" x2="965" y1="566" y2="566" stroke="rgba(255,255,255,.35)" '
             'stroke-width="4" stroke-dasharray="34 34"/>')
    for x, st in zip((-120, 150, 420, 690), ("occ", "occ", "free", "unk")):
        road += cell(x, 305, 255, 132, st, current=(x == 420))
    for y, x1 in ((544, 60), (574, 10), (604, 60)):
        road += (f'<line x1="{x1}" x2="180" y1="{y}" y2="{y}" stroke="rgba(255,255,255,.4)" '
                 f'stroke-width="7" stroke-linecap="round"/>')
    road += (f'<path d="M426 499 Q 580 503 560 408" fill="none" stroke="{GOLD}" stroke-width="9" '
             f'stroke-linecap="round" stroke-dasharray="2 20" marker-end="url(#arrow)"/>')
    road += car(290, 536, 1.9, RED, rot=-24)
    b += f'<g mask="url(#fade-mask)">{road}</g>'
    b += bazar(970, 290, 230, 360, sign=False, top_window=False)
    b += (f'<rect x="985" y="310" width="200" height="56" rx="12" fill="{GOLD}" filter="url(#gold-glow)"/>'
          + text(1085, 347, "GRAND BAZAR", 25, 900, "#3a2208"))
    b += snow(W, H, 100, seed=7)
    return card(W, H, b)


def places_visibles():
    W, H = 1200, 390
    x0, y, w, h, gap = 70, 78, 84, 84, 10
    states = ["occ", "free", "occ", "occ", "free"] + ["unk"] * 5
    b = f'<rect x="40" y="50" width="1000" height="214" rx="14" fill="{ROAD}"/>'
    # place actuelle (5) en rouge comme la voiture ; dernière place (10) en doré : longueur_rue
    b += street_cells(x0, y, 10, w, h, gap, states, numbers_y=40, frames={5: RED, 10: GOLD})
    last = cx_of(x0, 10, w, gap)
    b += (f'<path d="M{last + 72} 33 H{last + 28}" fill="none" stroke="{GOLD}" stroke-width="3.5" '
          f'stroke-linecap="round" marker-end="url(#arrow)"/>'
          + text(last + 80, 40, "longueur_rue", 20, 800, GOLD, anchor="start", family=MONO))
    b += '<rect x="40" y="182" width="1000" height="3" fill="rgba(255,255,255,.28)"/>'
    b += car(cx_of(x0, 5, w, gap) - 10, 224, 0.7, RED)
    b += bazar(1050, 50, 110, 214, sign=False)
    for i, st in enumerate(states[:5], start=1):
        word, col = ("True", GREEN) if st == "free" else ("False", MUTED)
        b += text(cx_of(x0, i, w, gap), 300, word, 21, 700, col, family=MONO)
    left, mid, right = x0, x0 + 5 * (w + gap) - gap, x0 + 10 * (w + gap) - gap
    b += (f'<path d="M{left} 316 v10 H{mid} v-10" fill="none" stroke="{GOLD}" stroke-width="3"/>'
          + text((left + mid) / 2, 358, "places_visibles", 22, 800, GOLD, family=MONO))
    b += (f'<path d="M{mid + gap} 316 v10 H{right} v-10" fill="none" stroke="{BLUE}" stroke-width="3" '
          f'stroke-dasharray="7 6"/>' + text((mid + gap + right) / 2, 358, "pas encore vues", 21, 800, BLUE))
    return card(W, H, snow(W, H, 30, seed=5) + b)


def rue_partagee():
    W, H = 1200, 470
    x0, y, w, h, gap = 170, 70, 78, 78, 8
    states = ["occ", "free", "occ", "free", "occ", "free", "unk", "unk", "unk", "unk"]
    b = f'<rect x="150" y="54" width="890" height="396" rx="14" fill="{ROAD}"/>'
    b += street_cells(x0, y, 10, w, h, gap, states, current=6, numbers_y=44)
    b += '<rect x="150" y="162" width="890" height="3" fill="rgba(255,255,255,.28)"/>'
    lanes = [212, 282, 352, 422]
    for ly in (247, 317, 387):
        b += (f'<line x1="170" x2="1030" y1="{ly}" y2="{ly}" stroke="rgba(255,255,255,.3)" '
              f'stroke-width="3" stroke-dasharray="18 16"/>')
    people = [("Toi", RED), ("Inès", BLUE), ("Jules", YELLOW), ("Léa", PURPLE)]
    for (name, col), ly in zip(people, lanes):
        b += f'<rect x="40" y="{ly - 16}" width="8" height="32" rx="4" fill="{col}"/>'
        b += text(60, ly + 9, name, 25, 900, anchor="start")
    c2, c6 = cx_of(x0, 2, w, gap), cx_of(x0, 6, w, gap)
    b += car(c2, y + h / 2, 0.55, PURPLE, light=False, letter="L")        # Léa est garée place 2
    b += (f'<path d="M{c6 - 6} {lanes[0] - 22} Q {c6 - 4} 190 {c6 - 8} 160" fill="none" stroke="{GOLD}" '
          f'stroke-width="6" stroke-linecap="round" stroke-dasharray="2 13" marker-end="url(#arrow)"/>')
    b += (f'<path d="M{c6 + 22} {lanes[1] - 24} Q {c6 + 30} 200 {c6 + 14} 160" fill="none" stroke="{GOLD}" '
          f'stroke-width="6" stroke-linecap="round" stroke-dasharray="2 13" marker-end="url(#arrow)"/>')
    b += car(c6 - 30, lanes[0] + 4, 0.6, RED, rot=-22, letter="T", light=False)
    b += car(c6 - 20, lanes[1] + 4, 0.6, BLUE, rot=-30, letter="I", light=False)
    b += car(c6 - 10, lanes[2], 0.6, YELLOW, letter="J")
    b += badge(c6 + 170, 212, "🎲 tirage au sort", GOLD, "#3a2208", 19, 210)
    b += bazar(1046, 54, 114, 396, sign=False)
    return card(W, H, snow(W, H, 40, seed=21) + b)


def main():
    OUT.mkdir(exist_ok=True)
    images = {
        "couverture.svg": couverture(),
        "places_visibles.svg": places_visibles(),
        "rue_partagee.svg": rue_partagee(),
    }
    for name, svg in images.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"✅ images/{name}")


if __name__ == "__main__":
    main()
