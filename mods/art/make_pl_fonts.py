# Polices polonaises du mod (voir notes/i18n.md) : Data\Panel\pl\*.dat, fabriquées à partir des polices françaises
# (Data\Panel\fr, celles de l'édition française du jeu, blanches à contour sombre).
#
# Le jeu affiche les octets de texts.scr tels quels : les polices françaises ont les lettres de cp1252, il faut celles
# de cp1250 pour le polonais (ą ę ł ś ż ź ć ń, aux codes de ¹ ê ³ œ ¿ Ÿ æ ñ en cp1252). Les polices de l'édition
# polonaise n'ont pas le même style (texte rouge) et leurs grandes tailles (Romanski 36/44/56) n'ont que des chiffres.
# Chaque lettre polonaise est donc composée ici : lettre de base + accent pris sur é/É, point pris sur i, ogonek
# (cédille de ç retournée) ou barre (trait d'union incliné, pour ł/Ł). Elle prend la place d'une lettre française
# inutile en polonais (à, è, ù...), dans la même texture.
#
# Format d'un .dat (lu par le moteur dans Data/Panel/<nom><taille>.dat) : nom (64 octets), largeur et hauteur de la
# texture, hauteur de ligne ; à 0x4C, 256 entrées de 20 octets (avance en pixels, puis u0 v0 u1 v1 en flottants) ;
# la texture RGBA (largeur x hauteur x 4) finit le fichier.
#
# Usage : python mods/art/make_pl_fonts.py   (relançable ; aperçu dans mods/art/pl_fonts_preview.png)
import glob
import os
import struct

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "mods", "data", "Data", "Panel", "fr")
DST = os.path.join(ROOT, "mods", "data", "Data", "Panel", "pl")
TABLE = 0x4C
ALPHA = 60  # seuil d'encre

# lettre polonaise -> (lettre de base, signe)
LETTERS = {
    "ą": ("a", "ogonek"), "ę": ("e", "ogonek"), "ł": ("l", "stroke"), "ś": ("s", "acute"), "ż": ("z", "dot"),
    "ź": ("z", "acute"), "ć": ("c", "acute"), "ń": ("n", "acute"),
    "Ą": ("A", "ogonek"), "Ę": ("E", "ogonek"), "Ł": ("L", "stroke"), "Ś": ("S", "acute"), "Ż": ("Z", "dot"),
    "Ź": ("Z", "acute"), "Ć": ("C", "acute"), "Ń": ("N", "acute"),
}
# codes dont la lettre cp1252 n'existe pas en cp1250 (ou y est une lettre inutile au polonais) : leur place dans la
# texture peut accueillir une lettre polonaise. Les lettres communes aux deux (é, ó, ü, ö, ä...) sont gardées.
DONORS = [0xE0, 0xE3, 0xE5, 0xE8, 0xEC, 0xEF, 0xF2, 0xF5, 0xF8, 0xF9, 0xFB, 0xFF, 0xF0, 0xFE,
          0xC0, 0xC3, 0xC5, 0xC8, 0xCC, 0xCF, 0xD2, 0xD5, 0xD8, 0xD9, 0xDB, 0xD0, 0xDE]


class Font:
    def __init__(self, path):
        self.data = open(path, "rb").read()
        self.w, self.h = struct.unpack_from("<II", self.data, 0x40)
        self.tex_off = len(self.data) - self.w * self.h * 4
        self.tex = Image.frombytes("RGBA", (self.w, self.h), self.data[self.tex_off:])
        self.table = [list(struct.unpack_from("<Iffff", self.data, TABLE + c * 20)) for c in range(256)]

    def rect(self, c):
        adv, u0, v0, u1, v1 = self.table[c]
        return (round(u0 * self.w), round(v0 * self.h), round(u1 * self.w), round(v1 * self.h))

    def has(self, c):
        x0, y0, x1, y1 = self.rect(c)
        return x1 > x0 and y1 > y0

    def glyph(self, ch):
        return self.tex.crop(self.rect(ch.encode("cp1252")[0]))

    def adv(self, ch):
        return self.table[ch.encode("cp1252")[0]][0]

    def save(self, path):
        out = bytearray(self.data[:TABLE])
        for e in self.table:
            out += struct.pack("<Iffff", *e)
        out += self.data[TABLE + 256 * 20:self.tex_off]
        out += self.tex.tobytes()
        assert len(out) == len(self.data)
        open(path, "wb").write(bytes(out))


