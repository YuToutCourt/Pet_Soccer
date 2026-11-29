"""Icônes « site web » et « Discord » du menu principal (mods/data/Data/Menu/P_Liens.png).

    python mods\\art\\make_link_icons.py

Même pastille jaune que les icônes options / quitter de P_Menu.png (le dessin rouge en est effacé puis la pastille
est rebouchée par diffusion), avec un dessin rouge par-dessus : un globe pour le site, le logo Discord pour Discord.
Texture 256x256 : colonne 0 = site, colonne 1 = Discord ; ligne 0 = normal, 1 = survolé, 2 = enfoncé (64x64 chacune).
Un aperçu agrandi est écrit dans mods/art/link_icons_preview.png.
"""
import math
import os
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "game_pristine", "Data", "Menu", "P_Menu.png")
DST = os.path.join(ROOT, "mods", "data", "Data", "Menu", "P_Liens.png")
PREVIEW = os.path.join(ROOT, "mods", "art", "link_icons_preview.png")

CELL = 64
SS = 4  # suréchantillonnage du dessin
STATES_Y = (472, 513, 554)  # normal, survolé, enfoncé (icône options, x 886..925)

# Logo Discord officiel (viewBox 0 0 127.14 96.36)
DISCORD = ("M107.7,8.07A105.15,105.15,0,0,0,81.47,0a72.06,72.06,0,0,0-3.36,6.83A97.68,97.68,0,0,0,49,6.83,"
           "72.37,72.37,0,0,0,45.64,0,105.89,105.89,0,0,0,19.39,8.09C2.79,32.65-1.71,56.6.54,80.21h0A105.73,"
           "105.73,0,0,0,32.71,96.36,77.7,77.7,0,0,0,39.6,85.25a68.42,68.42,0,0,1-10.85-5.18c.91-.66,1.8-1.34,"
           "2.66-2a75.57,75.57,0,0,0,64.32,0c.87.71,1.76,1.39,2.66,2a68.68,68.68,0,0,1-10.87,5.19,77,77,0,0,0,"
           "6.89,11.1A105.25,105.25,0,0,0,126.6,80.22h0C129.24,52.84,122.09,29.11,107.7,8.07Z")
EYES = ((42.45, 53.0, 11.45, 12.74), (84.69, 53.0, 11.44, 12.74))


