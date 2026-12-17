"""Stade du Panda, refait le 2026-12-17 : jardin de montagne chinois.

Part de la map des Grenouilles (Zaby) pour garder le terrain, les buts et les points de départ, mais tout le reste est
neuf : relief (collines en terrasses, étang à carpes, plateau de la pagode), forêt (bambous, cerisiers, pins, azalées),
objets (pagode, portique, kiosque, pont, lanternes, rochers : panda_props.py), sol repeint.

Repère : la caméra est côté x petits et regarde vers x croissants ; la longueur du terrain est le long de z.
Le décor qu'on voit pendant le jeu est la bande derrière la touche du fond (x > xmax) et, près des buts,
derrière les lignes de but (z < zmin, z > zmax). Rien de haut côté caméra.
"""
import math
import os

import numpy as np
from PIL import Image

import paint_stadiums as P
import panda_props as PP

TERRAIN = 15000.0
HSCALE = 1500.0    # échelle du relief (Zaby : 750) : collines plus hautes
WATER = 280.0      # niveau de l'eau de Zaby (inchangé)
FIELD_H = 98 / 255 * 750.0  # hauteur du terrain de Zaby (288,2), gardée exactement (49 / 255 × 1500)
GROUND = 300.0


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def terrace(t, steps=3, edge=0.35):
    """0..1 -> 0..1 en marches : paliers plats, ressauts courts."""
    t = np.clip(t, 0, 1) * steps
    k = np.floor(t)
    f = t - k
    rise = smooth((f - (1 - edge)) / edge)
    return np.clip((k + rise) / steps, 0, 1)


class Layout:
    """Positions clés, en fonction du rectangle du terrain."""

    def __init__(self, rect):
        xmin, xmax, zmin, zmax = rect
        self.rect = rect
        L = zmax - zmin
        self.zc = (zmin + zmax) / 2
        self.L = L
        # étang (allongé vers le fond), côté zmin ; pont rouge en travers (le long de z, vu de profil)
        self.pond = (xmax + 1500.0, zmin + 0.24 * L, 820.0, 430.0)
        # portique face au terrain, au milieu ; allée de pas japonais jusqu'à la pagode
        self.gate = (xmax + 1000.0, self.zc + 0.06 * L)
        self.pagoda = (xmax + 3150.0, self.zc + 0.10 * L)
        self.pavilion = (xmax + 1550.0, zmin + 0.84 * L)
        self.gravel = (xmax + 230.0, xmax + 680.0)  # bande de gravier ratissé le long de la touche du fond

    def pond_e(self, X, Z):
        cx, cz, rx, rz = self.pond
        return np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)

    def path_d(self, X, Z):
        """Distance à l'allée portique -> pagode (segment)."""
        ax, az = self.gate
        bx, bz = self.pagoda
        vx, vz = bx - ax, bz - az
        t = np.clip(((X - ax) * vx + (Z - az) * vz) / (vx * vx + vz * vz), 0, 1)
        return np.hypot(X - (ax + t * vx), Z - (az + t * vz))


def design_heights(rect, rng):
    """Relief 129² en unités du jeu (pixel (i, j) <-> (z, x) = (i, j) / 128 × 15000)."""
    xmin, xmax, zmin, zmax = rect
    lay = Layout(rect)
    n = 129
    c = np.arange(n) / (n - 1) * TERRAIN
    X, Z = np.meshgrid(c, c)
    nz = P.noise(n, 4, rng)
    nx = P.noise(n, 3, rng)
    H = GROUND + 18 * (P.noise(n, 6, rng) - 0.5)
    # collines du fond, en terrasses ; le pied ondule le long de z
    start = xmax + 1750 + 600 * (nz - 0.5)
    t = (X - start) / 3000
    H = np.maximum(H, GROUND + 1050 * terrace(t, 3) + 60 * (nx - 0.5) * smooth(t * 4))
    # collines derrière les buts
    dz = np.maximum(zmin - Z, Z - zmax)
    g = (dz - 1500 - 500 * (nx - 0.5)) / 3200
    H = np.maximum(H, GROUND + 900 * terrace(g, 3) * smooth((X - (xmin - 1500)) / 1500))
    # côté caméra : douces ondulations seulement
    cam = smooth((xmin - 1800 - X) / 2500)
    H = np.maximum(H, GROUND + 160 * cam * nz)
    # plateau de la pagode : palier aplani
    px, pz = lay.pagoda
    dp = np.hypot(X - px, Z - pz)
    plateau = float(np.interp(0, [0], [0]))  # noqa: F841
    level = GROUND + 1050 * float(terrace(np.array((px - (xmax + 1750)) / 3000), 3))
    level = max(level, GROUND + 350)
    w = smooth((900 - dp) / 400)
    H = H * (1 - w) + level * w
    # kiosque : petit tertre
    kx, kz = lay.pavilion
    dk = np.hypot(X - kx, Z - kz)
    H = np.maximum(H, GROUND + 60 * smooth((650 - dk) / 300))
    # étang : cuvette sous le niveau de l'eau
    e = lay.pond_e(X, Z)
    H = np.where(e < 1.6, np.minimum(H, GROUND - (GROUND - 190) * smooth((1.25 - e) / 0.5)), H)
    # terrain et sa marge : hauteur exacte d'origine, raccord doux
    fd = np.hypot(np.maximum(np.maximum(xmin - X, X - xmax), 0), np.maximum(np.maximum(zmin - Z, Z - zmax), 0))
    wf = smooth((fd - 300) / 500)
    H = FIELD_H * (1 - wf) + H * wf
    return H


