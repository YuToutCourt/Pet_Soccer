"""Décors neufs du stade du Tigre (2026-12-17) : temple en ruine dans une gorge de jungle.

    py mods\\art\\maps\\tiger_props.py [dossier d'aperçus .obj]

Écrit dans mods\\data\\Data :
  Textures\\TigreDecor.png (atlas opaque 512², 4x4 cases), Textures\\TigreFeuilles.png (feuillage à transparence,
  4 quarts : feuilles larges, fronde de fougère, feuille de bananier, lianes)
  Meshes\\Objects\\Tigre*.3DA
Repère des objets : Y en haut, la face « avant » regarde -x (vers la caméra quand yaw = 0).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meshkit as K  # noqa: E402

ROOT = K.ROOT
DATA = os.path.join(ROOT, "mods", "data", "Data")
TEX_DIR = os.path.join(DATA, "Textures")
MESH_DIR = os.path.join(DATA, "Meshes", "Objects")

ATLAS = "TigreDecor.png"
LEAVES = "TigreFeuilles.png"
A = 512
CELL = 128
MARGIN = 8

# hauteur de la cascade (unités du maillage) et recul du haut de la falaise sur cette hauteur (un pixel du relief)
CASCADE_H = 1300.0
CASCADE_LEAN = 15000.0 / 128

CELLS = {
    "stone": (0, 0), "mossy": (1, 0), "carved": (2, 0), "black": (3, 0),
    "bark": (0, 1), "root": (1, 1), "canopy": (2, 1), "canopy2": (3, 1),
    "moss": (0, 2), "water": (1, 2), "fall": (2, 2), "foam": (3, 2),
    "tiger": (0, 3), "cream": (1, 3), "gold": (2, 3), "stem": (3, 3),
}


def region(name, mat=0):
    c, r = CELLS[name]
    m = MARGIN / A
    return K.Region(mat, c * CELL / A + m, r * CELL / A + m, (c + 1) * CELL / A - m, (r + 1) * CELL / A - m)


R = {k: region(k) for k in CELLS}
_E = 0.008
LEAF_BROAD = K.Region(1, 0.0 + _E, 0.0 + _E, 0.5 - _E, 0.5 - _E)
LEAF_FERN = K.Region(1, 0.5 + _E, 0.0 + _E, 1.0 - _E, 0.5 - _E)
LEAF_BANANA = K.Region(1, 0.0 + _E, 0.5 + _E, 0.5 - _E, 1.0 - _E)
LEAF_VINE = K.Region(1, 0.5 + _E, 0.5 + _E, 1.0 - _E, 1.0 - _E)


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

    def moss_over(name, amount):
        mask = _noise(rng, S, 20) + 0.25 * _noise(rng, S, 5)
        w = np.clip((mask - (0.25 - amount)) / 0.12, 0, 1)[:, :, None]
        green = np.array([86, 116, 52]) / 255 * (1 + 0.3 * _noise(rng, S, 6)[:, :, None])
        img[cell(name)] = img[cell(name)] * (1 - w) + green * w

    # pierre de temple, beige-gris usé
    fill("stone", (156, 146, 120), 0.28, 12)
    fill("mossy", (150, 142, 118), 0.25, 12)
    moss_over("mossy", 0.3)
    # blocs appareillés : joints sombres, rangées décalées, quelques motifs gravés
    fill("carved", (150, 138, 112), 0.22, 14)
    rows = 4
    jy = np.abs(((yy * rows) % 1.0) - 0.5) > 0.46
    shift = (np.floor(yy * rows) % 2) * 0.25
    jx = np.abs((((xx + shift) * 2) % 1.0) - 0.5) > 0.47
    joint = (jy | jx)
    img[cell("carved")][joint] *= 0.55
    # losanges gravés au milieu des blocs
    u = ((xx + shift) * 2) % 1.0
    v = (yy * rows) % 1.0
    dia = (np.abs(u - 0.5) * 1.0 + np.abs(v - 0.5) * 0.5) < 0.16
    ring = dia & ~((np.abs(u - 0.5) * 1.0 + np.abs(v - 0.5) * 0.5) < 0.11)
    img[cell("carved")][ring] *= 0.7
    moss_over("carved", 0.12)
    fill("black", (30, 28, 24), 0.05)
    # écorce gris-brun à stries verticales
    fill("bark", (104, 90, 72), 0.12)
    img[cell("bark")] *= (0.8 + 0.2 * np.abs(np.sin(xx * math.pi * 11 + _noise(rng, S, 20) * 4)))[:, :, None]
    fill("root", (122, 112, 92), 0.12, 16)
    # canopée : vert profond moucheté
    fill("canopy", (46, 96, 40), 0.35, 6)
    sp = rng.rand(S, S)
    c = img[cell("canopy")]
    c[sp > 0.9] *= 1.35
    c[sp < 0.08] *= 0.6
    img[cell("canopy")] = np.clip(c, 0, 1)
    fill("canopy2", (88, 134, 46), 0.35, 6)
    c = img[cell("canopy2")]
    c[rng.rand(S, S) > 0.9] *= 1.25
    img[cell("canopy2")] = np.clip(c, 0, 1)
    fill("moss", (72, 108, 46), 0.3, 8)
    # eau du bassin : vert-bleu, rides claires
    fill("water", (44, 104, 104), 0.12, 30)
    rip = np.sin((xx * 9 + _noise(rng, S, 30) * 2.5) * math.pi * 2) * np.sin((yy * 5 + _noise(rng, S, 30) * 2) * math.pi * 2)
    img[cell("water")] *= (1 + 0.18 * (rip > 0.75))[:, :, None]
    # cascade : stries verticales blanches et bleutées
    n1 = _noise(rng, S, 60)
    streak = np.sin(xx * math.pi * 2 * 7 + n1 * 3) * 0.5 + 0.5
    streak2 = np.sin(xx * math.pi * 2 * 17 + _noise(rng, S, 40) * 5) * 0.5 + 0.5
    v = 0.55 + 0.3 * streak + 0.15 * streak2
    col = np.array([150, 196, 214]) / 255 * (1 - v[:, :, None]) + np.array([248, 252, 255]) / 255 * v[:, :, None]
    img[cell("fall")] = np.clip(col, 0, 1)
    fill("foam", (236, 244, 246), 0.06, 10)
    # tigre : orange, rayures noires ondulées (verticales dans la texture : autour du corps sur les boules)
    fill("tiger", (228, 126, 34), 0.08, 20)
    wav = np.sin((xx * 6 + 0.12 * np.sin(yy * math.pi * 3) + 0.06 * _noise(rng, S, 30)) * math.pi * 2)
    stripe = (wav > 0.55) & (np.abs(yy - 0.5) < 0.42 + 0.05 * np.sin(xx * 40))
    img[cell("tiger")][stripe] = np.array([28, 22, 20]) / 255
    fill("cream", (242, 230, 204), 0.05)
    fill("gold", (214, 170, 58), 0.12)
    fill("stem", (118, 150, 64), 0.08)
    img[cell("stem")] *= (0.85 + 0.15 * np.sin(xx * math.pi * 9))[:, :, None]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")


def make_leaves(rng):
    """512² à transparence, 4 quarts de 256 : feuilles larges | fronde de fougère / feuille de bananier | lianes.
    Les cartes ont leur pied en bas de la case."""
    W = 512
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def leaf(cx, cy, L, w, ang, col):
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        pts = []
        for k in range(9):
            t = k / 8
            ww = w * math.sin(math.pi * t) ** 0.8
            pts.append((cx + dx * L * t + nx * ww, cy + dy * L * t + ny * ww))
        for k in range(8, -1, -1):
            t = k / 8
            ww = w * math.sin(math.pi * t) ** 0.8
            pts.append((cx + dx * L * t - nx * ww, cy + dy * L * t - ny * ww))
        d.polygon(pts, fill=col)
        d.line([(cx, cy), (cx + dx * L * 0.9, cy + dy * L * 0.9)], fill=tuple(int(x * 0.75) for x in col[:3]) + (255,), width=1)

    # quart 1 : grappe de feuilles larges et brillantes
    for k in range(60):
        cx, cy = rng.uniform(20, 236), rng.uniform(20, 240)
        g = int(rng.uniform(80, 150))
        col = (int(g * 0.45), g, int(g * 0.28), 255)
        leaf(cx, cy, rng.uniform(40, 70), rng.uniform(12, 20), rng.uniform(0, 2 * math.pi), col)
    # quart 2 : fronde de fougère (rachis du bas vers le haut, folioles qui raccourcissent)
    ox = 256
    pts = [(ox + 128 + 18 * math.sin(t * 2.2) * t, 250 - 238 * t) for t in np.linspace(0, 1, 40)]
    for i in range(1, len(pts)):
        d.line([pts[i - 1], pts[i]], fill=(70, 100, 40, 255), width=3)
    for i in range(2, len(pts) - 1, 1):
        t = i / len(pts)
        px, py = pts[i]
        Lf = 100 * (1 - t) ** 0.9 + 8
        for s in (-1, 1):
            ang = math.radians(-90 + s * (70 - 25 * t))
            g = int(120 + 50 * t)
            leaf(px, py, Lf, 5 + 4 * (1 - t), ang, (int(g * 0.5), g, int(g * 0.3), 255))
    # quart 3 : feuille de bananier (nervure au milieu, déchirures)
    oy = 256
    side = []
    for k in range(41):
        t = k / 40
        w = 92 * math.sin(math.pi * min(1, t * 1.05)) ** 0.55
        side.append((128 + w, oy + 252 - 244 * t))
    other = [(256 - x, y) for (x, y) in side]
    d.polygon(side + other[::-1], fill=(92, 158, 58, 255))
    for k in range(40):
        t = k / 40
        y = oy + 252 - 244 * t
        w = 92 * math.sin(math.pi * min(1, t * 1.05)) ** 0.55
        g = (78, 140, 50, 255)
        d.line([(128, y), (128 + w, y - 18)], fill=g, width=1)
        d.line([(128, y), (128 - w, y - 18)], fill=g, width=1)
    for k in range(7):
        t = rng.uniform(0.2, 0.85)
        y = oy + 252 - 244 * t
        s = rng.choice([-1, 1])
        w = 92 * math.sin(math.pi * t) ** 0.55
        d.line([(128 + s * 10, y), (128 + s * (w + 4), y - 20)], fill=(0, 0, 0, 0), width=3)
    d.line([(128, oy + 255), (128, oy + 8)], fill=(176, 196, 96, 255), width=5)
    # quart 4 : lianes pendantes, feuilles en cœur
    ox, oy = 256, 256
    for k in range(3):
        x0 = ox + 45 + k * 83 + rng.uniform(-10, 10)
        ph = rng.uniform(0, 6)
        prev = None
        for j in range(60):
            y = oy + 2 + j * 4.2
            x = x0 + 10 * math.sin(j * 0.1 + ph)
            if prev:
                d.line([prev, (x, y)], fill=(78, 90, 38, 255), width=6)
            prev = (x, y)
            if j % 3 == 0:
                s = 1 if (j // 3) % 2 else -1
                g = int(rng.uniform(95, 160))
                leaf(x, y, rng.uniform(20, 32), 9, math.radians(90 + s * 55), (int(g * 0.45), g, int(g * 0.25), 255))
    return im


# ---------------------------------------------------------------- formes

def vine(m, top, h, yaw, w=None, rng=None):
    """Liane pendante : carte dont le haut est en top."""
    top = np.asarray(top, float)
    w = w or 70
    m.card(top - [0, h, 0], w, h, LEAF_VINE, yaw=yaw)


def temple():
    """Pyramide à degrés en ruine, escalier face à -x, sanctuaire à tour sur le dessus."""
    m = K.Mesh()
    rng = np.random.RandomState(31)
    widths = [1100, 900, 720, 560]
    h = 150
    y = 0.0
    for i, w in enumerate(widths):
        m.box((0, y, 0), (w, h, w), R["carved"], top=R["mossy"], bottom=False)
        m.box((0, y + h - 24, 0), (w + 36, 24, w + 36), R["stone"], top=R["mossy"], bottom=False)
        # lianes sur les murs des degrés
        for k in range(5):
            side = rng.randint(4)
            off = rng.uniform(-0.42, 0.42) * w
            if side == 0 and abs(off) < 170:
                continue  # pas sur l'escalier
            hh = rng.uniform(70, 140)
            pos = {0: (-w / 2 - 22, off), 1: (w / 2 + 22, off), 2: (off, -w / 2 - 22), 3: (off, w / 2 + 22)}[side]
            yaw = 90 if side < 2 else 0
            vine(m, (pos[0], y + h - 4, pos[1]), hh, yaw, w=rng.uniform(50, 80))
        # touffes de verdure aux coins des terrasses
        for sx in (-1, 1):
            for sz in (-1, 1):
                if rng.rand() < 0.6:
                    r = rng.uniform(40, 70)
                    m.blob((sx * (w / 2 - 50), y + h, sz * (w / 2 - 50)), (r, r * 0.6, r), R["canopy2"], sub=1,
                           noise=0.2, seed=rng.randint(999), flat_bottom=0.4)
        y += h
    top_y = y
    # escalier : marches en dalles (pas de faces latérales confondues)
    n = 20
    rise = top_y / n
    x0, x1 = -widths[0] / 2 - 170, -widths[-1] / 2 + 10
    run = (x1 - x0) / n
    for k in range(n):
        xf = x0 + k * run
        depth = (-widths[-1] / 2 + 40) - xf
        m.box((xf + depth / 2, k * rise, 0), (depth, rise, 240), R["stone"], top=R["mossy"] if k % 5 == 2 else R["stone"],
              bottom=False)
    # joues de l'escalier : poutres inclinées
    for s in (-1, 1):
        z = s * 140
        a = np.array([x0 - 10, 0, z])
        b = np.array([x1, top_y, z])
        hh = np.array([0, 60, 0])
        dz = np.array([0, 0, 40 * s])
        m.quad(a, b, b + hh, a + hh, R["carved"], two_sided=True)
        m.quad(a + dz, b + dz, b + hh + dz, a + hh + dz, R["carved"], two_sided=True)
        m.quad(a + hh, b + hh, b + hh + dz, a + hh + dz, R["mossy"], two_sided=True)
    # sanctuaire en haut : corps, porte sombre vers -x, tour à étages, pointe
    m.box((0, top_y, 0), (400, 230, 400), R["carved"], bottom=False)
    m.box((-202, top_y, 0), (8, 170, 120), R["black"], bottom=False)
    m.box((-206, top_y + 170, 0), (16, 26, 170), R["stone"], bottom=False)
    for sz in (-1, 1):
        m.box((-206, top_y, sz * 76), (16, 170, 22), R["stone"], bottom=False)
    yy = top_y + 230
    s = 380.0
    for k in range(5):
        m.box((0, yy, 0), (s, 66, s), R["carved"], top=R["mossy"], bottom=False)
        # bourgeons aux coins
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.tube((sx * s / 2, yy + 66, sz * s / 2), (sx * s / 2, yy + 66 + 40, sz * s / 2), 16, 0, R["stone"], sides=6)
        yy += 66
        s *= 0.8
    m.tube((0, yy, 0), (0, yy + 190, 0), s / 2, 0, R["stone"], sides=8)
    m.blob((0, yy + 20, 0), (s * 0.55, 30, s * 0.55), R["mossy"], sub=1, noise=0.1, flat_bottom=0.5)
    # gravats au pied
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = widths[0] / 2 + rng.uniform(30, 160)
        x, z = r * math.cos(a), r * math.sin(a)
        if x < -400 and abs(z) < 300:
            continue
        sz = rng.uniform(40, 90)
        m.box((x, 0, z), (sz * 1.6, sz, sz), R["stone"] if rng.rand() < 0.5 else R["carved"], top=R["mossy"],
              yaw=rng.uniform(0, 90), bottom=False)
    return m


def tiger_statue(body=None, belly=None, plinth=True):
    """Tigre couché en sphinx, tête levée, regard vers -x, sur un socle."""
    T = body or R["tiger"]
    C = belly or R["cream"]
    m = K.Mesh()
    y0 = 0.0
    if plinth:
        m.box((0, 0, 0), (300, 70, 150), R["carved"], top=R["mossy"])
        m.box((0, 70, 0), (276, 14, 128), R["stone"], bottom=False)
        y0 = 84.0
    m.blob((18, y0 + 50, 0), (100, 48, 46), T, sub=2, noise=0.04, seed=1, flat_bottom=0.6, seam=math.pi)
    m.blob((-58, y0 + 62, 0), (48, 54, 44), T, sub=2, noise=0.03, seed=2, flat_bottom=0.7, seam=math.pi)
    for s in (-1, 1):
        m.blob((66, y0 + 42, s * 30), (54, 44, 24), T, sub=2, noise=0.03, seed=3, flat_bottom=0.8, seam=math.pi)
        m.tube((-62, y0 + 22, s * 25), (-128, y0 + 12, s * 25), 17, 14, T, sides=8)
        m.blob((-134, y0 + 10, s * 25), (22, 11, 16), C, sub=1, noise=0, flat_bottom=0.9, seam=math.pi)
        m.blob((96, y0 + 10, s * 38), (30, 10, 14), C, sub=1, noise=0, flat_bottom=0.9, seam=math.pi)
    hx, hy = -96.0, y0 + 122
    m.blob((hx, hy, 0), (42, 40, 44), T, sub=2, noise=0.03, seed=4, flat_bottom=None, seam=math.pi)
    m.blob((hx - 34, hy - 14, 0), (24, 19, 26), C, sub=2, noise=0, flat_bottom=None, seam=math.pi)
    m.blob((hx - 14, hy - 24, 0), (26, 14, 34), C, sub=1, noise=0, flat_bottom=None, seam=math.pi)
    m.blob((hx - 56, hy - 6, 0), (7, 6, 9), R["black"], sub=1, noise=0, flat_bottom=None, seam=math.pi)
    for s in (-1, 1):
        m.tube((hx + 6, hy + 28, s * 26), (hx + 12, hy + 56, s * 33), 14, 2, T, sides=6)
        m.blob((hx - 32, hy + 12, s * 17), (5, 6, 6), R["black"], sub=1, noise=0, flat_bottom=None, seam=math.pi)
    pts = [(110, y0 + 38, 26), (140, y0 + 22, 46), (126, y0 + 9, 70), (80, y0 + 7, 78), (40, y0 + 7, 74)]
    for a, b in zip(pts, pts[1:]):
        m.tube(a, b, 10, 9, T, sides=6)
    return m


def column(seed, h=430, broken=False):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    m.box((0, 0, 0), (120, 34, 120), R["stone"], top=R["mossy"])
    if broken:
        hh = h * rng.uniform(0.35, 0.6)
        m.tube((0, 34, 0), (0, 34 + hh, 0), 38, 36, R["stone"], sides=10, top_reg=R["mossy"])
        # éclat incliné au sommet
        m.blob((8, 34 + hh, 0), (40, 18, 40), R["mossy"], sub=1, noise=0.3, seed=seed, flat_bottom=0.9)
        # tambour tombé au pied
        a = rng.uniform(0, 2 * math.pi)
        p = np.array([math.cos(a) * 110, 36, math.sin(a) * 110])
        q = p + np.array([math.cos(a + 1.4) * 150, 0, math.sin(a + 1.4) * 150])
        m.tube(p, q, 36, 36, R["stone"], sides=10, cap_bottom=True, top_reg=R["mossy"])
        top = 34 + hh
    else:
        m.tube((0, 34, 0), (0, 34 + h, 0), 38, 33, R["stone"], sides=10)
        m.box((0, 34 + h, 0), (104, 28, 104), R["carved"])
        m.box((0, 62 + h, 0), (128, 22, 128), R["stone"], top=R["mossy"])
        top = 84 + h
    for k in range(rng.randint(1, 3)):
        a = rng.uniform(0, 180)
        vine(m, (rng.uniform(-30, 30), top, rng.uniform(-30, 30)), rng.uniform(0.4, 0.8) * top, a, w=55)
    return m


def gate():
    """Portique de pierre en ruine : piliers le long de z (face à -x), linteau, fronton à degrés, masque de tigre."""
    m = K.Mesh()
    rng = np.random.RandomState(41)
    half = 290.0
    H = 460.0
    for s in (-1, 1):
        z = s * half
        m.box((0, 0, z), (140, 40, 140), R["stone"], top=R["mossy"])
        y = 40
        while y < H:
            hh = min(70.0, H - y)
            m.box((rng.uniform(-3, 3), y, z), (100, hh, 100), R["carved"], yaw=rng.uniform(-3, 3), bottom=False)
            y += hh
    m.box((0, H, 0), (130, 70, 2 * half + 190), R["carved"], top=R["mossy"])
    m.box((0, H + 70, 0), (110, 50, 2 * half + 60), R["stone"], top=R["mossy"], bottom=False)
    m.box((0, H + 120, 0), (90, 50, 2 * half - 120), R["carved"], top=R["mossy"], bottom=False)
    m.box((0, H + 170, 0), (70, 50, 2 * half - 300), R["stone"], top=R["mossy"], bottom=False)
    # masque de tigre au centre du linteau, côté -x
    face = K.Mesh()
    face.blob((0, 0, 0), (30, 56, 56), R["tiger"], sub=2, noise=0.02, seed=7, flat_bottom=None, seam=math.pi)
    face.blob((-28, -16, 0), (18, 20, 28), R["cream"], sub=1, noise=0, flat_bottom=None, seam=math.pi)
    face.blob((-44, -8, 0), (7, 6, 10), R["black"], sub=1, noise=0, flat_bottom=None, seam=math.pi)
    for s in (-1, 1):
        face.blob((-24, 16, s * 22), (5, 7, 7), R["black"], sub=1, noise=0, flat_bottom=None, seam=math.pi)
        face.tube((4, 40, s * 34), (6, 72, s * 42), 16, 2, R["tiger"], sides=6)
    m.extend(face, lambda p, isn: p if isn else np.asarray(p) + np.array([-72, H + 40, 0]))
    for k in range(6):
        z = rng.uniform(-half - 60, half + 60)
        vine(m, (-68, H, z), rng.uniform(120, 260), 90, w=rng.uniform(50, 80))
    return m


def shrine():
    """Petit sanctuaire ouvert : estrade à marches, quatre colonnes, toit en degrés, tigre doré au centre."""
    m = K.Mesh()
    rng = np.random.RandomState(51)
    m.box((0, 0, 0), (560, 60, 560), R["carved"], top=R["mossy"])
    for k in range(3):
        m.box((-280 - 30 - k * 30, 0, 0), (60, 60 - k * 20, 220), R["stone"], bottom=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * 200, sz * 200
            m.box((x, 60, z), (80, 26, 80), R["stone"])
            m.tube((x, 86, z), (x, 360, z), 26, 23, R["stone"], sides=8, cap_top=False)
            m.box((x, 360, z), (76, 24, 76), R["carved"])
    y = 384
    for k, w in enumerate((520, 440, 340, 220)):
        m.box((0, y, 0), (w, 44, w), R["carved"] if k % 2 == 0 else R["stone"], top=R["mossy"])
        y += 44
    m.tube((0, y, 0), (0, y + 110, 0), 50, 0, R["stone"], sides=8)
    idol = tiger_statue(body=R["gold"], belly=R["gold"], plinth=False)
    m.box((0, 60, 0), (180, 60, 110), R["carved"])
    m.extend(idol, lambda p, isn: p if isn else np.asarray(p) * 0.55 + np.array([0, 120, 0]))
    for k in range(5):
        vine(m, (rng.uniform(-260, 260), 384, rng.choice([-1, 1]) * 262), rng.uniform(100, 220), 0, w=60)
    return m


def waterfall(H=CASCADE_H, lean=CASCADE_LEAN, w0=220.0, w1=330.0):
    """Cascade : nappe d'eau face à -x, du haut (x = lean, y = H) au bas (x = 0, y = 0), un peu bombée ;
    écume au pied. La falaise derrière recule de lean sur la hauteur."""
    m = K.Mesh()
    rows = max(1, int(round(H / 260)))
    cols = 4

    def P(t, s):  # t : 0 bas .. 1 haut, s : -1..1 en travers
        x = lean * t - 26 - 30 * math.sin(math.pi * t) - 18 * (1 - s * s)
        y = H * t
        w = (w0 + (w1 - w0) * (1 - t)) / 2
        return np.array([x, y, s * w])
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        for j in range(cols):
            s0, s1 = -1 + 2 * j / cols, -1 + 2 * (j + 1) / cols
            st = ((j / cols, 1), ((j + 1) / cols, 1), ((j + 1) / cols, 0), (j / cols, 0))
            m.quad(P(t0, s0), P(t0, s1), P(t1, s1), P(t1, s0), R["fall"], st)
    # lèvre : l'eau arrive du haut de la falaise
    for j in range(cols):
        s0, s1 = -1 + 2 * j / cols, -1 + 2 * (j + 1) / cols
        a, b = P(1, s0), P(1, s1)
        m.quad(a, b, b + [160, 8, 0], a + [160, 8, 0], R["water"])
    # écume
    rng = np.random.RandomState(61)
    for k in range(7):
        r = rng.uniform(60, 110)
        m.blob((rng.uniform(-150, 0), 0, rng.uniform(-1, 1) * w1 * 0.55), (r, r * 0.35, r), R["foam"], sub=2, noise=0.2,
               seed=k, flat_bottom=0.6)
    return m


def pool(rx=470.0, rz=560.0):
    """Surface d'eau d'un bassin (ellipse plate) avec un cerne d'écume en bord."""
    m = K.Mesh()
    n = 28
    c = np.array([0.0, 0, 0])
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = np.array([rx * math.cos(a0), 0, rz * math.sin(a0)])
        p1 = np.array([rx * math.cos(a1), 0, rz * math.sin(a1)])
        m.tri(c, p1, p0, R["water"].uv(0.5, 0.5), R["water"].uv(0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1)),
              R["water"].uv(0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)), 0)
    return m


