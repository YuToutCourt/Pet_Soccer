# Génère les logos des équipes ajoutées (128x128 RGBA, style data/menu/logos/T_Logo_*.png) :
#   T_Logo_Pandrid.png (Real Pandrid), T_Logo_Tigermund.png (Borussia Tigermund), et depuis la 3.0
#   T_Logo_PinguSG.png (Pingu Saint-Germain) et T_Logo_Juvelephantus.png (Juvelephantus).
# Réutilise l'anneau métal, le texte en arc et la couronne de make_rank_logos.py.
# Usage : python mods/art/make_team_logos.py  ->  mods/data/Data/Menu/logos/
#   (et en 512x512 dans mods/art/discord/<equipe>.png pour la Rich Presence Discord)
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from make_rank_logos import (C, DX, DY, GOLD, OUT_DIR, R, R_BAND, R_DISC, R_METAL, R_OUT, S, W, bevel_ring,
                             draw_crown, lerp, paste_array, text_on_arc)

INK = (20, 16, 12, 255)
DISCORD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "discord")


def ellipse(d, cx, cy, rx, ry, **kw):
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), **kw)


def rotated_ellipse(img, cx, cy, rx, ry, deg, fill):
    box = int(max(rx, ry) * 2 + 8)
    tile = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    ellipse(ImageDraw.Draw(tile), box / 2, box / 2, rx, ry, fill=fill)
    tile = tile.rotate(deg, resample=Image.BICUBIC)
    img.alpha_composite(tile, (int(cx - box / 2), int(cy - box / 2)))


