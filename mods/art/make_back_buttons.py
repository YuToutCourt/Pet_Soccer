# Génère la planche des boutons « retour / annuler » (256x128 RGBA) : la pilule jaune des menus (P_Menu.png),
# normale et survolée, passée en rouge en gardant son relief (seule la teinte change, le contour blanc reste).
# Les rectangles (RECTS) sont repris par mods/ui/color_back_buttons.py.
# Usage : python mods/art/make_back_buttons.py  ->  mods/data/Data/Menu/P_MenuBack.png
import colorsys
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
SRC = os.path.join(ROOT, "game_pristine", "Data", "Menu", "P_Menu.png")
OUT = os.path.join(ROOT, "mods", "data", "Data", "Menu", "P_MenuBack.png")
SIZE = (256, 128)
HUE = 0.0 / 360        # rouge
# rectangle source dans P_Menu.png (x1, y1, x2, y2, comme dans les .scr) -> coin haut-gauche dans la planche
COPIES = {
    "idle": ((801, 1, 1000, 47), (1, 1)),
    "highlight": ((203, 946, 402, 992), (1, 65)),
}
RECTS = {name: (dx, dy, dx + r[2] - r[0], dy + r[3] - r[1]) for name, (r, (dx, dy)) in COPIES.items()}


def recolor(img):
    px = img.load()
    for y in range(img.size[1]):
        for x in range(img.size[0]):
            r, g, b, a = px[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if s < 0.15:           # contour blanc et reflets : inchangés
                continue
            r2, g2, b2 = colorsys.hsv_to_rgb(HUE, min(1.0, s * 1.05), v * 0.92)
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    return img


def main():
    src = Image.open(SRC).convert("RGBA")
    out = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    for (x1, y1, x2, y2), (dx, dy) in COPIES.values():
        out.paste(recolor(src.crop((x1, y1, x2, y2))), (dx, dy))
    out.save(OUT)
    print(OUT, RECTS)


if __name__ == "__main__":
    main()
