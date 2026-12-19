"""Décors neufs du stade du Pingouin (2026-12-17) : banquise au bord de la mer polaire.

    py mods\\art\\maps\\penguin_props.py [dossier d'aperçus .obj]

Écrit dans mods\\data\\Data : Textures\\PingouinDecor.png (atlas opaque 512², 4x4 cases), Meshes\\Objects\\Pingouin*.3DA.
Repère des objets : Y en haut, la face « avant » regarde -x (vers la caméra quand yaw = 0).
La mer est un objet (PingouinMer) : le terrain des Ours est à 6,3 au-dessus du fond, trop bas pour l'eau du moteur.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meshkit as K  # noqa: E402
from tiger_props import _noise  # noqa: E402

ROOT = K.ROOT
DATA = os.path.join(ROOT, "mods", "data", "Data")
TEX_DIR = os.path.join(DATA, "Textures")
MESH_DIR = os.path.join(DATA, "Meshes", "Objects")
ATLAS = "PingouinDecor.png"
A = 512
CELL = 128
MARGIN = 8

# mer : deux rectangles en coordonnées de la map (objet posé en (0, SEA_Y, 0)) ; le terrain y est soit le fond (0),
# soit la banquise, plus haute que SEA_Y. Valeurs liées au terrain des Ours (xmax 9112, zmax 10408).
SEA_Y = 40.0
SEA_X = 9112.0 + 1400.0
SEA_Z = 10408.0 + 2100.0
SEA_FAR = 21000.0
SEA_TILE = 600.0
SEA_RGB = (40, 82, 120)

CELLS = {
    "ice": (0, 0), "icedark": (1, 0), "snow": (2, 0), "rock": (3, 0),
    "black": (0, 1), "white": (1, 1), "orange": (2, 1), "yellow": (3, 1),
    "red": (0, 2), "paint": (1, 2), "light": (2, 2), "metal": (3, 2),
    "hut": (0, 3), "sea": (1, 3), "wood": (2, 3), "glass": (3, 3),
}


def region(name, mat=0):
    c, r = CELLS[name]
    m = MARGIN / A
    return K.Region(mat, c * CELL / A + m, r * CELL / A + m, (c + 1) * CELL / A - m, (r + 1) * CELL / A - m)


R = {k: region(k) for k in CELLS}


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

    fill("ice", (178, 222, 240), 0.12, 20)
    cr = np.abs(np.sin((xx * 3 + yy * 5 + _noise(rng, S, 30) * 2) * math.pi * 2)) < 0.04
    img[cell("ice")][cr] = np.array([235, 248, 255]) / 255
    fill("icedark", (96, 160, 200), 0.15, 16)
    fill("snow", (244, 248, 252), 0.04, 12)
    fill("rock", (78, 78, 84), 0.3, 10)
    fill("black", (30, 32, 40), 0.06)
    fill("white", (246, 246, 242), 0.03)
    fill("orange", (240, 128, 30), 0.05)
    fill("yellow", (250, 206, 60), 0.05)
    fill("red", (196, 36, 32), 0.05)
    fill("paint", (238, 236, 230), 0.04)
    fill("light", (255, 236, 150), 0.02)
    fill("metal", (140, 146, 152), 0.1)
    fill("hut", (232, 112, 32), 0.06)
    img[cell("hut")] *= (0.88 + 0.12 * (np.abs(np.sin(xx * math.pi * 8)) > 0.15))[:, :, None]
    fill("sea", SEA_RGB, 0.1, 30)
    rip = np.sin((xx * 6 + _noise(rng, S, 30) * 2.5) * math.pi * 2) * np.sin((yy * 4 + _noise(rng, S, 30) * 2) * math.pi * 2)
    img[cell("sea")] *= (1 + 0.22 * (rip > 0.7))[:, :, None]
    fill("wood", (120, 86, 54), 0.1)
    fill("glass", (60, 90, 110), 0.05)
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- formes

def sea():
    """Plan d'eau en coordonnées de la map : x >= SEA_X (toute la longueur) et z >= SEA_Z (toute la largeur)."""
    m = K.Mesh()
    t = SEA_TILE
    lo = -6000.0

    def tiles(x0, x1, z0, z1):
        xs = np.arange(x0, x1, t)
        zs = np.arange(z0, z1, t)
        for x in xs:
            for z in zs:
                a, b = np.array([x, 0, z]), np.array([x, 0, z + t])
                c, d = np.array([x + t, 0, z + t]), np.array([x + t, 0, z])
                m.quad(a, b, c, d, R["sea"])
    tiles(SEA_X, SEA_FAR, lo, SEA_FAR)
    tiles(lo, SEA_X, SEA_Z, SEA_FAR)
    return m