def badge(disc, band, rim, text, size):
    """Fond commun : ombre, anneau métal, filet, disque, bande du nom."""
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sh = Image.new("L", (W, W), 0)
    o = 2.2 * S
    ImageDraw.Draw(sh).ellipse((C - R_OUT + o, C - R_OUT + o * 1.3, C + R_OUT + o, C + R_OUT + o * 1.3), fill=200)
    img.paste(Image.new("RGBA", (W, W), (0, 0, 0, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(2.2 * S)))
    paste_array(img, bevel_ring(R_METAL, R_OUT, (225, 226, 232)), R <= R_OUT)
    paste_array(img, bevel_ring(R_DISC, R_METAL, rim, 0.6), R <= R_METAL)
    paste_array(img, lerp(disc[0], disc[1], np.clip(R / R_DISC, 0, 1) ** 1.6), R <= R_DISC)
    paste_array(img, lerp(band[0], band[1], np.clip((R - R_BAND) / (R_DISC - R_BAND), 0, 1)), (R <= R_DISC) & (R >= R_BAND))
    d = ImageDraw.Draw(img)
    for rr, col, wd in [(R_OUT, (40, 40, 44, 255), 4), (R_METAL, (30, 30, 34, 255), 4), (R_DISC, INK, 4), (R_BAND, INK, 5)]:
        ellipse(d, C, C, rr, rr, outline=col, width=wd)
    text_on_arc(img, text, (R_DISC + R_BAND) / 2, size, -90)
    return img


def finish(img, name):
    gl = np.clip(1 - ((DX / (R_DISC * 0.95)) ** 2 + ((DY + R_DISC * 0.45) / (R_DISC * 0.62)) ** 2), 0, 1)
    gl = (gl ** 0.6) * 60 * (DY < R_DISC * 0.1)
    glo = Image.new("RGBA", (W, W), (255, 255, 255, 0))
    glo.putalpha(Image.fromarray(gl.astype(np.uint8), "L"))
    img.alpha_composite(glo)
    # Version 512x512 (dessin suréchantillonné, net) pour les Art Assets de Discord : clé = nom en minuscules
    os.makedirs(DISCORD_DIR, exist_ok=True)
    img.save(os.path.join(DISCORD_DIR, name.lower() + ".png"), optimize=True)
    out = img.resize((128, 128), Image.LANCZOS)
    out.save(os.path.join(OUT_DIR, "T_Logo_%s.png" % name))
    return out


def panda_face(img, cx, cy, k):
    d = ImageDraw.Draw(img)
    black, white = (24, 24, 28, 255), (250, 250, 246, 255)
    for sx in (-1, 1):                                       # oreilles
        ellipse(d, cx + sx * 66 * k, cy - 58 * k, 30 * k, 30 * k, fill=black, outline=INK, width=int(5 * k))
    ellipse(d, cx, cy, 86 * k, 76 * k, fill=white, outline=INK, width=int(6 * k))
    for sx in (-1, 1):                                       # taches des yeux, yeux
        rotated_ellipse(img, cx + sx * 34 * k, cy - 6 * k, 21 * k, 30 * k, sx * 35, black)
        d = ImageDraw.Draw(img)
        ellipse(d, cx + sx * 32 * k, cy - 10 * k, 9 * k, 9 * k, fill=white)
        ellipse(d, cx + sx * 30 * k, cy - 9 * k, 5 * k, 5 * k, fill=black)
    d.polygon([(cx - 15 * k, cy + 20 * k), (cx + 15 * k, cy + 20 * k), (cx, cy + 34 * k)], fill=black)
    d.line([(cx, cy + 34 * k), (cx, cy + 44 * k)], fill=black, width=int(4 * k))
    d.arc((cx - 22 * k, cy + 28 * k, cx, cy + 52 * k), 20, 160, fill=black, width=int(4 * k))
    d.arc((cx, cy + 28 * k, cx + 22 * k, cy + 52 * k), 20, 160, fill=black, width=int(4 * k))


def tiger_face(img, cx, cy, k):
    d = ImageDraw.Draw(img)
    orange, white, black = (246, 128, 20, 255), (252, 248, 236, 255), (22, 14, 8, 255)
    for sx in (-1, 1):                                       # oreilles
        ellipse(d, cx + sx * 64 * k, cy - 60 * k, 26 * k, 26 * k, fill=orange, outline=INK, width=int(5 * k))
        ellipse(d, cx + sx * 64 * k, cy - 58 * k, 13 * k, 13 * k, fill=white)
    ellipse(d, cx, cy, 86 * k, 78 * k, fill=orange, outline=INK, width=int(6 * k))
    for sx in (-1, 1):                                       # joues
        ellipse(d, cx + sx * 32 * k, cy + 34 * k, 38 * k, 28 * k, fill=white)
    # rayures du front et des joues
    for sx in (-1, 0, 1):
        x0 = cx + sx * 22 * k
        d.polygon([(x0 - 8 * k, cy - 74 * k), (x0 + 8 * k, cy - 74 * k), (x0, cy - (40 if sx == 0 else 48) * k)], fill=black)
    for sx in (-1, 1):
        for i, yy in enumerate((-10, 8)):
            xe = cx + sx * 86 * k
            d.polygon([(xe, cy + (yy - 8) * k), (xe, cy + (yy + 8) * k), (xe - sx * (34 - i * 6) * k, cy + yy * k)], fill=black)
    for sx in (-1, 1):                                       # yeux
        ellipse(d, cx + sx * 30 * k, cy - 12 * k, 14 * k, 11 * k, fill=(196, 230, 60, 255), outline=black, width=int(3 * k))
        ellipse(d, cx + sx * 30 * k, cy - 12 * k, 3 * k, 9 * k, fill=black)
    d.polygon([(cx - 14 * k, cy + 14 * k), (cx + 14 * k, cy + 14 * k), (cx, cy + 28 * k)], fill=(232, 110, 120, 255), outline=black)
    d.line([(cx, cy + 28 * k), (cx, cy + 40 * k)], fill=black, width=int(4 * k))
    d.arc((cx - 24 * k, cy + 22 * k, cx, cy + 50 * k), 20, 160, fill=black, width=int(4 * k))
    d.arc((cx, cy + 22 * k, cx + 24 * k, cy + 50 * k), 20, 160, fill=black, width=int(4 * k))


def pandrid():
    # blanc et or, bande violette (clin d'œil au club madrilène), couronne sur la tête
    img = badge(((255, 255, 255), (214, 214, 226)), ((92, 52, 160), (48, 22, 96)), GOLD[1], "REAL PANDRID", int(10 * S))
    # écharpe diagonale derrière la tête
    band = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(band).polygon([(C - 150, C + 60), (C + 120, C - 150), (C + 150, C - 110), (C - 120, C + 100)], fill=(92, 52, 160, 255))
    clip = Image.new("L", (W, W), 0)
    ImageDraw.Draw(clip).ellipse((C - R_BAND + 3, C - R_BAND + 3, C + R_BAND - 3, C + R_BAND - 3), fill=255)
    img.paste(band, (0, 0), Image.fromarray(np.minimum(np.asarray(clip), np.asarray(band)[..., 3]), "L"))
    panda_face(img, C, C + 18, 1.05)
    draw_crown(img, C, C - 52, 64)
    return finish(img, "Pandrid")


def tigermund():
    # jaune et noir, à la façon du club de la Ruhr
    img = badge(((255, 232, 40), (236, 186, 0)), ((34, 30, 26), (8, 6, 4)), (236, 196, 0), "TIGERMUND", int(11 * S))
    d = ImageDraw.Draw(img)
    ellipse(d, C, C, R_BAND - 12, R_BAND - 12, outline=INK, width=6)
    tiger_face(img, C, C + 14, 1.05)
    return finish(img, "Tigermund")


def penguin_face(img, cx, cy, k):
    d = ImageDraw.Draw(img)
    black, white, orange, yellow = (22, 24, 34, 255), (250, 250, 246, 255), (250, 132, 30, 255), (255, 190, 40, 255)
    ellipse(d, cx, cy, 80 * k, 84 * k, fill=black, outline=INK, width=int(6 * k))
    # visage blanc en cœur
    for sx in (-1, 1):
        ellipse(d, cx + sx * 26 * k, cy + 4 * k, 36 * k, 44 * k, fill=white)
    ellipse(d, cx, cy + 34 * k, 44 * k, 34 * k, fill=white)
    for sx in (-1, 1):                                       # taches jaunes des joues
        rotated_ellipse(img, cx + sx * 72 * k, cy + 28 * k, 12 * k, 22 * k, -sx * 20, yellow)
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):                                       # yeux
        ellipse(d, cx + sx * 26 * k, cy - 6 * k, 14 * k, 16 * k, fill=white, outline=black, width=int(3 * k))
        ellipse(d, cx + sx * 23 * k, cy - 4 * k, 7 * k, 9 * k, fill=black)
        ellipse(d, cx + sx * 21 * k, cy - 8 * k, 2.5 * k, 2.5 * k, fill=white)
    d.polygon([(cx - 18 * k, cy + 16 * k), (cx + 18 * k, cy + 16 * k), (cx, cy + 40 * k)], fill=orange, outline=INK)
    d.line([(cx - 14 * k, cy + 22 * k), (cx + 14 * k, cy + 22 * k)], fill=(150, 70, 20, 255), width=int(3 * k))