def rock(seed, big=False):
    m = K.Mesh()
    rng = np.random.RandomState(seed)
    s = 1.8 if big else 1.0
    m.blob((0, 0, 0), (rng.uniform(80, 130) * s, rng.uniform(70, 110) * s, rng.uniform(70, 110) * s), R["mossy"], sub=2,
           noise=0.3, seed=seed, flat_bottom=0.15)
    return m


def jungle_tree(seed, H=(780, 980), crowns=5, reg=None, vines=6):
    """Grand arbre de jungle : tronc droit à contreforts, branches en haut, couronne étalée, lianes."""
    rng = np.random.RandomState(seed)
    reg = reg or R["canopy"]
    m = K.Mesh()
    Ht = rng.uniform(*H)
    top = np.array([rng.uniform(-30, 30), Ht, rng.uniform(-30, 30)])
    mid = top * 0.5 + np.array([rng.uniform(-20, 20), 0, rng.uniform(-20, 20)])
    m.tube((0, -10, 0), mid, 44, 34, R["bark"], sides=8)
    m.tube(mid, top, 34, 24, R["bark"], sides=8)
    # contreforts : ailettes en triangle
    for k in range(5):
        a = 2 * math.pi * k / 5 + rng.uniform(-0.2, 0.2)
        d = np.array([math.cos(a), 0, math.sin(a)])
        r = rng.uniform(120, 170)
        hgt = rng.uniform(150, 230)
        m.tri(d * 30 + [0, hgt, 0], d * r + [0, -10, 0], d * 30 + [0, -10, 0], R["root"].uv(0, 0), R["root"].uv(1, 1),
              R["root"].uv(0, 1), 0, two_sided=True)
    ends = []
    for k in range(crowns):
        a = 2 * math.pi * k / crowns + rng.uniform(-0.3, 0.3)
        L = rng.uniform(170, 280)
        base = top - [0, rng.uniform(0, 120), 0]
        end = base + np.array([L * math.cos(a), rng.uniform(40, 140), L * math.sin(a)])
        m.tube(base, end, 15, 8, R["bark"], sides=6)
        ends.append(end)
    ends.append(top + [0, 90, 0])
    for i, e in enumerate(ends):
        rr = rng.uniform(170, 230)
        m.blob(e + [0, 10, 0], (rr, rr * 0.42, rr), reg, sub=2, noise=0.22, seed=seed * 10 + i, flat_bottom=0.55)
        for j in range(3):
            d = rng.normal(size=3)
            d[1] = 0
            d = d / (np.linalg.norm(d) + 1e-9)
            m.card(e + d * rr * 0.85 - [0, 40, 0], 140, 110, LEAF_BROAD, yaw=rng.uniform(0, 180), tilt=rng.uniform(-20, 20))
    for k in range(vines):
        e = ends[rng.randint(len(ends) - 1)]
        d = rng.normal(size=3)
        d[1] = 0
        d = d / (np.linalg.norm(d) + 1e-9)
        p = e + d * rng.uniform(60, 150) - [0, 30, 0]
        vine(m, p, rng.uniform(280, min(560, p[1] - 30)), rng.uniform(0, 180), w=rng.uniform(70, 100))
    return m