def blank_button(y):
    """Pastille de l'icône options sans son dessin rouge."""
    im = Image.open(SRC).convert("RGBA").crop((886, y, 925, y + 39))
    px = im.load()
    w, h = im.size
    mask = [[False] * w for _ in range(h)]
    for j in range(h):
        for i in range(w):
            r, g, b, a = px[i, j]
            if a > 0 and r > g + 50:
                mask[j][i] = True
    # élargit le masque d'un pixel (bords antialiasés du dessin)
    grown = [row[:] for row in mask]
    for j in range(h):
        for i in range(w):
            if mask[j][i]:
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        if 0 <= j + dj < h and 0 <= i + di < w and px[i + di, j + dj][3] > 0:
                            grown[j + dj][i + di] = True
    # rebouchage : chaque pixel effacé prend la moyenne de ses voisins connus, de proche en proche,
    # puis quelques passes de lissage sur la zone rebouchée
    cols = [[px[i, j] for i in range(w)] for j in range(h)]
    known = [[not grown[j][i] for i in range(w)] for j in range(h)]
    near = ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1))
    todo = True
    while todo:
        todo = False
        add = []
        for j in range(h):
            for i in range(w):
                if known[j][i]:
                    continue
                vals = [cols[j + dj][i + di] for dj, di in near
                        if 0 <= j + dj < h and 0 <= i + di < w and known[j + dj][i + di] and px[i + di, j + dj][3] == 255]
                if vals:
                    add.append((i, j, tuple(sum(v[k] for v in vals) // len(vals) for k in range(3)) + (255,)))
                else:
                    todo = True
        if not add:
            break
        for i, j, c in add:
            cols[j][i] = c
            known[j][i] = True
    for _ in range(6):
        nxt = [row[:] for row in cols]
        for j in range(1, h - 1):
            for i in range(1, w - 1):
                if grown[j][i]:
                    vals = [cols[j + dj][i + di] for dj, di in near + ((0, 0),)]
                    nxt[j][i] = tuple(sum(v[k] for v in vals) // len(vals) for k in range(3)) + (255,)
        cols = nxt
    out = Image.new("RGBA", (w, h))
    for j in range(h):
        for i in range(w):
            out.putpixel((i, j), cols[j][i] if px[i, j][3] > 0 else px[i, j])
    return out.resize((CELL, CELL), Image.LANCZOS)


# --- rendu du chemin SVG (M, A/a, C/c, h, Z suffisent pour le logo) ---
def arc_points(x1, y1, rx, ry, phi, fa, fs, x2, y2, n=24):
    phi = math.radians(phi)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    pts = []
    for k in range(1, n + 1):
        t = t1 + dt * k / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cp * x - sp * y + cx, sp * x + cp * y + cy))
    return pts


def path_points(d):
    toks = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", d)
    pts, i, cmd = [], 0, None
    x = y = 0.0

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            x, y = (x + num(), y + num()) if rel else (num(), num())
            pts.append((x, y))
            cmd = "l" if rel else "L"
        elif c == "L":
            x, y = (x + num(), y + num()) if rel else (num(), num())
            pts.append((x, y))
        elif c == "H":
            x = x + num() if rel else num()
            pts.append((x, y))
        elif c == "A":
            rx, ry, phi, fa, fs = num(), num(), num(), int(num()), int(num())
            nx, ny = (x + num(), y + num()) if rel else (num(), num())
            pts += arc_points(x, y, rx, ry, phi, fa, fs, nx, ny)
            x, y = nx, ny
        elif c == "C":
            vals = [num() for _ in range(6)]
            if rel:
                vals = [vals[k] + (x if k % 2 == 0 else y) for k in range(6)]
            x1, y1, x2, y2, nx, ny = vals
            for k in range(1, 17):
                t = k / 16
                u = 1 - t
                pts.append((u ** 3 * x + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * nx,
                            u ** 3 * y + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * ny))
            x, y = nx, ny
        else:
            raise ValueError(cmd)
    return pts


def glyph_mask_discord(size):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    w = size * 0.62
    s = w / 127.14
    ox, oy = (size - w) / 2, (size - 96.36 * s) / 2 + size * 0.01
    d.polygon([(ox + px * s, oy + py * s) for px, py in path_points(DISCORD)], fill=255)
    for cx, cy, rx, ry in EYES:
        d.ellipse((ox + (cx - rx) * s, oy + (cy - ry) * s, ox + (cx + rx) * s, oy + (cy + ry) * s), fill=0)
    return m


def glyph_mask_globe(size):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    c = size / 2
    r = size * 0.27
    lw = max(1, int(size * 0.035))
    d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=lw)
    d.ellipse((c - r * 0.42, c - r, c + r * 0.42, c + r), outline=255, width=lw)
    d.line((c, c - r, c, c + r), fill=255, width=lw)
    d.line((c - r, c, c + r, c), fill=255, width=lw)
    for f in (-0.52, 0.52):
        yy = c + r * f
        half = math.sqrt(max(0.0, r * r - (r * f) ** 2))
        d.line((c - half, yy, c + half, yy), fill=255, width=lw)
    return m


def draw_glyph(base, mask_fn, pressed):
    big = CELL * SS
    mask = mask_fn(big)
    outline = mask.filter(ImageFilter.MaxFilter(SS + 1 if SS % 2 == 0 else SS))
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    layer.paste((120, 0, 0, 255), (0, 0), outline)
    # dégradé rouge (plus clair en haut), comme les icônes d'origine
    grad = Image.new("RGBA", (big, big))
    gd = ImageDraw.Draw(grad)
    for yy in range(big):
        t = yy / big
        gd.line((0, yy, big, yy), fill=(int(255 - 50 * t), int(30 - 30 * t), int(20 - 20 * t), 255))
    layer.paste(grad, (0, 0), mask)
    layer = layer.resize((CELL, CELL), Image.LANCZOS)
    if pressed:
        layer = ImageChops.offset(layer, 1, 1)
    out = base.copy()
    out.alpha_composite(layer)
    return out


def main():
    sheet = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for row, y in enumerate(STATES_Y):
        base = blank_button(y)
        for col, fn in enumerate((glyph_mask_globe, glyph_mask_discord)):
            sheet.paste(draw_glyph(base, fn, row == 2), (col * CELL, row * CELL))
    sheet.save(DST)
    sheet.crop((0, 0, 2 * CELL, 3 * CELL)).resize((4 * CELL, 6 * CELL), Image.NEAREST).save(PREVIEW)
    print(DST)


if __name__ == "__main__":
    main()
