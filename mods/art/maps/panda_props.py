"""Décors neufs du stade du Panda (2026-12-17) : textures et maillages .3DA.

    py mods\\art\\maps\\panda_props.py [dossier d'aperçus .obj]

Écrit dans mods\\data\\Data :
  Textures\\PandaDecor.png (atlas opaque 512², 4x4 cases), Textures\\PandaFeuilles.png (feuillage à transparence)
  Meshes\\Objects\\Panda*.3DA
Les objets posés dans la map reçoivent leur éclairage (.cmp) à la construction du stade (make_stadiums.py).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meshkit as K  # noqa: E402

ROOT = K.ROOT
DATA = os.path.join(ROOT, "mods", "data", "Data")
TEX_DIR = os.path.join(DATA, "Textures")
MESH_DIR = os.path.join(DATA, "Meshes", "Objects")

ATLAS = "PandaDecor.png"
LEAVES = "PandaFeuilles.png"
FLOWERS = "PandaKwiatki.png"  # remplace T_RoslinkaKwiatki dans les touffes d'herbe
A = 512
CELL = 128
MARGIN = 8

# cases de l'atlas (colonne, ligne)
CELLS = {
    "red": (0, 0), "roof": (1, 0), "gold": (2, 0), "stone": (3, 0),
    "bamboo": (0, 1), "bark": (1, 1), "plaster": (2, 1), "wood": (3, 1),
    "pine": (0, 2), "blossom": (1, 2), "moss": (2, 2), "light": (3, 2),
    "black": (0, 3), "under": (1, 3), "azalea": (2, 3), "leaf": (3, 3),
}


def region(name, mat=0):
    c, r = CELLS[name]
    m = MARGIN / A
    return K.Region(mat, c * CELL / A + m, r * CELL / A + m, (c + 1) * CELL / A - m, (r + 1) * CELL / A - m)


R = {k: region(k) for k in CELLS}
# feuillage : moitié gauche bambou, moitié droite fleurs (texture à transparence, matériau 1)
LEAF_BAMBOO = K.Region(1, 0.0, 0.0, 0.5, 1.0)
LEAF_BLOSSOM = K.Region(1, 0.5, 0.0, 1.0, 1.0)


# ---------------------------------------------------------------- textures

def _noise(rng, size, scale, octaves=3):
    out = np.zeros((size, size))
    amp = 1.0
    for o in range(octaves):
        n = max(2, int(size / scale * 2 ** o))
        small = rng.rand(n, n)
        img = Image.fromarray((small * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        out += amp * (np.asarray(img, float) / 255 - 0.5)
        amp *= 0.5
    return out


def make_atlas(rng):
    img = np.zeros((A, A, 3))
    S = CELL

    def cell(name):
        c, r = CELLS[name]
        return slice(r * S, (r + 1) * S), slice(c * S, (c + 1) * S)

    yy, xx = np.mgrid[0:S, 0:S] / S

    def fill(name, rgb, n_amp=0.08, n_scale=24):
        n = _noise(rng, S, n_scale)
        col = np.asarray(rgb, float) / 255
        img[cell(name)] = np.clip(col[None, None, :] * (1 + n_amp * n[:, :, None] * 2), 0, 1)

    fill("red", (196, 48, 36), 0.06)
    # tuiles : rangées horizontales et sillons verticaux
    fill("roof", (62, 78, 76), 0.08)
    rows = 0.75 + 0.25 * (np.abs(np.sin(yy * math.pi * 8)) ** 0.5)
    grooves = 0.8 + 0.2 * np.abs(np.sin(xx * math.pi * 10))
    img[cell("roof")] *= (rows * grooves)[:, :, None]
    fill("gold", (214, 168, 40), 0.1)
    fill("stone", (150, 148, 138), 0.25, 12)
    # bambou : vert, nœuds sombres en haut et en bas de la case, stries verticales
    fill("bamboo", (126, 168, 62), 0.06)
    streak = 0.92 + 0.08 * np.sin(xx * math.pi * 14 + _noise(rng, S, 40) * 3)
    node = 1 - 0.45 * (np.exp(-((yy - 0.02) / 0.03) ** 2) + np.exp(-((yy - 0.98) / 0.03) ** 2))
    shade = 0.8 + 0.2 * np.sin(xx * math.pi)  # dégradé autour du tube
    img[cell("bamboo")] *= (streak * node * shade)[:, :, None]
    fill("bark", (78, 56, 42), 0.15)
    img[cell("bark")] *= (0.8 + 0.2 * np.abs(np.sin(xx * math.pi * 9 + _noise(rng, S, 20) * 4)))[:, :, None]
    fill("plaster", (236, 228, 210), 0.04)
    fill("wood", (138, 92, 50), 0.1)
    img[cell("wood")] *= (0.85 + 0.15 * np.sin(yy * math.pi * 6))[:, :, None]
    fill("pine", (46, 92, 56), 0.3, 8)
    # fleurs de cerisier : rose, taches blanches et roses foncées
    fill("blossom", (244, 176, 198), 0.12, 8)
    sp = rng.rand(S, S)
    b = img[cell("blossom")]
    b[sp > 0.93] = (1.0, 0.95, 0.97)
    b[sp < 0.05] = (0.86, 0.45, 0.6)
    img[cell("blossom")] = b
    fill("moss", (98, 120, 78), 0.25, 10)
    fill("light", (255, 226, 140), 0.03)
    fill("black", (34, 32, 32), 0.05)
    fill("under", (110, 44, 32), 0.05)
    fill("azalea", (222, 74, 112), 0.2, 8)
    a = img[cell("azalea")]
    a[rng.rand(S, S) < 0.18] = (0.30, 0.48, 0.22)
    img[cell("azalea")] = a
    fill("leaf", (92, 140, 46), 0.2, 10)
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")
    return out


def make_flowers():
    """Touffes de fleurs au sol (texture d'herbe du jeu T_RoslinkaKwiatki) : fleur bleue -> rose, jaune -> blanche."""
    src = Image.open(os.path.join(ROOT, "game_pristine", "Data", "Textures", "T_RoslinkaKwiatki.png")).convert("RGBA")
    a = np.asarray(src, dtype=float)
    rgb = a[..., :3]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    blue = (b > r + 30) & (b > g)
    yellow = (r > 140) & (g > 160) & (b < 120) & (r > g * 0.75)
    lum = rgb.mean(-1, keepdims=True) / 255
    out = rgb.copy()
    out[blue] = (np.array([250, 140, 180]) * np.clip(0.55 + lum[blue] * 0.9, 0, 1.15))
    out[yellow] = (np.array([255, 246, 250]) * np.clip(0.6 + lum[yellow] * 0.5, 0, 1.0))
    a[..., :3] = np.clip(out, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def make_leaves(rng):
    """256² à transparence : à gauche une gerbe de feuilles de bambou, à droite une grappe de fleurs."""
    W, H = 256, 256
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # feuilles de bambou : lancéolées, en éventail depuis le bas de la case
    for k in range(26):
        x0, y0 = rng.uniform(20, 108), rng.uniform(120, 250)
        ang = math.radians(rng.uniform(-150, -30))
        L = rng.uniform(55, 95)
        w = L * 0.13
        x1, y1 = x0 + L * math.cos(ang), y0 + L * math.sin(ang)
        nx, ny = -math.sin(ang) * w, math.cos(ang) * w
        g = int(rng.uniform(100, 165))
        col = (int(g * 0.55), g, int(g * 0.3), 255)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        d.polygon([(x0, y0), (mx + nx, my + ny), (x1, y1), (mx - nx, my - ny)], fill=col)
    # fleurs : petits disques roses à cinq pétales
    for k in range(70):
        cx, cy = rng.uniform(140, 244), rng.uniform(14, 244)
        r = rng.uniform(6, 11)
        pink = (255, int(rng.uniform(165, 205)), int(rng.uniform(190, 220)), 255)
        for p in range(5):
            a = 2 * math.pi * p / 5 + rng.uniform(0, 1)
            px, py = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
            d.ellipse([px - r * 0.5, py - r * 0.5, px + r * 0.5, py + r * 0.5], fill=pink)
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(200, 70, 110, 255))
    return im


# ---------------------------------------------------------------- formes

def roof(m, c, y_eave, eave_r, rise, sides=4, phase=45.0, lift=0.18, thick=10.0, reg=None, under=None, n=6,
         ridge_r=0.0):
    """Toit à pans concaves et coins relevés (chinois). c = centre (x, z) ; eave_r : rayon aux coins."""
    reg = reg or R["roof"]
    under = under or R["under"]
    cx, cz = c
    corners = []
    for k in range(sides + 1):
        a = math.radians(phase + 360.0 * k / sides)
        corners.append(np.array([math.cos(a), math.sin(a)]))

    def pt(k, s, t, dy=0.0):
        # s : 0..1 le long du bord (du coin k au coin k+1), t : 0 sommet .. 1 bord
        e = corners[k] * (1 - s) + corners[k + 1] * s
        cw = abs(s - 0.5) * 2  # 1 aux coins
        r = ridge_r + (eave_r - ridge_r) * t
        xz = e * r
        y = y_eave + rise * (1 - t) ** 1.7 + lift * eave_r * (cw ** 3) * (t ** 2) + dy
        return np.array([cx + xz[0], y, cz + xz[1]])
    for k in range(sides):
        for i in range(n):
            for j in range(n):
                s0, s1 = j / n, (j + 1) / n
                t0, t1 = i / n, (i + 1) / n
                a, b, cc, d = pt(k, s0, t1), pt(k, s1, t1), pt(k, s1, t0), pt(k, s0, t0)
                st = ((s0 * 2, t1 * 2), (s1 * 2, t1 * 2), (s1 * 2, t0 * 2), (s0 * 2, t0 * 2))
                m.quad(a, b, cc, d, reg, st)
                # dessous
                a2, b2, c2, d2 = (pt(k, s, t, -thick) for s, t in ((s0, t1), (s1, t1), (s1, t0), (s0, t0)))
                m.quad(d2, c2, b2, a2, under)
            # bord (tranche)
        for j in range(n):
            s0, s1 = j / n, (j + 1) / n
            m.quad(pt(k, s0, 1, -thick), pt(k, s1, 1, -thick), pt(k, s1, 1), pt(k, s0, 1), R["black"])
    return m


def pagoda():
    m = K.Mesh()
    # socle de pierre à deux marches
    m.box((0, 0, 0), (620, 50, 620), R["stone"])
    m.box((0, 50, 0), (540, 40, 540), R["stone"])
    y = 90.0
    body = 400.0
    tiers = 5
    for i in range(tiers):
        h = 210 if i == 0 else 150
        # murs blancs, piliers rouges aux coins et au milieu, frise rouge en haut
        m.box((0, y, 0), (body, h, body), R["plaster"], bottom=False)
        for sx in (-1, 0, 1):
            for sz in (-1, 1):
                for (px, pz) in ((sx * body / 2, sz * body / 2), (sz * body / 2, sx * body / 2)):
                    m.tube((px, y, pz), (px, y + h, pz), 16, 16, R["red"], sides=6, cap_top=False)
        m.box((0, y + h - 30, 0), (body + 8, 30, body + 8), R["red"], bottom=False)
        # porte sombre au rez-de-chaussée, fenêtres rondes ensuite (face -x, vers la caméra)
        if i == 0:
            m.box((-body / 2 - 2, y, 0), (6, 130, 90), R["black"])
        else:
            m.box((-body / 2 - 2, y + 40, 0), (6, 60, 60), R["black"])
        y += h
        eave = body * 0.95
        roof(m, (0, 0), y, eave, 70 if i < tiers - 1 else 140, sides=4, phase=45, lift=0.22, thick=14,
             ridge_r=body * 0.38 if i < tiers - 1 else 0)
        body *= 0.82
        y += 70 if i < tiers - 1 else 140
    # flèche dorée : anneaux et pointe
    for k in range(5):
        m.tube((0, y + k * 40, 0), (0, y + k * 40 + 14, 0), 34 - k * 4, 34 - k * 4, R["gold"], sides=10)
        m.tube((0, y + k * 40 + 14, 0), (0, y + (k + 1) * 40, 0), 10, 10, R["gold"], sides=8, cap_top=False)
    m.tube((0, y + 200, 0), (0, y + 290, 0), 18, 0, R["gold"], sides=8)
    return m


def gate():
    """Portique rouge (paifang / torii) : deux piliers, deux poutres, linteau noir relevé aux bouts."""
    m = K.Mesh()
    w = 520.0
    for sx in (-1, 1):
        x = sx * w / 2
        m.tube((x, 0, 0), (x, 40, 0), 44, 40, R["stone"], sides=8, smooth=False)
        m.tube((x, 40, 0), (x, 470, 0), 24, 21, R["red"], sides=10)
    # poutre basse (nuki)
    m.box((0, 360, 0), (w + 120, 34, 30), R["red"])
    # plaque centrale
    m.box((0, 394, 0), (70, 70, 10), R["black"])
    m.box((0, 397, 0), (54, 64, 13), R["gold"])
    # linteau supérieur : segments courbés, bouts relevés
    n = 12
    L = w + 260
    for k in range(n):
        s0, s1 = -0.5 + k / n, -0.5 + (k + 1) / n
        y0 = 470 + 60 * (abs(s0) * 2) ** 2.2
        y1 = 470 + 60 * (abs(s1) * 2) ** 2.2
        x0, x1 = s0 * L, s1 * L
        for (yb, hh, dz, reg) in ((0, 30, 42, R["red"]), (30, 24, 54, R["black"])):
            a = np.array([x0, y0 + yb, -dz / 2])
            b = np.array([x1, y1 + yb, -dz / 2])
            # pavé incliné entre a et b
            up = np.array([0, hh, 0])
            dzv = np.array([0, 0, dz])
            m.quad(a, b, b + up, a + up, reg)
            m.quad(b + dzv, a + dzv, a + up + dzv, b + up + dzv, reg)
            m.quad(a + up, b + up, b + up + dzv, a + up + dzv, reg)
            m.quad(a + dzv, b + dzv, b, a, reg)
    for sx in (-1, 1):
        x = sx * L / 2
        yy = 470 + 60
        m.quad(np.array([x, yy, -27]), np.array([x, yy, 27]), np.array([x, yy + 54, 27]), np.array([x, yy + 54, -27]),
               R["black"], two_sided=True)
    return m


def lantern():
    """Lanterne de pierre (tōrō)."""
    m = K.Mesh()
    st = R["stone"]
    m.tube((0, 0, 0), (0, 18, 0), 46, 42, st, sides=6, smooth=False)
    m.tube((0, 18, 0), (0, 80, 0), 13, 11, st, sides=8)
    m.tube((0, 80, 0), (0, 94, 0), 36, 36, st, sides=6, smooth=False)
    # foyer : cube lumineux et quatre montants
    m.box((0, 94, 0), (40, 38, 40), R["light"], bottom=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((sx * 20, 94, sz * 20), (10, 38, 10), st, bottom=False)
    roof(m, (0, 0), 136, 52, 26, sides=6, phase=0, lift=0.25, thick=6, reg=st, under=st, n=3)
    m.tube((0, 160, 0), (0, 176, 0), 7, 0, st, sides=6)
    m.blob((0, 168, 0), (9, 9, 9), st, sub=1, noise=0.0, flat_bottom=None)
    return m


def pavilion():
    """Kiosque hexagonal : six colonnes rouges, balustrade, toit relevé."""
    m = K.Mesh()
    m.tube((0, 0, 0), (0, 45, 0), 270, 260, R["stone"], sides=6, smooth=False, phase=0)
    for k in range(6):
        a = math.radians(60 * k)
        x, z = 220 * math.cos(a), 220 * math.sin(a)
        m.tube((x, 45, z), (x, 330, z), 14, 14, R["red"], sides=8, cap_top=False)
        a2 = math.radians(60 * (k + 1))
        x2, z2 = 220 * math.cos(a2), 220 * math.sin(a2)
        if k != 3:  # entrée côté caméra
            for (yb, hh) in ((95, 10), (135, 8)):
                p, q = np.array([x, 45 + yb, z]), np.array([x2, 45 + yb, z2])
                m.quad(p, q, q + [0, hh, 0], p + [0, hh, 0], R["red"], two_sided=True)
        # frise sous le toit
        p, q = np.array([x, 300, z]), np.array([x2, 300, z2])
        m.quad(p, q, q + [0, 30, 0], p + [0, 30, 0], R["red"], two_sided=True)
    roof(m, (0, 0), 330, 330, 180, sides=6, phase=0, lift=0.24, thick=12)
    m.tube((0, 505, 0), (0, 560, 0), 14, 0, R["gold"], sides=8)
    m.blob((0, 515, 0), (18, 18, 18), R["gold"], sub=1, noise=0.0, flat_bottom=None)
    return m


def bridge(length=900.0, width=170.0, rise=150.0):
    """Pont arqué rouge (le long de x), tablier en bois, garde-corps rouges."""
    m = K.Mesh()
    n = 14
    xs = np.linspace(-length / 2, length / 2, n + 1)

    def y(x):
        return rise * (1 - (2 * x / length) ** 2)
    hw = width / 2
    th = 24
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        a0, a1 = y(x0), y(x1)
        p = lambda x, yy, z: np.array([x, yy, z])  # noqa: E731
        m.quad(p(x0, a0, hw), p(x1, a1, hw), p(x1, a1, -hw), p(x0, a0, -hw), R["wood"], ((0, 1), (1, 1), (1, 0), (0, 0)))
        m.quad(p(x0, a0 - th, -hw), p(x1, a1 - th, -hw), p(x1, a1 - th, hw), p(x0, a0 - th, hw), R["red"])
        for s in (-1, 1):
            z = s * hw
            if s > 0:
                m.quad(p(x0, a0 - th, z), p(x1, a1 - th, z), p(x1, a1, z), p(x0, a0, z), R["red"])
            else:
                m.quad(p(x1, a1 - th, z), p(x0, a0 - th, z), p(x0, a0, z), p(x1, a1, z), R["red"])
            # main courante
            m.quad(p(x0, a0 + 62, z), p(x1, a1 + 62, z), p(x1, a1 + 72, z), p(x0, a0 + 72, z), R["red"], two_sided=True)
            m.quad(p(x0, a0 + 25, z), p(x1, a1 + 25, z), p(x1, a1 + 31, z), p(x0, a0 + 31, z), R["red"], two_sided=True)
            if i % 2 == 0 or i == n - 1:
                xx = x0 if i % 2 == 0 else x1
                m.tube((xx, y(xx), z), (xx, y(xx) + 82, z), 7, 7, R["red"], sides=6)
                m.blob((xx, y(xx) + 86, z), (9, 9, 9), R["gold"], sub=1, noise=0, flat_bottom=None)
    # piles sous les bouts
    for s in (-1, 1):
        m.box((s * (length / 2 - 30), -120, 0), (60, 120, width + 20), R["stone"])
    return m


def bamboo(seed, stalks=7, h=(650, 950), spread=60):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for k in range(stalks):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, spread)
        bx, bz = r * math.cos(a), r * math.sin(a)
        H = rng.uniform(*h)
        lean = np.array([math.cos(a), 0, math.sin(a)]) * rng.uniform(0.04, 0.12)
        rad = rng.uniform(8, 12)
        # détail réduit (couche d'arbres, 952 touffes sur la map) : tiges à 3 côtés en tronçons de deux nœuds, une
        # carte de feuilles plus grande par tronçon au lieu de deux
        low = K.LOW["tube_sides"] is not None
        seg = int(H / 110)
        step, sides, cards, grow = (2, 3, 1, 1.3) if low else (1, 6, 2, 1.0)
        top = None
        for s in range(0, seg, step):
            s1 = min(s + step, seg)
            y0, y1 = H * s / seg, H * s1 / seg
            p0 = np.array([bx, y0, bz]) + lean * y0
            p1 = np.array([bx, y1, bz]) + lean * y1
            rr = rad * (1 - 0.35 * s / seg)
            m.tube(p0, p1, rr, rr * 0.97, R["bamboo"], sides=sides, cap_top=False)
            top = p1
            # feuilles sur le tiers haut
            if s >= seg * 0.45:
                for j in range(cards):
                    m.card(p1 + [0, -20, 0], rng.uniform(140, 200) * grow, rng.uniform(110, 160) * grow, LEAF_BAMBOO,
                           yaw=rng.uniform(0, 180), tilt=rng.uniform(-25, 25))
        m.card(top, 160, 140, LEAF_BAMBOO, yaw=rng.uniform(0, 180))
    return m


def sakura(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    H = rng.uniform(260, 320)
    trunk_top = np.array([rng.uniform(-30, 30), H, rng.uniform(-30, 30)])
    m.tube((0, -10, 0), trunk_top, 30, 20, R["bark"], sides=7)
    ends = []
    for b in range(4):
        a = 2 * math.pi * b / 4 + rng.uniform(-0.4, 0.4)
        L = rng.uniform(150, 220)
        end = trunk_top + np.array([L * math.cos(a), rng.uniform(70, 150), L * math.sin(a)])
        m.tube(trunk_top, end, 16, 8, R["bark"], sides=6)
        ends.append(end)
    for i, e in enumerate(ends + [trunk_top + [0, 160, 0]]):
        rr = rng.uniform(130, 175)
        m.blob(e + [0, 20, 0], (rr, rr * 0.72, rr), R["blossom"], sub=2, noise=0.2, seed=seed * 10 + i, flat_bottom=0.5)
        # quelques grappes à transparence qui débordent
        for j in range(3):
            d = rng.normal(size=3)
            d[1] = abs(d[1]) * 0.3
            d = d / np.linalg.norm(d)
            m.card(e + d * rr * 0.9 - [0, 30, 0], 110, 90, LEAF_BLOSSOM, yaw=rng.uniform(0, 180))
    return m


def pine(seed):
    """Pin chinois : tronc tordu, coussins de feuillage plats et étagés."""
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    pts = [np.array([0.0, -10, 0])]
    for k in range(4):
        pts.append(pts[-1] + [rng.uniform(-60, 60), rng.uniform(120, 160), rng.uniform(-60, 60)])
    for k in range(4):
        m.tube(pts[k], pts[k + 1], 26 - 5 * k, 22 - 5 * k, R["bark"], sides=7)
    for k in range(1, 5):
        for j in range(2 if k < 4 else 1):
            a = rng.uniform(0, 2 * math.pi)
            L = rng.uniform(90, 200) * (1.2 - k * 0.15)
            end = pts[k] + [L * math.cos(a), rng.uniform(-10, 40), L * math.sin(a)]
            m.tube(pts[k], end, 9, 5, R["bark"], sides=5)
            rr = rng.uniform(110, 150) * (1.15 - k * 0.12)
            m.blob(end + [0, 15, 0], (rr, rr * 0.32, rr * 0.85), R["pine"], sub=2, noise=0.15, seed=seed * 7 + k * 3 + j,
                   flat_bottom=0.6)
    return m


def bush(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    # buisson taillé : feuillage vert, fleurs roses par endroits
    for i in range(4):
        c = (rng.uniform(-60, 60), 40, rng.uniform(-60, 60))
        rr = rng.uniform(55, 85)
        reg = R["azalea"] if i in (0, 2) else R["leaf"]
        m.blob(c, (rr, rr * 0.75, rr), reg, sub=2, noise=0.12, seed=seed * 5 + i, flat_bottom=0.5)
    return m


def rock(seed):
    m = K.Mesh()
    rng = np.random.RandomState(seed)
    m.blob((0, 0, 0), (rng.uniform(80, 130), rng.uniform(70, 120), rng.uniform(70, 110)), R["moss"], sub=2,
           noise=0.3, seed=seed, flat_bottom=0.15)
    return m


# nom -> (fabrique, est-ce un arbre de la couche d'arbres)
PROPS = {
    "PandaPagode": pagoda,
    "PandaPortique": gate,
    "PandaLanterne": lantern,
    "PandaKiosque": pavilion,
    "PandaPont": bridge,
    "PandaBambou1": lambda: bamboo(1),
    "PandaBambou2": lambda: bamboo(2, stalks=5, h=(480, 700), spread=45),
    "PandaCerisier": lambda: sakura(3),
    "PandaPin": lambda: pine(4),
    "PandaBuisson": lambda: bush(5),
    "PandaRocher": lambda: rock(6),
}

# maillages de la couche d'arbres (dessinés des centaines de fois) : détail réduit, voir meshkit.low_detail
FOREST = {"PandaBambou1", "PandaBambou2", "PandaCerisier", "PandaPin", "PandaBuisson"}

_MESHES = {}


def mesh(name):
    if name not in _MESHES:
        _MESHES[name] = K.build_prop(PROPS, name, FOREST)
    return _MESHES[name]


def write_obj(m, path, tex_dir):
    """Export .obj/.mtl pour contrôler les formes dans Blender."""
    P, N, UV, faces, fmat = m.arrays()
    base = os.path.splitext(path)[0]
    with open(base + ".mtl", "w") as f:
        for i, t in enumerate((ATLAS, LEAVES)):
            f.write("newmtl m%d\nmap_Kd %s\n" % (i, os.path.join(tex_dir, t).replace("\\", "/")))
    with open(path, "w") as f:
        f.write("mtllib %s\n" % os.path.basename(base + ".mtl"))
        for p in P:
            f.write("v %f %f %f\n" % tuple(p))
        for uv in UV:
            f.write("vt %f %f\n" % (uv[0], 1 - uv[1]))
        for n in N:
            f.write("vn %f %f %f\n" % tuple(n))
        cur = None
        for i, fc in enumerate(faces):
            if fmat[i] != cur:
                cur = fmat[i]
                f.write("usemtl m%d\n" % cur)
            a, b, c = (int(x) + 1 for x in fc)
            f.write("f %d/%d/%d %d/%d/%d %d/%d/%d\n" % (a, a, a, b, b, b, c, c, c))


def main():
    rng = np.random.RandomState(12)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(MESH_DIR, exist_ok=True)
    make_atlas(rng).save(os.path.join(TEX_DIR, ATLAS))
    make_leaves(rng).save(os.path.join(TEX_DIR, LEAVES))
    make_flowers().save(os.path.join(TEX_DIR, FLOWERS))
    obj_dir = sys.argv[1] if len(sys.argv) > 1 else None
    for name in PROPS:
        m = mesh(name)
        K.write_3da(m, os.path.join(MESH_DIR, name + ".3DA"), [ATLAS, LEAVES], name[:31])
        lo, hi = m.bbox()
        print("%-14s %5d faces  %s .. %s" % (name, m.F, np.round(lo).astype(int), np.round(hi).astype(int)))
        if obj_dir:
            os.makedirs(obj_dir, exist_ok=True)
            write_obj(m, os.path.join(obj_dir, name + ".obj"), TEX_DIR)


if __name__ == "__main__":
    main()
