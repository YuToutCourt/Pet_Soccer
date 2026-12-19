"""Décors neufs du stade de l'Éléphant (2026-12-17) : savane, kopje, point d'eau, camp de safari.

    py mods\\art\\maps\\elephant_props.py [dossier d'aperçus .obj]

Écrit dans mods\\data\\Data : Textures\\ElephantDecor.png (atlas opaque 512², 4x4 cases), Textures\\ElephantHerbes.png
(herbes hautes à transparence), Meshes\\Objects\\Elephant*.3DA.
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
from tiger_props import _noise  # noqa: E402

ROOT = K.ROOT
DATA = os.path.join(ROOT, "mods", "data", "Data")
TEX_DIR = os.path.join(DATA, "Textures")
MESH_DIR = os.path.join(DATA, "Meshes", "Objects")
ATLAS = "ElephantDecor.png"
GRASS = "ElephantHerbes.png"
A = 512
CELL = 128
MARGIN = 8
PI = math.pi

CELLS = {
    "granite": (0, 0), "granite2": (1, 0), "baobab": (2, 0), "bark": (3, 0),
    "acacia": (0, 1), "olive": (1, 1), "earth": (2, 1), "termite": (3, 1),
    "thatch": (0, 2), "wall": (1, 2), "log": (2, 2), "elephant": (3, 2),
    "ivory": (0, 3), "water": (1, 3), "mud": (2, 3), "dark": (3, 3),
}


def region(name, mat=0):
    c, r = CELLS[name]
    m = MARGIN / A
    return K.Region(mat, c * CELL / A + m, r * CELL / A + m, (c + 1) * CELL / A - m, (r + 1) * CELL / A - m)


R = {k: region(k) for k in CELLS}
GRASS_R = K.Region(1, 0.01, 0.01, 0.99, 0.99)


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

    fill("granite", (176, 150, 128), 0.3, 10)
    sp = rng.rand(S, S)
    g = img[cell("granite")]
    g[sp > 0.93] *= 0.7
    g[sp < 0.05] *= 1.15
    img[cell("granite")] = np.clip(g, 0, 1)
    fill("granite2", (150, 124, 104), 0.3, 8)
    fill("baobab", (168, 140, 118), 0.12, 16)
    img[cell("baobab")] *= (0.85 + 0.15 * np.abs(np.sin(xx * PI * 7 + _noise(rng, S, 20) * 3)))[:, :, None]
    fill("bark", (96, 74, 56), 0.15)
    img[cell("bark")] *= (0.8 + 0.2 * np.abs(np.sin(xx * PI * 11 + _noise(rng, S, 20) * 4)))[:, :, None]
    fill("acacia", (92, 122, 52), 0.35, 6)
    c = img[cell("acacia")]
    c[rng.rand(S, S) > 0.9] *= 1.3
    c[rng.rand(S, S) < 0.08] *= 0.6
    img[cell("acacia")] = np.clip(c, 0, 1)
    fill("olive", (128, 132, 70), 0.3, 6)
    fill("earth", (178, 102, 58), 0.15, 12)
    fill("termite", (170, 96, 60), 0.25, 8)
    img[cell("termite")] *= (0.85 + 0.15 * np.sin(yy * PI * 10 + _noise(rng, S, 20) * 3))[:, :, None]
    # chaume : brins en diagonale
    fill("thatch", (196, 160, 92), 0.1, 10)
    img[cell("thatch")] *= (0.8 + 0.2 * np.abs(np.sin((xx * 0.4 + yy) * PI * 26 + _noise(rng, S, 10) * 3)))[:, :, None]
    fill("wall", (210, 170, 120), 0.1, 14)
    img[cell("wall")][yy > 0.82] = np.array([150, 82, 50]) / 255  # soubassement ocre
    fill("log", (128, 92, 60), 0.12)
    img[cell("log")] *= (0.8 + 0.2 * np.abs(np.sin(yy * PI * 3)))[:, :, None]
    fill("elephant", (132, 128, 126), 0.14, 10)
    wr = np.abs(np.sin((yy * 18 + _noise(rng, S, 20) * 2) * PI)) < 0.12
    img[cell("elephant")][wr] *= 0.85
    fill("ivory", (240, 232, 210), 0.04)
    fill("water", (70, 112, 104), 0.12, 30)
    rip = np.sin((xx * 8 + _noise(rng, S, 30) * 2.5) * PI * 2) * np.sin((yy * 5 + _noise(rng, S, 30) * 2) * PI * 2)
    img[cell("water")] *= (1 + 0.2 * (rip > 0.75))[:, :, None]
    fill("mud", (104, 78, 56), 0.15, 10)
    fill("dark", (40, 32, 26), 0.05)
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")


def make_grass(rng):
    """256² à transparence : touffe d'herbes hautes dorées, pied en bas."""
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(120):
        x0 = rng.uniform(60, 196)
        h = rng.uniform(120, 250)
        bend = rng.uniform(-60, 60)
        g = rng.uniform(0.8, 1.15)
        col = (int(min(255, 214 * g)), int(min(255, 178 * g)), int(98 * g), 255)
        pts = [(x0 + bend * (t ** 2), 255 - h * t) for t in np.linspace(0, 1, 8)]
        for i in range(len(pts) - 1):
            w = max(1, int(4 * (1 - i / 8)))
            d.line([pts[i], pts[i + 1]], fill=col, width=w)
        if rng.rand() < 0.3:  # épi
            ex, ey = pts[-1]
            d.ellipse([ex - 3, ey - 9, ex + 3, ey + 9], fill=(170, 130, 70, 255))
    return im