def ink(img, rows=None):
    """boîte d'encre (x0, y0, x1, y1) de l'image, ou None"""
    a = img.split()[3].point(lambda v: 255 if v >= ALPHA else 0)
    return a.getbbox()


def rows_crop(img, y0, y1):
    """lignes y0..y1 de l'image, le reste transparent"""
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img.crop((0, y0, img.width, y1)), (0, y0))
    return out


def shift(img, dx, dy, size):
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(img, (max(dx, 0), max(dy, 0)), (max(-dx, 0), max(-dy, 0)))
    return out


def marks(f):
    """signes isolés (image de la taille d'une cellule, à leur place d'origine) et leur boîte d'encre"""
    m = {}
    for low, acc, base in (("acute", "é", "e"), ("ACUTE", "É", "E")):
        g, b = f.glyph(acc), ink(f.glyph(base))
        m[low] = rows_crop(g, 0, b[1] - 1)
    i, n = f.glyph("i"), ink(f.glyph("n"))
    m["dot"] = rows_crop(i, 0, n[1] - 1)
    c, cb = f.glyph("ç"), ink(f.glyph("c"))
    m["cedilla"] = rows_crop(c, cb[3] + 1, c.height).transpose(Image.FLIP_LEFT_RIGHT)
    return m


def compose(f, m, base, mark):
    g = f.glyph(base).copy()
    gb = ink(g)
    cx = (gb[0] + gb[2]) / 2.0
    upper = base.isupper()
    w, h = g.size
    if mark in ("acute", "dot"):
        src = m["ACUTE" if upper and mark == "acute" else "acute" if mark == "acute" else "dot"]
        sb = ink(src)
        dx = round(cx - (sb[0] + sb[2]) / 2.0)
        dy = 0
        if mark == "dot" and upper:
            # point des majuscules à la hauteur de l'accent de É
            ab = ink(m["ACUTE"])
            dy = ab[3] - sb[3]
        if mark == "acute" and not upper and base in "sz":
            dx += 1
        pad = max(0, sb[2] + dx - w)
        canvas = Image.new("RGBA", (w + pad, h), (0, 0, 0, 0))
        canvas.alpha_composite(g, (0, 0))
        canvas.alpha_composite(shift(src, dx, dy, (w + pad, h)))
        return canvas
    if mark == "ogonek":
        src = m["cedilla"]
        sb = ink(src)
        # l'ogonek part du bas de la lettre, vers sa droite
        dx = round(gb[2] - sb[2] + (sb[2] - sb[0]) * 0.15)
        dy = gb[3] - sb[1] - max(1, round((sb[3] - sb[1]) * 0.15))
        pad = max(0, sb[2] + dx - w)
        canvas = Image.new("RGBA", (w + pad, h), (0, 0, 0, 0))
        canvas.alpha_composite(g, (0, 0))
        canvas.alpha_composite(shift(src, dx, dy, (w + pad, h)))
        return canvas
    # barre de ł / Ł : trait d'union incliné, posé sur la hampe
    hy = f.glyph("-")
    hb = ink(hy)
    bar = hy.crop(hb)
    stem_h = gb[3] - gb[1]
    length = max(bar.width, round(stem_h * (0.55 if upper else 0.6)))
    bar = bar.resize((length, bar.height), Image.LANCZOS).rotate(28, expand=True, resample=Image.BICUBIC)
    # hampe : premier pas d'encre de la ligne du milieu
    a = g.split()[3]
    ymid = gb[1] + round(stem_h * (0.55 if upper else 0.5))
    xs = [x for x in range(w) if a.getpixel((x, ymid)) >= ALPHA]
    run_end = xs[0]
    while run_end + 1 < w and a.getpixel((run_end + 1, ymid)) >= ALPHA:
        run_end += 1
    scx = (xs[0] + run_end) / 2.0
    x0 = round(scx - bar.width / 2.0)
    y0 = round(ymid - bar.height / 2.0)
    left = max(0, -x0)
    pad = max(0, x0 + bar.width - w)
    canvas = Image.new("RGBA", (w + left + pad, h), (0, 0, 0, 0))
    canvas.alpha_composite(g, (left, 0))
    canvas.alpha_composite(bar, (x0 + left, max(0, y0)))
    return canvas