def penguin(pose=0, ice=False):
    """Manchot empereur (~150 de haut) regardant -x ; ice = sculpture de glace (une seule matière)."""
    m = K.Mesh()
    B = R["ice"] if ice else R["black"]
    W = R["ice"] if ice else R["white"]
    O = R["ice"] if ice else R["orange"]
    Y = R["ice"] if ice else R["yellow"]
    pi = math.pi
    m.blob((4, 62, 0), (34, 60, 32), B, sub=2, noise=0.02, seed=1, flat_bottom=0.9, seam=pi)
    m.blob((-12, 56, 0), (24, 50, 25), W, sub=2, noise=0.0, flat_bottom=0.9, seam=pi)
    m.blob((0, 128, 0), (22, 22, 21), B, sub=2, noise=0.0, flat_bottom=None, seam=pi)
    for s in (-1, 1):
        m.blob((-6, 114, s * 16), (10, 12, 6), Y, sub=1, noise=0.0, flat_bottom=None, seam=pi)
        m.blob((-16, 134, s * 9), (3, 4, 3), W, sub=1, noise=0.0, flat_bottom=None, seam=pi)
        m.blob((-14, 2, s * 12), (14, 3, 8), O, sub=1, noise=0.0, flat_bottom=0.9, seam=pi)
        if pose == 0:  # ailes le long du corps
            m.blob((4, 64, s * 32), (16, 42, 5), B, sub=1, noise=0.0, flat_bottom=None, seam=pi)
        else:  # ailes écartées
            w = K.Mesh()
            w.blob((0, -30, 0), (14, 36, 5), B, sub=1, noise=0.0, flat_bottom=None, seam=pi)
            a = math.radians(40) * s

            def xf(p, isn, a=a, s=s):
                p = np.asarray(p, float)
                y, z = p[1] * math.cos(a) - p[2] * math.sin(a), p[1] * math.sin(a) + p[2] * math.cos(a)
                return np.array([p[0], y, z]) if isn else np.array([p[0] + 4, y + 96, z + s * 30])
            m.extend(w, xf)
    m.tube((-18, 126, 0), (-44, 122, 0), 7, 1, O, sides=6)
    return m


def penguin_statue():
    """Grand manchot de glace sur un socle de neige tassée."""
    m = K.Mesh()
    m.tube((0, 0, 0), (0, 70, 0), 110, 95, R["snow"], sides=8, smooth=False)
    m.extend(penguin(pose=1, ice=True), lambda p, isn: p if isn else np.asarray(p) * 2.2 + np.array([0, 70, 0]))
    return m


def iceberg(seed, tall=True):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    if tall:
        m.blob((0, 120, 0), (520, 760, 430), R["ice"], sub=2, noise=0.32, seed=seed, flat_bottom=0.2)
        m.blob((rng.uniform(-200, 200), 600, rng.uniform(-100, 100)), (260, 420, 220), R["ice"], sub=2, noise=0.35,
               seed=seed + 1, flat_bottom=0.5)
        m.blob((0, 30, 0), (620, 120, 520), R["icedark"], sub=2, noise=0.2, seed=seed + 2, flat_bottom=0.3)
    else:  # iceberg tabulaire
        m.tube((0, -20, 0), (0, 230, 0), 760, 700, R["ice"], sides=9, smooth=False, top_reg=R["snow"],
               phase=rng.uniform(0, 1))
        m.blob((rng.uniform(-200, 200), 230, rng.uniform(-200, 200)), (300, 70, 260), R["snow"], sub=2, noise=0.2,
               seed=seed, flat_bottom=0.6)
    return m