def round_tree(seed):
    """Arbre moyen à couronne ronde, plus clair (figuier), lianes."""
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    Ht = rng.uniform(420, 520)
    top = np.array([rng.uniform(-40, 40), Ht, rng.uniform(-40, 40)])
    m.tube((0, -10, 0), top, 34, 20, R["bark"], sides=7)
    for k in range(3):
        a = 2 * math.pi * k / 3 + rng.uniform(-0.3, 0.3)
        d = np.array([math.cos(a), 0, math.sin(a)])
        m.tri(d * 24 + [0, 120, 0], d * 100 + [0, -10, 0], d * 24 + [0, -10, 0], R["root"].uv(0, 0), R["root"].uv(1, 1),
              R["root"].uv(0, 1), 0, two_sided=True)
    for i in range(4):
        c = top + np.array([rng.uniform(-110, 110), rng.uniform(20, 160), rng.uniform(-110, 110)])
        rr = rng.uniform(140, 190)
        m.blob(c, (rr, rr * 0.75, rr), R["canopy2"], sub=2, noise=0.2, seed=seed * 7 + i, flat_bottom=0.5)
        for j in range(2):
            d = rng.normal(size=3)
            d[1] = 0
            d = d / (np.linalg.norm(d) + 1e-9)
            m.card(c + d * rr * 0.8 - [0, 30, 0], 120, 100, LEAF_BROAD, yaw=rng.uniform(0, 180))
    for k in range(4):
        d = rng.normal(size=3)
        d[1] = 0
        d = d / (np.linalg.norm(d) + 1e-9)
        p = top + d * rng.uniform(100, 170)
        vine(m, p, rng.uniform(200, 360), rng.uniform(0, 180), w=rng.uniform(60, 90))
    return m