def build(src_path, dst_path):
    f = Font(src_path)
    m = marks(f)
    donors = [c for c in DONORS if f.has(c)]
    made = []
    for ch, (base, mark) in LETTERS.items():
        code = ch.encode("cp1250")[0]
        img = compose(f, m, base, mark)
        # place : la cellule du code lui-même si elle est assez large, sinon une lettre inutile en polonais
        cands = ([code] if f.has(code) else []) + donors
        cands = [c for c in cands if f.rect(c)[2] - f.rect(c)[0] >= img.width and f.rect(c)[3] - f.rect(c)[1] == img.height]
        if not cands:
            raise SystemExit("%s : pas de place pour %s (largeur %d)" % (src_path, ch, img.width))
        cell = min(cands, key=lambda c: f.rect(c)[2] - f.rect(c)[0])
        if cell in donors:
            donors.remove(cell)
        x0, y0, x1, y1 = f.rect(cell)
        f.tex.paste(Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0)), (x0, y0))
        f.tex.paste(img, (x0, y0))
        extra = img.width - f.glyph(base).width
        f.table[code] = [f.adv(base) + max(0, extra // 2), x0 / f.w, y0 / f.h, (x0 + img.width) / f.w, y1 / f.h]
        if cell != code:
            # l'ancienne lettre de la cellule n'existe plus
            f.table[cell] = [f.table[cell][0], 0.0, 0.0, 0.0, 0.0]
        made.append(ch)
    f.save(dst_path)
    return f


def preview(paths, out):
    text = "Zażółć gęślą jaźń ŁÓDŹ ŚĆŃ ĄĘ"
    rows = []
    for p in paths:
        d = open(p, "rb").read()
        w, h = struct.unpack_from("<II", d, 0x40)
        tex = Image.frombytes("RGBA", (w, h), d[len(d) - w * h * 4:])
        x, parts = 0, []
        for b in text.encode("cp1250"):
            adv, u0, v0, u1, v1 = struct.unpack_from("<Iffff", d, TABLE + b * 20)
            r = (round(u0 * w), round(v0 * h), round(u1 * w), round(v1 * h))
            if r[2] > r[0]:
                parts.append((x, tex.crop(r)))
            x += adv
        H = max(g.height for _, g in parts)
        row = Image.new("RGBA", (x + 40, H), (40, 90, 40, 255))
        for px, g in parts:
            row.alpha_composite(g, (px, 0))
        rows.append(row)
    W, H = max(r.width for r in rows), sum(r.height + 6 for r in rows)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    y = 0
    for r in rows:
        img.paste(r, (0, y))
        y += r.height + 6
    img.convert("RGB").save(out)
    print(out)


def main():
    os.makedirs(DST, exist_ok=True)
    outs = []
    for src in sorted(glob.glob(os.path.join(SRC, "*.dat"))):
        dst = os.path.join(DST, os.path.basename(src))
        build(src, dst)
        outs.append(dst)
        print(dst)
    preview(outs, os.path.join(HERE, "pl_fonts_preview.png"))


if __name__ == "__main__":
    main()