def floe(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    m.tube((0, -10, 0), (0, 58, 0), rng.uniform(180, 260), rng.uniform(170, 240), R["ice"], sides=7, smooth=False,
           top_reg=R["snow"], phase=rng.uniform(0, 1))
    return m


def ice_blocks(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for k in range(4):
        s = rng.uniform(60, 130)
        m.box((rng.uniform(-90, 90), rng.uniform(-10, 0), rng.uniform(-90, 90)), (s, s * rng.uniform(0.7, 1.3), s),
              R["ice"], top=R["snow"], yaw=rng.uniform(0, 90))
    return m


def rock(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    r = rng.uniform(110, 170)
    m.blob((0, 0, 0), (r, r * 0.7, r * 0.85), R["rock"], sub=2, noise=0.32, seed=seed, flat_bottom=0.15)
    m.blob((10, r * 0.5, 0), (r * 0.7, r * 0.25, r * 0.6), R["snow"], sub=2, noise=0.2, seed=seed + 1, flat_bottom=0.5)
    return m


def drift(seed):
    m = K.Mesh()
    rng = np.random.RandomState(seed)
    m.blob((0, 0, 0), (rng.uniform(160, 240), 55, rng.uniform(90, 140)), R["snow"], sub=2, noise=0.15, seed=seed,
           flat_bottom=0.1)
    return m


def seracs(seed):
    rng = np.random.RandomState(seed)
    m = K.Mesh()
    for k in range(5):
        x, z = rng.uniform(-90, 90), rng.uniform(-90, 90)
        h = rng.uniform(140, 320)
        m.tube((x, -10, z), (x + rng.uniform(-20, 20), h, z + rng.uniform(-20, 20)), rng.uniform(30, 55), 0,
               R["ice"], sides=5, smooth=False, phase=rng.uniform(0, 1))
    return m


def lighthouse():
    m = K.Mesh()
    m.blob((0, 0, 0), (360, 160, 320), R["rock"], sub=2, noise=0.3, seed=3, flat_bottom=0.2)
    m.blob((0, 110, 0), (250, 50, 230), R["snow"], sub=2, noise=0.2, seed=4, flat_bottom=0.5)
    y = 120.0
    m.tube((0, y - 20, 0), (0, y + 40, 0), 130, 125, R["paint"], sides=12)
    y += 40
    r = 92.0
    for k in range(6):
        h = 100.0
        m.tube((0, y, 0), (0, y + h, 0), r, r - 5, R["red"] if k % 2 == 0 else R["paint"], sides=14, cap_top=False)
        y += h
        r -= 5
    m.tube((0, y, 0), (0, y + 14, 0), r + 34, r + 34, R["black"], sides=14)
    y += 14
    m.tube((0, y, 0), (0, y + 70, 0), r - 8, r - 8, R["light"], sides=10, cap_top=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.tube((math.cos(a) * (r - 6), y, math.sin(a) * (r - 6)), (math.cos(a) * (r - 6), y + 70, math.sin(a) * (r - 6)),
               5, 5, R["black"], sides=4)
    y += 70
    m.tube((0, y, 0), (0, y + 70, 0), r + 6, 0, R["red"], sides=12)
    m.tube((0, y + 70, 0), (0, y + 100, 0), 4, 4, R["black"], sides=4)
    return m


def station():
    """Base polaire : deux modules orange, dôme radar, mât d'antenne, citernes, drapeau."""
    m = K.Mesh()

    def module(cx, cz, L, W, H):
        m.box((cx, 0, cz), (W, 30, L), R["metal"])
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.tube((cx + sx * (W / 2 - 10), -20, cz + sz * (L / 2 - 10)), (cx + sx * (W / 2 - 10), 30, cz + sz * (L / 2 - 10)),
                       8, 8, R["metal"], sides=5)
        m.box((cx, 30, cz), (W, H, L), R["hut"], top=R["hut"])
        # toit arrondi
        n = 6
        for k in range(n):
            a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
            p0 = np.array([cx + math.cos(a0) * W / 2, 30 + H + math.sin(a0) * W * 0.25, 0])
            p1 = np.array([cx + math.cos(a1) * W / 2, 30 + H + math.sin(a1) * W * 0.25, 0])
            m.quad(p0 + [0, 0, cz + L / 2], p0 + [0, 0, cz - L / 2], p1 + [0, 0, cz - L / 2], p1 + [0, 0, cz + L / 2],
                   R["paint"])
        for k in range(3):  # fenêtres côté -x
            zz = cz - L / 2 + L * (k + 1) / 4
            m.box((cx - W / 2 - 2, 30 + H * 0.45, zz), (6, H * 0.3, 50), R["glass"], bottom=False)
        m.box((cx - W / 2 - 2, 30, cz - L / 2 + 40), (6, H * 0.75, 48), R["paint"], bottom=False)
    module(0, 0, 480, 200, 150)
    module(260, -330, 320, 180, 130)
    # dôme radar sur pieds
    for k in range(4):
        a = math.pi / 2 * k + 0.4
        m.tube((260 + math.cos(a) * 60, 0, 360 + math.sin(a) * 60), (260 + math.cos(a) * 40, 150, 360 + math.sin(a) * 40),
               9, 9, R["metal"], sides=5)
    m.blob((260, 230, 360), (110, 105, 110), R["paint"], sub=2, noise=0.0, flat_bottom=0.75)
    # mât d'antenne rouge et blanc
    for k in range(6):
        m.tube((-60, 230 + k * 70, 300), (-60, 230 + (k + 1) * 70, 300), 7, 6, R["red"] if k % 2 == 0 else R["paint"],
               sides=5, cap_top=False)
    m.box((-60, 0, 300), (40, 230, 40), R["metal"])
    # citernes couchées
    for k in range(2):
        z = -560 - k * 110
        m.tube((-60, 60, z), (160, 60, z), 48, 48, R["paint"], sides=10, cap_bottom=True)
        m.box((50, 0, z), (200, 14, 70), R["metal"])
    # drapeau
    m.tube((-200, 0, -120), (-200, 360, -120), 5, 4, R["metal"], sides=5)
    m.quad(np.array([-200, 300, -120]), np.array([-200, 300, -10]), np.array([-200, 356, -10]),
           np.array([-200, 356, -120]), R["red"], two_sided=True)
    return m


def ship():
    """Brise-glace rouge, proue vers -z."""
    m = K.Mesh()
    L, W, H = 1400.0, 280.0, 170.0
    # coque : sections le long de z, proue effilée
    sec = [(-L / 2, 0.05), (-L / 2 + 220, 0.75), (-L / 2 + 420, 1.0), (L / 2 - 120, 1.0), (L / 2, 0.85)]
    for (z0, w0), (z1, w1) in zip(sec, sec[1:]):
        for s in (-1, 1):
            a = np.array([s * W / 2 * w0, -40, z0])
            b = np.array([s * W / 2 * w1, -40, z1])
            c = np.array([s * W / 2 * w1, H, z1])
            d = np.array([s * W / 2 * w0, H, z0])
            if s > 0:
                m.quad(a, b, c, d, R["red"], two_sided=True)
            else:
                m.quad(b, a, d, c, R["red"], two_sided=True)
        m.quad(np.array([-W / 2 * w0, H, z0]), np.array([-W / 2 * w1, H, z1]), np.array([W / 2 * w1, H, z1]),
               np.array([W / 2 * w0, H, z0]), R["metal"], two_sided=True)
    m.quad(np.array([-W / 2 * 0.85, -40, L / 2]), np.array([W / 2 * 0.85, -40, L / 2]), np.array([W / 2 * 0.85, H, L / 2]),
           np.array([-W / 2 * 0.85, H, L / 2]), R["red"], two_sided=True)
    # superstructure blanche, passerelle vitrée, cheminée jaune à bande noire, mât
    m.box((0, H, 200), (220, 130, 360), R["paint"])
    m.box((0, H + 130, 150), (250, 90, 200), R["paint"])
    m.box((0, H + 175, 50), (256, 34, 6), R["glass"], bottom=False)
    m.tube((0, H + 130, 360), (0, H + 300, 360), 46, 42, R["yellow"], sides=10)
    m.tube((0, H + 260, 360), (0, H + 300, 360), 47, 43, R["black"], sides=10)
    m.tube((0, H, -330), (0, H + 330, -330), 8, 6, R["metal"], sides=5)
    m.box((0, H, -470), (120, 40, 120), R["metal"])
    return m


def arch():
    """Arche de glace : demi-anneau de blocs, piliers de glace (porte face à -x, pieds en z = ±r)."""
    m = K.Mesh()
    r = 330.0
    n = 12
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        p0 = np.array([0, r * math.sin(a0) * 1.25, -r * math.cos(a0)])
        p1 = np.array([0, r * math.sin(a1) * 1.25, -r * math.cos(a1)])
        rr = 70 - 25 * math.sin((a0 + a1) / 2)
        m.tube(p0, p1, rr, rr, R["ice"], sides=7, smooth=False)
        if k % 3 == 1:
            m.blob((p0 + p1) / 2 + [0, rr * 0.6, 0], (rr * 1.1, rr * 0.5, rr * 1.1), R["snow"], sub=1, noise=0.2,
                   seed=k, flat_bottom=0.5)
    for s in (-1, 1):
        m.blob((0, 0, s * r), (120, 90, 120), R["snow"], sub=2, noise=0.2, seed=20 + s, flat_bottom=0.2)
    return m


def beacon():
    """Balise : piquet rouge et blanc, fanion."""
    m = K.Mesh()
    for k in range(5):
        m.tube((0, k * 50, 0), (0, (k + 1) * 50, 0), 7, 7, R["red"] if k % 2 == 0 else R["paint"], sides=6, cap_top=False)
    m.quad(np.array([0, 200, 0]), np.array([0, 200, 80]), np.array([0, 250, 40]), np.array([0, 250, 0]), R["orange"],
           two_sided=True)
    m.blob((0, 0, 0), (40, 18, 40), R["snow"], sub=1, noise=0.2, flat_bottom=0.2)
    return m


PROPS = {
    "PingouinMer": sea,
    "PingouinPhare": lighthouse,
    "PingouinStation": station,
    "PingouinBateau": ship,
    "PingouinArche": arch,
    "PingouinStatue": penguin_statue,
    "PingouinBalise": beacon,
    # couche de végétation
    "PingouinIceberg": lambda: iceberg(1, True),
    "PingouinIcebergB": lambda: iceberg(2, False),
    "PingouinFloe": lambda: floe(3),
    "PingouinGlacons": lambda: ice_blocks(4),
    "PingouinRocher": lambda: rock(5),
    "PingouinCongere": lambda: drift(6),
    "PingouinManchot": lambda: penguin(0),
    "PingouinManchotB": lambda: penguin(1),
    "PingouinSeracs": lambda: seracs(7),
}

# maillages de la couche d'arbres (dessinés des centaines de fois) : détail réduit, voir meshkit.low_detail
FOREST = {"PingouinIceberg", "PingouinIcebergB", "PingouinFloe", "PingouinGlacons", "PingouinRocher", "PingouinCongere", "PingouinManchot", "PingouinManchotB", "PingouinSeracs"}

_MESHES = {}


def mesh(name):
    if name not in _MESHES:
        _MESHES[name] = K.build_prop(PROPS, name, FOREST)
    return _MESHES[name]


def main():
    rng = np.random.RandomState(14)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(MESH_DIR, exist_ok=True)
    make_atlas(rng).save(os.path.join(TEX_DIR, ATLAS))
    obj_dir = sys.argv[1] if len(sys.argv) > 1 else None
    for name in PROPS:
        m = mesh(name)
        K.write_3da(m, os.path.join(MESH_DIR, name + ".3DA"), [ATLAS], name[:31])
        lo, hi = m.bbox()
        print("%-16s %5d faces  %s .. %s" % (name, m.F, np.round(lo).astype(int), np.round(hi).astype(int)))
        if obj_dir and name != "PingouinMer":
            os.makedirs(obj_dir, exist_ok=True)
            K.write_obj(m, os.path.join(obj_dir, name + ".obj"), TEX_DIR, [ATLAS])


if __name__ == "__main__":
    main()