def quantize(H):
    px = np.clip(np.round(H / HSCALE * 255), 0, 255)
    return px, px / 255 * HSCALE


# ---------------------------------------------------------------- placement

def poisson(rng, count, spacing, accept, bounds, existing=None, tries=40):
    """Points espacés d'au moins spacing, acceptés par accept(x, z) -> probabilité."""
    x0, x1, z0, z1 = bounds
    pts = list(existing or [])
    out = []
    cell = spacing / math.sqrt(2)
    grid = {}

    def ok(x, z):
        gx, gz = int(x / cell), int(z / cell)
        for i in range(gx - 2, gx + 3):
            for j in range(gz - 2, gz + 3):
                for (px, pz) in grid.get((i, j), ()):
                    if (px - x) ** 2 + (pz - z) ** 2 < spacing * spacing:
                        return False
        return True

    def put(x, z):
        grid.setdefault((int(x / cell), int(z / cell)), []).append((x, z))
    for p in pts:
        put(*p)
    n = 0
    while len(out) < count and n < count * tries:
        n += 1
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        if rng.random() > accept(x, z):
            continue
        if not ok(x, z):
            continue
        put(x, z)
        out.append((x, z))
    return out


def edit(b):
    import make_stadiums as S
    rect = S.field_rect(b)
    xmin, xmax, zmin, zmax = rect
    rng = np.random.default_rng(b.spec["seed"])
    lay = Layout(rect)
    b.layout = lay
    # relief
    b.set_height_scale(HSCALE)
    H = design_heights(rect, rng)
    px, Hq = quantize(H)
    b.hworld = Hq
    b.hpixels = px
    b.set_water(WATER)
    # tous les décors des Grenouilles partent
    b.remove(lambda o: True)
    meshes = {n: PP.mesh(n) for n in PP.PROPS}

    def put(name, x, z, yaw=0.0, size=1.0, y=None, dy=0.0):
        return b.add_new(name, meshes[name], x, z, yaw=yaw, size=size, y=y, dy=dy)

    # portique (les piliers le long de z : face à la caméra), pagode, kiosque
    gx, gz = lay.gate
    put("PandaPortique", gx, gz, yaw=90, size=1.45)
    pgx, pgz = lay.pagoda
    put("PandaPagode", pgx, pgz, yaw=0, size=1.3)
    kx, kz = lay.pavilion
    put("PandaKiosque", kx, kz, yaw=0, size=1.25)
    # pont sur l'étang, en travers (le long de z), posé au niveau des berges
    cx, cz, rx, rz = lay.pond
    put("PandaPont", cx, cz, yaw=90, size=1.25, y=GROUND - 6)
    # lanternes : de part et d'autre du portique, le long de l'allée, au bord de l'étang
    lant = [(gx - 120, gz - 520), (gx - 120, gz + 520)]
    for t in (0.33, 0.66):
        ax, az = lay.gate
        bx, bz = lay.pagoda
        x, z = ax + (bx - ax) * t, az + (bz - az) * t
        lant += [(x - 40, z - 330), (x + 40, z + 330)]
    lant += [(cx - rx - 120, cz - rz * 0.9), (cx - rx - 120, cz + rz * 0.9), (kx - 520, kz - 260)]
    for (x, z) in lant:
        put("PandaLanterne", x, z, yaw=rng.uniform(-10, 10), size=1.6)
    # rochers autour de l'étang
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
        if abs(math.sin(a)) > 0.85:  # pas devant le pont
            continue
        x, z = cx + (rx + 60) * math.cos(a), cz + (rz + 60) * math.sin(a)
        put("PandaRocher", x, z, yaw=rng.uniform(0, 360), size=rng.uniform(0.7, 1.3))
    # rochers dressés dans le gravier, entourés de ronds ratissés (peints)
    b.zen_rocks = []
    for k in range(4):
        z = zmin + (zmax - zmin) * (0.12 + 0.25 * k) + rng.uniform(-150, 150)
        x = (lay.gravel[0] + lay.gravel[1]) / 2 + rng.uniform(-40, 40)
        if abs(z - gz) < 700:
            continue
        put("PandaRocher", x, z, yaw=rng.uniform(0, 360), size=rng.uniform(0.6, 0.85))
        b.zen_rocks.append((x, z))

    # forêt
    X0, X1 = 0.0, 15000.0
    pond_e = lambda x, z: lay.pond_e(np.array(x), np.array(z))  # noqa: E731
    clear = [(pgx, pgz, 950), (kx, kz, 650), (gx, gz, 600)]

    def free(x, z, extra=0.0):
        if pond_e(x, z) < 1.35 + extra / 500:
            return False
        if lay.path_d(np.array(x), np.array(z)) < 260 + extra:
            return False
        for (ox, oz, r) in clear:
            if (x - ox) ** 2 + (z - oz) ** 2 < (r + extra) ** 2:
                return False
        return True

    def field_d(x, z):
        return math.hypot(max(xmin - x, x - xmax, 0), max(zmin - z, z - zmax, 0))

    def hill(x, z):
        return b.ground(x, z) - GROUND

    inst = []
    # pins : sur les paliers hauts et autour du plateau de la pagode
    def acc_pine(x, z):
        if not free(x, z, 0):
            return 0.0
        h = hill(x, z)
        near = (x - pgx) ** 2 + (z - pgz) ** 2 < 1400 ** 2
        return 1.0 if near or h > 650 else 0.0
    pin = poisson(rng, 40, 420, acc_pine, (xmax + 1500, 15000, 0, 15000), existing=None)
    for (x, z) in pin:
        inst.append((3, x, z, rng.uniform(0, 360), rng.uniform(1.0, 1.5), rng.uniform(0.7, 1.0)))
    # bambous : pentes et sommets (fond et derrière les buts), denses
    def acc_bamboo(x, z):
        if not free(x, z, 60) or field_d(x, z) < 900 or x < xmin - 300:
            return 0.0
        h = hill(x, z)
        return 1.0 if h > 120 else (0.55 if x > xmax + 1500 and h > 20 else 0.0)
    bam = poisson(rng, 1500, 190, acc_bamboo, (X0, 15500, X0, X1), existing=pin)
    for (x, z) in bam:
        slot = 0 if rng.random() < 0.7 else 1
        inst.append((slot, x, z, rng.uniform(0, 360), rng.uniform(0.85, 1.3), rng.uniform(0.6, 1.0)))
    # cerisiers : bande intermédiaire, devant la forêt
    def acc_sakura(x, z):
        if not free(x, z, 120) or not (xmax + 750 < x < xmax + 2300) or field_d(x, z) < 700:
            return 0.0
        return 1.0 if zmin - 1500 < z < zmax + 1500 else 0.0
    sak = poisson(rng, 26, 420, acc_sakura, (xmax, xmax + 2400, zmin - 1600, zmax + 1600), existing=bam + pin)
    for (x, z) in sak:
        inst.append((2, x, z, rng.uniform(0, 360), rng.uniform(1.0, 1.35), rng.uniform(0.7, 1.0)))
    # azalées : derrière le gravier, et au bord de l'étang
    bush = []
    z = zmin - 600
    while z < zmax + 600:
        x = lay.gravel[1] + 120 + rng.uniform(-30, 60)
        if free(x, z) and not (abs(z - gz) < 420) and rng.random() < 0.75:
            bush.append((x, z))
        z += rng.uniform(220, 420)
    for k in range(14):
        a = 2 * math.pi * k / 14
        x, z = cx + (rx + 260) * math.cos(a), cz + (rz + 240) * math.sin(a)
        if abs(math.sin(a)) < 0.8 and free(x, z) is not None:
            bush.append((x, z))
    for (x, z) in bush:
        inst.append((4, x, z, rng.uniform(0, 360), rng.uniform(0.7, 1.4), rng.uniform(0.7, 1.0)))
    # herbes hautes éparses (maillage trawa du jeu)
    def acc_grass(x, z):
        if pond_e(x, z) < 1.15 or field_d(x, z) < 350:
            return 0.0
        if lay.gravel[0] - 40 < x < lay.gravel[1] + 40 and zmin - 800 < z < zmax + 800:
            return 0.0
        if lay.path_d(np.array(x), np.array(z)) < 160:
            return 0.0
        return 0.6
    gr = poisson(rng, 900, 150, acc_grass, (X0, X1, X0, X1))
    for (x, z) in gr:
        inst.append((5, x, z, rng.uniform(0, 360), rng.uniform(1.0, 2.0), rng.uniform(0.5, 1.0)))

    def radius(m):
        P_ = np.array(m.p)
        return float(np.linalg.norm(P_, axis=1).max() * 1.1)
    vmeshes = [(".\\Data\\Meshes\\Objects\\%s.3DA" % n, radius(meshes[n]))
               for n in ("PandaBambou1", "PandaBambou2", "PandaCerisier", "PandaPin", "PandaBuisson")]
    vmeshes.append((".\\Data\\Meshes\\Objects\\trawa.3DA", 72.54))
    count = b.set_vegetation(vmeshes, inst)
    b.trees = [(s, x, z, sc) for (s, x, z, _, sc, _) in inst]

    # touffes d'herbe d'origine : pas dans l'eau, le gravier ni l'allée
    def keep(x, z):
        if b.ground(x, z) < WATER + 8:
            return False
        if lay.gravel[0] - 40 < x < lay.gravel[1] + 40 and zmin - 800 < z < zmax + 800:
            return False
        return lay.path_d(np.array(x), np.array(z)) > 150
    kept, dropped = b.update_grass_sprites(keep)
    # fleurs des touffes : roses et blanches (la texture est citée dans le bloc 18 et dans la liste du bloc 12)
    b.replace_in_blocks((18, 12, 5203), b"T_RoslinkaKwiatki.png", PP.FLOWERS.encode())
    print("   panda : %d instances (bambous %d, cerisiers %d, pins %d, azalées %d), touffes %d gardées / %d"
          % (count, len(bam), len(sak), len(pin), len(bush), kept, dropped))