# ---------------------------------------------------------------- formes

def baobab(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    H = rng.uniform(420, 500)
    m.tube((0, -10, 0), (0, H * 0.45, 0), 130, 118, R["baobab"], sides=10)
    m.tube((0, H * 0.45, 0), (0, H, 0), 118, 80, R["baobab"], sides=10)
    ends = []
    for k in range(6):
        a = 2 * PI * k / 6 + rng.uniform(-0.3, 0.3)
        L = rng.uniform(150, 240)
        b = np.array([0, H - 20, 0])
        e = b + np.array([L * math.cos(a), rng.uniform(80, 170), L * math.sin(a)])
        m.tube(b, e, 34, 14, R["baobab"], sides=6)
        ends.append(e)
        for j in range(2):
            e2 = e + np.array([rng.uniform(-60, 60), rng.uniform(30, 80), rng.uniform(-60, 60)])
            m.tube(e, e2, 12, 5, R["baobab"], sides=5)
    for i, e in enumerate(ends):
        if i % 2 == 0:
            r = rng.uniform(70, 100)
            m.blob(e + [0, 40, 0], (r, r * 0.5, r), R["olive"], sub=1, noise=0.2, seed=seed * 9 + i, flat_bottom=0.5, seam=PI)
    return m


def acacia(seed, big=True):
    """Acacia en parasol : tronc qui fourche, couronne plate et large."""
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    H = rng.uniform(540, 620) if big else rng.uniform(360, 420)
    s = 1.0 if big else 0.7
    fork = np.array([rng.uniform(-20, 20), H * 0.45, rng.uniform(-20, 20)])
    m.tube((0, -10, 0), fork, 26 * s, 20 * s, R["bark"], sides=7)
    tops = []
    for k in range(3):
        a = 2 * PI * k / 3 + rng.uniform(-0.3, 0.3)
        t = fork + np.array([math.cos(a) * 140 * s, H * 0.55, math.sin(a) * 140 * s])
        m.tube(fork, t, 16 * s, 8 * s, R["bark"], sides=6)
        tops.append(t)
    c = np.mean(tops, axis=0) + [0, 20, 0]
    R0 = rng.uniform(340, 420) * s
    m.blob(c, (R0, 42 * s, R0 * 0.9), R["acacia"], sub=2, noise=0.15, seed=seed, flat_bottom=0.6, seam=PI)
    for k in range(4):
        a = rng.uniform(0, 2 * PI)
        r = rng.uniform(0.3, 0.7) * R0
        rr = rng.uniform(110, 170) * s
        m.blob(c + [math.cos(a) * r, 30 * s, math.sin(a) * r], (rr, 30 * s, rr), R["acacia"], sub=1, noise=0.2,
               seed=seed * 3 + k, flat_bottom=0.6, seam=PI)
    return m


def termite(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    m.tube((0, -10, 0), (0, 260, 0), 90, 18, R["termite"], sides=9)
    for k in range(4):
        a = rng.uniform(0, 2 * PI)
        x, z = math.cos(a) * 55, math.sin(a) * 55
        h = rng.uniform(110, 200)
        m.tube((x, -10, z), (x * 1.2, h, z * 1.2), 40, 8, R["termite"], sides=7)
    m.blob((0, 0, 0), (110, 40, 110), R["termite"], sub=1, noise=0.2, seed=seed, flat_bottom=0.2, seam=PI)
    return m


def grass(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for k in range(5):
        yaw = 180.0 * k / 5 + rng.uniform(-15, 15)
        m.card((rng.uniform(-30, 30), -5, rng.uniform(-30, 30)), rng.uniform(150, 200), rng.uniform(110, 150), GRASS_R,
               yaw=yaw, tilt=rng.uniform(-10, 10))
    return m


def bush(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for i in range(4):
        c = (rng.uniform(-60, 60), 35, rng.uniform(-60, 60))
        r = rng.uniform(50, 80)
        m.blob(c, (r, r * 0.65, r), R["olive"], sub=2, noise=0.25, seed=seed * 5 + i, flat_bottom=0.5, seam=PI)
    return m


def boulders(seed, n=3, size=1.0):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for k in range(n):
        r = rng.uniform(70, 130) * size
        m.blob((rng.uniform(-110, 110) * size, r * 0.35, rng.uniform(-110, 110) * size), (r * 1.2, r * 0.85, r),
               R["granite"] if k % 2 == 0 else R["granite2"], sub=2, noise=0.08, seed=seed + k, flat_bottom=0.4, seam=PI)
    return m


def kopje():
    """Kopje : amas de gros blocs de granit arrondis, en équilibre, quelques arbustes dans les failles."""
    rng = np.random.RandomState(71)
    m = K.Mesh()
    blocks = [((0, 120, 0), (520, 260, 430)), ((-180, 330, 80), (300, 200, 260)), ((150, 380, -60), (280, 220, 240)),
              ((-40, 560, 20), (200, 140, 180)), ((40, 700, 30), (120, 90, 110)), ((-420, 70, -280), (260, 160, 220)),
              ((380, 60, 300), (240, 150, 200)), ((300, 90, -380), (220, 160, 200))]
    for i, (c, r) in enumerate(blocks):
        m.blob(c, r, R["granite"] if i % 3 else R["granite2"], sub=2, noise=0.07, seed=i, flat_bottom=0.5, seam=PI)
    for k in range(6):
        a = rng.uniform(0, 2 * PI)
        rr = rng.uniform(40, 70)
        m.blob((math.cos(a) * 300, rng.uniform(150, 400), math.sin(a) * 250), (rr, rr * 0.7, rr), R["olive"], sub=1,
               noise=0.25, seed=40 + k, flat_bottom=0.5, seam=PI)
    return m


def waterhole(rx=520.0, rz=640.0):
    m = K.Mesh()
    n = 32
    c = np.array([0.0, 0, 0])
    W = R["water"]
    for k in range(n):
        a0, a1 = 2 * PI * k / n, 2 * PI * (k + 1) / n
        w0 = 1 + 0.12 * math.sin(3 * a0) + 0.06 * math.cos(5 * a0)
        w1 = 1 + 0.12 * math.sin(3 * a1) + 0.06 * math.cos(5 * a1)
        p0 = np.array([rx * w0 * math.cos(a0), 0, rz * w0 * math.sin(a0)])
        p1 = np.array([rx * w1 * math.cos(a1), 0, rz * w1 * math.sin(a1)])
        m.tri(c, p1, p0, W.uv(0.5, 0.5), W.uv(0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1)),
              W.uv(0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)), 0)
    return m


def elephant_statue():
    """Éléphant de pierre, trompe levée, regard vers -x, sur un socle."""
    m = K.Mesh()
    E, I = R["elephant"], R["ivory"]
    m.box((0, 0, 0), (420, 80, 220), R["granite2"], top=R["granite"])
    y0 = 80.0
    m.blob((30, y0 + 190, 0), (150, 105, 100), E, sub=2, noise=0.03, seed=1, flat_bottom=None, seam=PI)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x = 30 + sx * 85
            m.tube((x, y0, sz * 55), (x, y0 + 170, sz * 55), 34, 38, E, sides=8)
            m.blob((x, y0 + 4, sz * 55), (37, 10, 37), I, sub=1, noise=0, flat_bottom=0.9, seam=PI)
    hx, hy = -120.0, y0 + 250
    m.blob((hx, hy, 0), (75, 78, 70), E, sub=2, noise=0.02, seed=2, flat_bottom=None, seam=PI)
    for s in (-1, 1):  # oreilles
        m.blob((hx + 40, hy + 5, s * 85), (22, 80, 62), E, sub=2, noise=0.05, seed=3, flat_bottom=None, seam=PI)
        m.blob((hx - 50, hy + 15, s * 30), (8, 9, 8), R["dark"], sub=1, noise=0, flat_bottom=None, seam=PI)
        # défenses
        m.tube((hx - 50, hy - 40, s * 32), (hx - 120, hy - 20, s * 44), 10, 2, I, sides=6)
    # trompe levée
    pts = [(hx - 62, hy - 20, 0), (hx - 105, hy - 60, 0), (hx - 140, hy - 40, 0), (hx - 160, hy + 20, 0),
           (hx - 150, hy + 90, 0)]
    r = 26.0
    for a, b in zip(pts, pts[1:]):
        m.tube(a, b, r, r - 4, E, sides=8)
        r -= 4
    m.tube((130, y0 + 210, 0), (175, y0 + 90, 0), 8, 5, E, sides=5)
    return m


def gate():
    """Portique du camp de safari : deux tours de rondins à toit de chaume, poutre et enseigne."""
    m = K.Mesh()
    half = 330.0
    for s in (-1, 1):
        z = s * half
        for dx in (-45, 45):
            for dz in (-45, 45):
                m.tube((dx, -10, z + dz), (dx, 470, z + dz), 16, 14, R["log"], sides=6)
        for y in (120, 300):
            m.box((0, y, z), (120, 16, 120), R["log"])
        m.tube((0, 470, z), (0, 600, z), 110, 0, R["thatch"], sides=10, smooth=False)
    for y in (420, 470):
        m.tube((0, y, -half - 70), (0, y, half + 70), 18, 18, R["log"], sides=6, cap_bottom=True)
    m.box((-14, 360, 0), (12, 90, 360), R["log"])
    m.box((-22, 375, 0), (6, 60, 320), R["thatch"])
    # cornes d'ivoire croisées au milieu
    for s in (-1, 1):
        m.tube((-20, 490, s * 120), (-24, 600, s * 20), 14, 3, R["ivory"], sides=6)
    return m


def hut():
    """Case ronde (rondavelle) : mur ocre, toit de chaume conique, porte vers -x."""
    m = K.Mesh()
    m.tube((0, -10, 0), (0, 200, 0), 210, 210, R["wall"], sides=14, cap_top=False)
    m.tube((0, 190, 0), (0, 470, 0), 270, 0, R["thatch"], sides=14)
    m.box((-212, 0, 0), (8, 140, 80), R["dark"], bottom=False)
    return m


def tower():
    """Tour de guet en rondins : quatre pieux, plateforme, garde-corps, toit de chaume, échelle vers -x."""
    m = K.Mesh()
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.tube((sx * 110, -10, sz * 110), (sx * 90, 560, sz * 90), 16, 13, R["log"], sides=6)
    m.box((0, 400, 0), (260, 18, 260), R["log"])
    for s in (-1, 1):
        m.box((0, 418, s * 125), (250, 60, 10), R["log"])
        m.box((s * 125, 418, 0), (10, 60, 250), R["log"])
    m.tube((0, 560, 0), (0, 700, 0), 200, 0, R["thatch"], sides=8, smooth=False)
    for s in (-1, 1):
        m.tube((-240, -10, s * 40), (-130, 400, s * 40), 7, 7, R["log"], sides=5)
    for k in range(8):
        y = 30 + k * 48
        x = -240 + (y + 10) / 410 * 110
        m.tube((x, y, -40), (x, y, 40), 5, 5, R["log"], sides=4)
    return m


PROPS = {
    "ElephantKopje": kopje,
    "ElephantMare": waterhole,
    "ElephantStatue": elephant_statue,
    "ElephantPorte": gate,
    "ElephantCase": hut,
    "ElephantTour": tower,
    # couche de végétation
    "ElephantBaobab": lambda: baobab(1),
    "ElephantAcacia": lambda: acacia(2),
    "ElephantAcaciaB": lambda: acacia(3, big=False),
    "ElephantTermitiere": lambda: termite(4),
    "ElephantHerbe": lambda: grass(5),
    "ElephantBuisson": lambda: bush(6),
    "ElephantRochers": lambda: boulders(7),
}

# maillages de la couche d'arbres (dessinés des centaines de fois) : détail réduit, voir meshkit.low_detail
FOREST = {"ElephantBaobab", "ElephantAcacia", "ElephantAcaciaB", "ElephantTermitiere", "ElephantHerbe", "ElephantBuisson", "ElephantRochers"}

_MESHES = {}


def mesh(name):
    if name not in _MESHES:
        _MESHES[name] = K.build_prop(PROPS, name, FOREST)
    return _MESHES[name]


def main():
    rng = np.random.RandomState(15)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(MESH_DIR, exist_ok=True)
    make_atlas(rng).save(os.path.join(TEX_DIR, ATLAS))
    make_grass(rng).save(os.path.join(TEX_DIR, GRASS))
    obj_dir = sys.argv[1] if len(sys.argv) > 1 else None
    for name in PROPS:
        m = mesh(name)
        K.write_3da(m, os.path.join(MESH_DIR, name + ".3DA"), [ATLAS, GRASS], name[:31])
        lo, hi = m.bbox()
        print("%-18s %5d faces  %s .. %s" % (name, m.F, np.round(lo).astype(int), np.round(hi).astype(int)))
        if obj_dir:
            os.makedirs(obj_dir, exist_ok=True)
            K.write_obj(m, os.path.join(obj_dir, name + ".obj"), TEX_DIR, [ATLAS, GRASS])


if __name__ == "__main__":
    main()