def elephant_face(img, cx, cy, k):
    d = ImageDraw.Draw(img)
    grey, pink, ivory, black = (150, 156, 170, 255), (226, 160, 165, 255), (252, 244, 220, 255), (22, 22, 26, 255)
    for sx in (-1, 1):                                       # oreilles
        ellipse(d, cx + sx * 70 * k, cy - 8 * k, 46 * k, 54 * k, fill=grey, outline=INK, width=int(5 * k))
        ellipse(d, cx + sx * 72 * k, cy - 6 * k, 30 * k, 38 * k, fill=pink)
    ellipse(d, cx, cy - 10 * k, 60 * k, 58 * k, fill=grey, outline=INK, width=int(6 * k))
    for sx in (-1, 1):                                       # défenses
        d.polygon([(cx + sx * 20 * k, cy + 28 * k), (cx + sx * 32 * k, cy + 30 * k), (cx + sx * 44 * k, cy + 62 * k)],
                  fill=ivory, outline=INK)
    # trompe
    d.polygon([(cx - 17 * k, cy + 10 * k), (cx + 17 * k, cy + 10 * k), (cx + 12 * k, cy + 70 * k), (cx + 26 * k, cy + 80 * k),
               (cx + 20 * k, cy + 92 * k), (cx - 4 * k, cy + 80 * k), (cx - 12 * k, cy + 40 * k)], fill=grey, outline=INK)
    for i in range(4):
        yy = cy + (22 + i * 13) * k
        d.line([(cx - 12 * k, yy), (cx + 10 * k, yy)], fill=(110, 114, 126, 255), width=int(3 * k))
    for sx in (-1, 1):                                       # yeux
        ellipse(d, cx + sx * 26 * k, cy - 14 * k, 9 * k, 10 * k, fill=(250, 250, 246, 255), outline=black, width=int(3 * k))
        ellipse(d, cx + sx * 24 * k, cy - 13 * k, 4.5 * k, 6 * k, fill=black)


def pingusg():
    # bleu marine, bande rouge au centre (à la façon du club parisien)
    img = badge(((40, 52, 110), (14, 22, 60)), ((218, 32, 44), (140, 12, 22)), (230, 230, 236), "PINGU SAINT-GERMAIN",
                int(8 * S))
    band = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle((C - 46, 0, C + 46, W), fill=(218, 32, 44, 255))
    ImageDraw.Draw(band).rectangle((C - 54, 0, C - 46, W), fill=(250, 250, 250, 255))
    ImageDraw.Draw(band).rectangle((C + 46, 0, C + 54, W), fill=(250, 250, 250, 255))
    clip = Image.new("L", (W, W), 0)
    ImageDraw.Draw(clip).ellipse((C - R_BAND + 3, C - R_BAND + 3, C + R_BAND - 3, C + R_BAND - 3), fill=255)
    img.paste(band, (0, 0), Image.fromarray(np.minimum(np.asarray(clip), np.asarray(band)[..., 3]), "L"))
    penguin_face(img, C, C + 8, 1.0)
    return finish(img, "PinguSG")


def juvelephantus():
    # rayures noires et blanches (à la façon du club turinois)
    img = badge(((250, 250, 250), (220, 220, 220)), ((30, 30, 30), (6, 6, 6)), (200, 170, 60), "JUVELEPHANTUS", int(10 * S))
    band = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for i in range(-6, 7, 2):
        bd.rectangle((C + i * 26 - 13, 0, C + i * 26 + 13, W), fill=(20, 20, 20, 255))
    clip = Image.new("L", (W, W), 0)
    ImageDraw.Draw(clip).ellipse((C - R_BAND + 3, C - R_BAND + 3, C + R_BAND - 3, C + R_BAND - 3), fill=255)
    img.paste(band, (0, 0), Image.fromarray(np.minimum(np.asarray(clip), np.asarray(band)[..., 3]), "L"))
    elephant_face(img, C, C - 6, 0.95)
    return finish(img, "Juvelephantus")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    tiles = [pandrid(), tigermund(), pingusg(), juvelephantus()]
    sheet = Image.new("RGBA", (128 * len(tiles) + 8 * (len(tiles) + 1), 144), (70, 90, 60, 255))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, (8 + i * 136, 8))
    sheet.save(os.path.join(os.path.dirname(__file__), "team_logos_preview.png"))


if __name__ == "__main__":
    main()
