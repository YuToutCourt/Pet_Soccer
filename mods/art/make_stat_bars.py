# Génère la planche des barres de stats de l'écran « choix de l'équipe » (64x128 RGBA) :
# piste (fond sombre bordé), remplissage vert, rouge et orange (dans la moyenne), repère central (moyenne).
# Les rectangles (RECTS) doivent rester alignés sur MenuChooseTeam.java (_TEX_*).
# Chaque bande fait 16 px de haut ; on n'utilise que l'intérieur (marge de 2 px) pour éviter les bavures du filtrage.
# Usage : python mods/art/make_stat_bars.py  ->  mods/data/Data/Menu/stat_bars.png
import os

from PIL import Image, ImageDraw

SIZE = (64, 128)
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "Data", "Menu", "stat_bars.png")
RECTS = {                     # x1, y1, x2, y2 (repris dans MenuChooseTeam.java)
    "track": (2, 2, 62, 14),
    "green": (2, 18, 62, 30),
    "red": (2, 34, 62, 46),
    "mid": (2, 50, 62, 62),
    "orange": (2, 66, 62, 78),
}


def band(img, rect, top, bottom, border=None):
    """Dégradé vertical de top à bottom sur toute la bande (marges comprises), bordure facultative."""
    x1, y1, x2, y2 = rect
    d = ImageDraw.Draw(img)
    for y in range(y1 - 2, y2 + 2):
        t = (y - (y1 - 2)) / float(y2 - y1 + 3)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(4))
        d.line([(x1 - 2, y), (x2 + 1, y)], fill=c)
    if border:
        d.rectangle([x1, y1, x2 - 1, y2 - 1], outline=border)


def main():
    img = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    band(img, RECTS["track"], (10, 14, 24, 200), (30, 36, 52, 200), border=(200, 205, 220, 160))
    band(img, RECTS["green"], (120, 230, 110, 255), (40, 150, 45, 255))
    band(img, RECTS["red"], (250, 120, 100, 255), (175, 40, 35, 255))
    band(img, RECTS["orange"], (255, 190, 80, 255), (225, 120, 20, 255))
    band(img, RECTS["mid"], (255, 255, 255, 255), (225, 225, 225, 255))
    img.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