def banana(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for k in range(rng.randint(3, 5)):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 50)
        b = np.array([r * math.cos(a), -5, r * math.sin(a)])
        H = rng.uniform(170, 260)
        t = b + np.array([rng.uniform(-25, 25), H, rng.uniform(-25, 25)])
        m.tube(b, t, 16, 11, R["stem"], sides=6)
        for j in range(rng.randint(5, 8)):
            yaw = rng.uniform(0, 360)
            m.card(t - [0, 10, 0], rng.uniform(80, 110), rng.uniform(230, 300), LEAF_BANANA, yaw=yaw,
                   tilt=rng.uniform(30, 70))
    return m


def tree_fern(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    H = rng.uniform(240, 330)
    top = np.array([rng.uniform(-20, 20), H, rng.uniform(-20, 20)])
    m.tube((0, -10, 0), top, 18, 14, R["bark"], sides=6)
    n = 11
    for k in range(n):
        yaw = 360.0 * k / n + rng.uniform(-10, 10)
        m.card(top, rng.uniform(70, 90), rng.uniform(210, 260), LEAF_FERN, yaw=yaw, tilt=rng.uniform(50, 72))
    for k in range(4):
        m.card(top, 60, 150, LEAF_FERN, yaw=rng.uniform(0, 360), tilt=rng.uniform(10, 30))
    return m


def fern(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    n = 9
    for k in range(n):
        yaw = 360.0 * k / n + rng.uniform(-12, 12)
        m.card((0, -4, 0), rng.uniform(55, 70), rng.uniform(120, 160), LEAF_FERN, yaw=yaw, tilt=rng.uniform(45, 68))
    return m


def bush(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for i in range(3):
        c = (rng.uniform(-60, 60), 50, rng.uniform(-60, 60))
        rr = rng.uniform(70, 100)
        m.blob(c, (rr, rr * 0.7, rr), R["canopy"] if i % 2 else R["canopy2"], sub=2, noise=0.15, seed=seed * 5 + i,
               flat_bottom=0.5)
    for j in range(8):
        a = rng.uniform(0, 360)
        m.card((rng.uniform(-50, 50), 20, rng.uniform(-50, 50)), 110, 110, LEAF_BROAD, yaw=a, tilt=rng.uniform(-30, 30))
    return m


PROPS = {
    "TigreTemple": temple,
    "TigreStatue": tiger_statue,
    "TigreColonne": lambda: column(1),
    "TigreColonneB": lambda: column(2, broken=True),
    "TigrePorte": gate,
    "TigreSanctuaire": shrine,
    "TigreCascade": waterfall,
    "TigreBassin": pool,
    "TigreRocher": lambda: rock(6),
    "TigreRocherG": lambda: rock(7, big=True),
    # couche d'arbres
    "TigreArbre": lambda: jungle_tree(11),
    "TigreArbreB": lambda: jungle_tree(12, H=(650, 800), crowns=4, reg=R["canopy2"], vines=4),
    "TigreFiguier": lambda: round_tree(13),
    "TigreBananier": lambda: banana(14),
    "TigreFougereArb": lambda: tree_fern(15),
    "TigreFougere": lambda: fern(16),
    "TigreBuisson": lambda: bush(17),
}

# maillages de la couche d'arbres (dessinés des centaines de fois) : détail réduit, voir meshkit.low_detail
FOREST = {"TigreArbre", "TigreArbreB", "TigreFiguier", "TigreBananier", "TigreFougereArb", "TigreFougere", "TigreRocher", "TigreRocherG", "TigreBuisson"}

_MESHES = {}


def mesh(name):
    if name not in _MESHES:
        _MESHES[name] = K.build_prop(PROPS, name, FOREST)
    return _MESHES[name]


def main():
    rng = np.random.RandomState(13)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(MESH_DIR, exist_ok=True)
    make_atlas(rng).save(os.path.join(TEX_DIR, ATLAS))
    make_leaves(rng).save(os.path.join(TEX_DIR, LEAVES))
    obj_dir = sys.argv[1] if len(sys.argv) > 1 else None
    for name in PROPS:
        m = mesh(name)
        K.write_3da(m, os.path.join(MESH_DIR, name + ".3DA"), [ATLAS, LEAVES], name[:31])
        lo, hi = m.bbox()
        print("%-16s %5d faces  %s .. %s" % (name, m.F, np.round(lo).astype(int), np.round(hi).astype(int)))
        if obj_dir:
            os.makedirs(obj_dir, exist_ok=True)
            K.write_obj(m, os.path.join(obj_dir, name + ".obj"), TEX_DIR, [ATLAS, LEAVES])


if __name__ == "__main__":
    main()