# ---------------------------------------------------------------- sol

def paint(spec, b, preview_dir=None):
    import make_stadiums as S
    base = b.base
    rect = S.field_rect(b)
    xmin, xmax, zmin, zmax = rect
    lay = b.layout
    rng = np.random.default_rng(spec["seed"] + 100)
    name = b.new
    d = b.out_dir
    n = 1024
    c0 = np.asarray(Image.open(os.path.join(base.dir, "PS_C_%s.png" % base.name)).convert("RGB"), dtype=float)
    s0 = np.asarray(Image.open(os.path.join(base.dir, "PS_S_%s.png" % base.name)).convert("L"), dtype=float)
    X, Z = P.grid(n)
    # relief à la résolution de PS_C
    Hn = np.asarray(Image.fromarray(b.hworld.astype(np.float32), "F").resize((n, n), Image.BILINEAR))
    gz_, gx_ = np.gradient(Hn, TERRAIN / n)
    slope = np.hypot(gx_, gz_)
    w_out = P.outside(n, rect, margin=260, feather=300)

    # herbe : vert frais et un peu bleuté, nuances de mousse
    n1, n2, n3 = P.noise(n, 10, rng), P.noise(n, 40, rng), P.noise(n, 160, rng, 2)
    grass = np.array([78, 138, 66])[None, None, :] * (0.85 + 0.25 * n1[..., None]) * (0.92 + 0.16 * n2[..., None])
    moss = np.array([66, 108, 60])
    c = P.mix(grass, moss[None, None, :] * (0.9 + 0.2 * n3[..., None]), np.clip((Hn - GROUND - 80) / 300, 0, 1) * 0.8)
    # sous-bois de bambous : plus sombre, feuilles sèches
    trees = np.zeros((n, n))
    for s, x, z, sc in b.trees:
        if s in (0, 1, 3):
            i, j = int(z / TERRAIN * n), int(x / TERRAIN * n)
            if 0 <= i < n and 0 <= j < n:
                trees[i, j] = 1
    under = P.soft(P.blur(trees, 5) > 0.02, 6)
    litter = np.array([92, 96, 58])[None, None, :] * (0.75 + 0.35 * P.noise(n, 120, rng, 2)[..., None])
    c = P.mix(c, litter, under * 0.75)
    # ressauts des terrasses : terre et pierre
    riser = np.clip((slope - 0.35) / 0.4, 0, 1)
    stone = np.array([128, 118, 98])[None, None, :] * (0.8 + 0.3 * n1[..., None])
    c = P.mix(c, stone, riser * 0.85)
    # gravier ratissé : bande le long de la touche du fond, sillons parallèles, ronds autour des rochers
    g0, g1 = lay.gravel
    band = ((X > g0) & (X < g1) & (Z > zmin - 700) & (Z < zmax + 700)).astype(float)
    band = P.soft(band, 2)
    rake = 0.5 + 0.5 * np.cos(2 * math.pi * X / 34.0)
    for (rx_, rz_) in b.zen_rocks:
        dr = np.hypot(X - rx_, Z - rz_)
        ring = (dr < 230).astype(float)
        rake = rake * (1 - ring) + (0.5 + 0.5 * np.cos(2 * math.pi * dr / 34.0)) * ring
    gravel = np.array([214, 208, 192])[None, None, :] * (0.86 + 0.14 * rake[..., None]) * (0.95 + 0.1 * n1[..., None])
    c = P.mix(c, gravel, band)
    # bordure de pierre du gravier
    edge = P.soft(band, 6) * (1 - band)
    c = P.mix(c, np.array([120, 116, 108])[None, None, :], np.clip(edge * 3, 0, 1) * 0.8)
    # allée : gravier et pas japonais
    pd = lay.path_d(X, Z)
    path = P.soft((pd < 130).astype(float), 3)
    c = P.mix(c, np.array([196, 190, 174])[None, None, :] * (0.92 + 0.1 * n1[..., None]), path)
    ax, az = lay.gate
    bx, bz = lay.pagoda
    L = math.hypot(bx - ax, bz - az)
    stones = np.zeros((n, n))
    k = 0
    while k * 110 < L:
        t = k * 110 / L
        sx, sz = ax + (bx - ax) * t + rng.uniform(-25, 25), az + (bz - az) * t + rng.uniform(-25, 25)
        stones = np.maximum(stones, (np.hypot(X - sx, (Z - sz) * 1.25) < 42).astype(float))
        k += 1
    c = P.mix(c, np.array([140, 138, 130])[None, None, :] * (0.9 + 0.15 * n2[..., None]), P.soft(stones, 1.2) * path)
    # étang : fond sombre, bord de galets
    e = lay.pond_e(X, Z)
    bottom = np.array([46, 84, 78])
    c = P.mix(c, bottom[None, None, :] * (0.85 + 0.3 * n2[..., None]), np.clip((1.18 - e) / 0.15, 0, 1))
    pebbles = np.array([168, 160, 140])[None, None, :] * (0.75 + 0.4 * P.noise(n, 300, rng, 1)[..., None])
    c = P.mix(c, pebbles, np.clip(1 - np.abs(e - 1.2) / 0.09, 0, 1))
    # pétales sous les cerisiers
    pet = np.zeros((n, n))
    for s, x, z, sc in b.trees:
        if s == 2:
            pet = np.maximum(pet, np.clip(1 - np.hypot(X - x, Z - z) / (330 * sc), 0, 1))
    speck = (rng.random((n, n)) < 0.35).astype(float)
    c = P.mix(c, np.array([240, 170, 196])[None, None, :], pet * speck * 0.85)
    c = P.mix(c, np.array([225, 150, 178])[None, None, :], P.blur(pet, 3) * 0.25)
    # sous le kiosque et la pagode : dallage
    for (ox, oz, r) in ((lay.pagoda[0], lay.pagoda[1], 560), (lay.pavilion[0], lay.pavilion[1], 380)):
        dd = np.hypot(X - ox, Z - oz)
        tile = 0.9 + 0.1 * ((np.floor(X / 60) + np.floor(Z / 60)) % 2)
        c = P.mix(c, np.array([170, 164, 152])[None, None, :] * tile[..., None], P.soft((dd < r).astype(float), 3))
    # le terrain reste celui d'origine
    c = P.mix(c0, c, w_out)

    # ombres : relief éclairé du côté caméra, ombres des arbres et des objets
    ns = 256
    Hs = np.asarray(Image.fromarray(b.hworld.astype(np.float32), "F").resize((ns, ns), Image.BILINEAR))
    gzs, gxs = np.gradient(Hs, TERRAIN / ns)
    nrm = np.stack([-gxs, np.ones_like(Hs), -gzs], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    sun = np.array([-0.55, 0.75, 0.35])
    sun /= np.linalg.norm(sun)
    lam = np.clip(nrm @ sun, 0, 1)
    flat = float(np.array([0, 1, 0]) @ sun)
    shade = 255 * np.clip(0.80 + 0.6 * (lam - flat), 0.5, 1.0)
    Xs, Zs = P.grid(ns)
    tsh = np.zeros((ns, ns))
    for s, x, z, sc in b.trees:
        r = {0: 150, 1: 110, 2: 260, 3: 230, 4: 90}.get(s)
        if r is None:
            continue
        r *= sc
        i0, i1 = int(max(0, (z - 2 * r) / TERRAIN * ns)), int(min(ns, (z + 2 * r) / TERRAIN * ns + 1))
        j0, j1 = int(max(0, (x - 2 * r) / TERRAIN * ns)), int(min(ns, (x + 2 * r) / TERRAIN * ns + 1))
        if i0 >= i1 or j0 >= j1:
            continue
        dd = np.hypot(Xs[i0:i1, j0:j1] - (x + r * 0.45), Zs[i0:i1, j0:j1] - (z - r * 0.25)) / r
        tsh[i0:i1, j0:j1] = np.maximum(tsh[i0:i1, j0:j1], np.clip(1.1 - dd, 0, 1))
    shade = shade * (1 - 0.38 * np.clip(tsh, 0, 1))
    shade = P.shadow_blobs(shade, [(m, x, z) for (m, x, z) in b.added if m not in ("PandaPont",)], ns)
    ws = P.outside(ns, rect, margin=260, feather=300)
    s = s0 * (1 - ws) + shade * ws
    c8 = np.clip(np.round(c), 0, 255).astype(np.uint8)
    s8 = np.clip(np.round(s), 0, 255).astype(np.uint8)
    Image.fromarray(c8).save(os.path.join(d, "PS_C_%s.png" % name))
    Image.fromarray(np.stack([s8] * 3, -1)).save(os.path.join(d, "PS_S_%s.png" % name))
    hp = b.hpixels.astype(np.uint8)
    Image.fromarray(np.stack([hp] * 3, -1)).save(os.path.join(d, "PS_H_%s.png" % name))
    border = np.concatenate([c[:24].reshape(-1, 3), c[-24:].reshape(-1, 3), c[:, :24].reshape(-1, 3),
                             c[:, -24:].reshape(-1, 3)])
    hz = np.clip(border.mean(axis=0) * 0.9, 0, 255).astype(np.uint8)
    Image.fromarray(np.broadcast_to(hz, (4, 4, 3)).copy()).save(os.path.join(d, "PS_C_%s_horizon.png" % name))
    if preview_dir:
        lit = c * np.asarray(Image.fromarray(s8).resize((n, n), Image.BILINEAR), dtype=float)[..., None] / 255
        im = Image.fromarray(np.clip(lit, 0, 255).astype(np.uint8)).resize((768, 768), Image.LANCZOS)
        px = im.load()
        col = {0: (20, 90, 20), 1: (40, 120, 40), 2: (255, 120, 180), 3: (10, 50, 30), 4: (220, 40, 90)}
        for s_, x, z, sc in b.trees:
            if s_ in col:
                u, v = int(x / TERRAIN * 768), int(z / TERRAIN * 768)
                if 0 <= u < 768 and 0 <= v < 768:
                    px[u, v] = col[s_]
        for mesh, x, z in b.added:
            u, v = int(x / TERRAIN * 768), int(z / TERRAIN * 768)
            for du in (-2, -1, 0, 1, 2):
                for dv in (-2, -1, 0, 1, 2):
                    if 0 <= u + du < 768 and 0 <= v + dv < 768:
                        px[u + du, v + dv] = (255, 0, 0)
        im.save(os.path.join(preview_dir, "%s.png" % spec["key"]))
