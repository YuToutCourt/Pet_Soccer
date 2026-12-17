"""Stade du Tigre, refait le 2026-12-17 : temple en ruine au fond d'une gorge de jungle.

Part de la map des Gorilles (Goryle) pour garder le terrain (vert), les buts et les points de départ ; le terrain y est
au niveau 0, donc pas d'eau du moteur : le bassin et la cascade sont des objets (tiger_props.py).
Neuf : relief (falaises de la gorge au fond et derrière les buts, cascade dans une avancée de la falaise), forêt
(grands arbres à lianes, figuiers, bananiers, fougères arborescentes, fougères), objets (temple à degrés, portique,
statues de tigres, colonnade, sanctuaire, cascade, bassin, rochers), sol repeint.

Repère : la caméra est côté x petits et regarde vers x croissants ; la longueur du terrain est le long de z.
"""
import math
import os

import numpy as np
from PIL import Image

import paint_stadiums as P
import stadium_panda as SP
import tiger_props as TP

TERRAIN = 15000.0
PIX = TERRAIN / 128
HSCALE = 1600.0
FIELD_H = 0.0      # terrain des Gorilles au niveau 0 (pixel 0, quelle que soit l'échelle)
GROUND = 30.0      # sol de la jungle
CLIFF = TP.CASCADE_H  # hauteur des falaises au-dessus du sol (celle de la cascade)

smooth = SP.smooth
poisson = SP.poisson


class Layout:
    def __init__(self, rect):
        xmin, xmax, zmin, zmax = rect
        self.rect = rect
        L = zmax - zmin
        self.L = L
        self.zc = zc = (zmin + zmax) / 2
        self.temple = (xmax + 2050.0, zc)
        self.gate = (xmax + 720.0, zc)
        self.shrine = (xmax + 1500.0, zmin + 0.87 * L)
        # cascade : avancée de la falaise côté zmin ; pied de la falaise sur une colonne de pixels du relief
        self.fall_z = zmin + 0.10 * L
        self.fall_x = math.ceil((xmax + 2350.0) / PIX) * PIX
        self.pool = (self.fall_x - 400.0, self.fall_z, 400.0, 500.0)
        self.cliff_far = xmax + 2850.0
        self.cliff_goal = 2300.0
        # allée dallée : du portique au pied de l'escalier du temple
        self.avenue = (xmax + 260.0, self.temple[0] - 650.0, zc - 210.0, zc + 210.0)

    def pool_e(self, X, Z):
        cx, cz, rx, rz = self.pool
        return np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)

    def in_avenue(self, X, Z, pad=0.0):
        a0, a1, b0, b1 = self.avenue
        return (X > a0 - pad) & (X < a1 + pad) & (Z > b0 - pad) & (Z < b1 + pad)

    def plaza_d(self, X, Z):
        """Distance (norme infinie) au centre du temple : la place dallée est un carré."""
        tx, tz = self.temple
        return np.maximum(np.abs(X - tx), np.abs(Z - tz))

    def trail_d(self, X, Z):
        """Distance aux sentiers de terre (portique -> sanctuaire, portique -> bassin)."""
        gx, gz = self.gate
        out = None
        for (bx, bz) in (self.shrine, (self.pool[0] - 200, self.pool[1] + 250)):
            ax, az = gx + 250, gz
            vx, vz = bx - ax, bz - az
            t = np.clip(((X - ax) * vx + (Z - az) * vz) / (vx * vx + vz * vz), 0, 1)
            # léger serpentin
            d = np.hypot(X - (ax + t * vx) - 90 * np.sin(t * 7), Z - (az + t * vz))
            out = d if out is None else np.minimum(out, d)
        return out


def design_heights(rect, rng):
    xmin, xmax, zmin, zmax = rect
    lay = Layout(rect)
    n = 129
    c = np.arange(n) / (n - 1) * TERRAIN
    X, Z = np.meshgrid(c, c)
    nz = P.noise(n, 4, rng)
    nx = P.noise(n, 3, rng)
    nt = P.noise(n, 8, rng)
    H = GROUND + 30 * (P.noise(n, 10, rng) - 0.5)
    top = GROUND + CLIFF + 140 * (nt - 0.5)
    # falaise du fond : pied qui ondule le long de z, avancée vers la cascade
    fz = lay.fall_z
    bump = smooth(1 - np.abs(Z - fz) / 900)
    foot = lay.cliff_far + 380 * (nz - 0.5) - (lay.cliff_far - lay.fall_x) * bump
    rise = smooth((X - foot) / 170)
    plateau = 260 * smooth((X - foot - 300) / 2500)
    H = np.maximum(H, H * (1 - rise) + (top + plateau) * rise)
    # falaises derrière les buts
    dz = np.maximum(zmin - Z, Z - zmax)
    gfoot = lay.cliff_goal + 420 * (nx - 0.5)
    grise = smooth((dz - gfoot) / 170) * smooth((X - (xmin - 2600)) / 900)
    H = np.maximum(H, H * (1 - grise) + (top - 120 + 200 * smooth((dz - gfoot - 300) / 2500)) * grise)
    # côté caméra : douces ondulations
    cam = smooth((xmin - 1800 - X) / 2500)
    H = np.maximum(H, GROUND + 180 * cam * nz)
    # avancée de la cascade : falaise franche, exactement CLIFF au-dessus du pied, sur une colonne de pixels
    band = np.abs(Z - fz) < 330
    jb = int(round(lay.fall_x / PIX))
    col = np.arange(n)[None, :].repeat(n, 0)
    H = np.where(band & (col <= jb), np.minimum(H, GROUND), H)
    H = np.where(band & (col == jb + 1), GROUND + CLIFF, H)
    H = np.where(band & (col > jb + 1), np.maximum(H, GROUND + CLIFF), H)
    # place du temple et allée : sol plat
    flat = np.maximum(smooth((900 - lay.plaza_d(X, Z)) / 300), lay.in_avenue(X, Z, 150).astype(float))
    H = H * (1 - flat) + GROUND * flat
    # bassin : cuvette au niveau du terrain, berge un peu relevée
    e = lay.pool_e(X, Z)
    H = np.where(e < 1.45, np.maximum(H, GROUND + 35 * smooth(1 - np.abs(e - 1.12) / 0.25)), H)
    H = np.where(e < 1.0, np.minimum(H, FIELD_H + 4), H)
    # terrain et sa marge : hauteur exacte d'origine, raccord doux
    fd = np.hypot(np.maximum(np.maximum(xmin - X, X - xmax), 0), np.maximum(np.maximum(zmin - Z, Z - zmax), 0))
    wf = smooth((fd - 300) / 500)
    return FIELD_H * (1 - wf) + H * wf


def quantize(H):
    px = np.clip(np.round(H / HSCALE * 255), 0, 255)
    return px, px / 255 * HSCALE


def edit(b):
    import make_stadiums as S
    rect = S.field_rect(b)
    xmin, xmax, zmin, zmax = rect
    rng = np.random.default_rng(b.spec["seed"])
    lay = Layout(rect)
    b.layout = lay
    b.set_height_scale(HSCALE)
    H = design_heights(rect, rng)
    px, Hq = quantize(H)
    b.hworld = Hq
    b.hpixels = px
    b.remove(lambda o: True)
    meshes = {n: TP.mesh(n) for n in TP.PROPS}

    def put(name, x, z, yaw=0.0, size=1.0, y=None, dy=0.0):
        return b.add_new(name, meshes[name], x, z, yaw=yaw, size=size, y=y, dy=dy)

    zc = lay.zc
    tx, tz = lay.temple
    put("TigreTemple", tx, tz, yaw=0, size=1.0)
    gx, gz = lay.gate
    put("TigrePorte", gx, gz, yaw=0, size=1.15)
    # colonnade le long de la touche du fond, intactes et brisées en alternance
    cols = []
    z = zmin - 200
    k = 0
    while z < zmax + 300:
        if abs(z - zc) > 750:
            name = "TigreColonne" if k % 3 != 1 else "TigreColonneB"
            put(name, xmax + 470 + rng.uniform(-20, 20), z, yaw=rng.uniform(0, 360) if name == "TigreColonneB" else 0,
                size=1.0)
            cols.append((xmax + 470, z))
            k += 1
        z += 620
    # sanctuaire au tigre doré, côté zmax
    sx_, sz_ = lay.shrine
    put("TigreSanctuaire", sx_, sz_, yaw=0, size=1.0)
    # rochers et buissons : dans la couche de végétation (la map ne garde qu'une centaine d'objets)
    extra = []  # (emplacement, x, z, yaw, échelle)
    # cascade et bassin
    cx, cz, rx, rz = lay.pool
    put("TigreCascade", lay.fall_x, lay.fall_z, yaw=0, size=1.0, y=GROUND)
    put("TigreBassin", cx, cz, yaw=0, size=1.08, y=GROUND + 10)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
        if math.cos(a) < -0.5 or math.cos(a) > 0.7:  # rien devant (côté caméra) ni contre la falaise
            continue
        extra.append((7 if k % 2 else 6, cx + (rx + 80) * math.cos(a), cz + (rz + 80) * math.sin(a),
                      rng.uniform(0, 360), rng.uniform(0.7, 1.1)))
    # rochers éboulés au pied des falaises
    for k in range(10):
        z = zmin - 1500 + (zmax - zmin + 3000) * rng.uniform(0, 1)
        if abs(z - lay.fall_z) < 700:
            continue
        x = lay.cliff_far - 150 + rng.uniform(-100, 50)
        extra.append((7, x, z, rng.uniform(0, 360), rng.uniform(0.8, 1.3)))
    # colonnes brisées éparses près du temple et du sanctuaire
    for (x, z) in ((tx - 200, tz - 900), (tx + 300, tz + 880), (sx_ - 500, sz_ - 450), (sx_ + 450, sz_ + 380)):
        put("TigreColonneB", x, z, yaw=rng.uniform(0, 360), size=1.0)
    # buissons au pied du portique et des statues
    bushes = [(gx + 120, gz - 560), (gx + 140, gz + 560), (xmax + 600, zc - 650), (xmax + 600, zc + 650),
              (tx - 820, tz - 520), (tx - 820, tz + 520)]
    for (x, z) in bushes:
        extra.append((8, x, z, rng.uniform(0, 360), rng.uniform(1.0, 1.4)))

    # ---- forêt
    def field_d(x, z):
        return math.hypot(max(xmin - x, x - xmax, 0), max(zmin - z, z - zmax, 0))

    def steep(x, z):
        g = [b.ground(x + dx, z + dz) for dx, dz in ((90, 0), (-90, 0), (0, 90), (0, -90))]
        return max(abs(g[0] - g[1]), abs(g[2] - g[3])) / 180 > 0.9

    clear = [(gx, gz, 620), (sx_, sz_, 560)]

    def free(x, z, extra=0.0):
        X_, Z_ = np.array(x), np.array(z)
        if lay.pool_e(X_, Z_) < 1.3 + extra / 400:
            return False
        if lay.plaza_d(X_, Z_) < 820 + extra:
            return False
        if lay.in_avenue(X_, Z_, 60 + extra):
            return False
        if lay.trail_d(X_, Z_) < 90 + extra * 0.5:
            return False
        if abs(z - lay.fall_z) < 420 and lay.fall_x - 150 < x < lay.fall_x + 250:
            return False  # devant et sur la lèvre de la cascade
        for (ox, oz, r) in clear:
            if (x - ox) ** 2 + (z - oz) ** 2 < (r + extra) ** 2:
                return False
        return not steep(x, z)

    inst = []
    # grands arbres : fond, haut des falaises, derrière les buts
    def acc_big(x, z):
        if x < xmin - 200 or field_d(x, z) < 1000 or not free(x, z, 150):
            return 0.0
        return 1.0 if x > xmax + 1000 or field_d(x, z) > 1500 else 0.0
    big = poisson(rng, 420, 430, acc_big, (xmin - 1500, 15000, 0, 15000))
    for (x, z) in big:
        slot = 0 if rng.random() < 0.55 else 1
        inst.append((slot, x, z, rng.uniform(0, 360), rng.uniform(0.9, 1.25), rng.uniform(0.7, 1.0)))
    # figuiers : bande intermédiaire et derrière les buts
    def acc_fig(x, z):
        if x < xmin - 200 or field_d(x, z) < 750 or not free(x, z, 120):
            return 0.0
        return 1.0 if (x > xmax + 750 and x < lay.cliff_far) or field_d(x, z) > 900 else 0.0
    fig = poisson(rng, 90, 380, acc_fig, (xmin - 1500, 15000, 0, 15000), existing=big)
    for (x, z) in fig:
        inst.append((2, x, z, rng.uniform(0, 360), rng.uniform(0.9, 1.2), rng.uniform(0.7, 1.0)))
    # bananiers et fougères arborescentes : devant la forêt
    def acc_front(x, z):
        if x < xmin - 200 or field_d(x, z) < 480 or not free(x, z, 40):
            return 0.0
        return 1.0 if field_d(x, z) < 1800 else 0.3
    front = poisson(rng, 260, 250, acc_front, (xmin - 1500, 15000, 0, 15000), existing=big + fig)
    for k, (x, z) in enumerate(front):
        slot = 3 if rng.random() < 0.55 else 4
        inst.append((slot, x, z, rng.uniform(0, 360), rng.uniform(0.85, 1.3), rng.uniform(0.7, 1.0)))
    # fougères au sol partout (côté caméra compris), hors terrain, allées, place et bassin
    def acc_fern(x, z):
        if field_d(x, z) < 380:
            return 0.0
        X_, Z_ = np.array(x), np.array(z)
        if lay.pool_e(X_, Z_) < 1.15 or lay.plaza_d(X_, Z_) < 760 or lay.in_avenue(X_, Z_, 20):
            return 0.0
        if lay.trail_d(X_, Z_) < 80:
            return 0.0
        return 0.7
    ferns = poisson(rng, 1300, 150, acc_fern, (0, 15000, 0, 15000), existing=cols)
    for (x, z) in ferns:
        inst.append((5, x, z, rng.uniform(0, 360), rng.uniform(0.8, 1.5), rng.uniform(0.55, 1.0)))

    def radius(m):
        P_ = np.array(m.p)
        return float(np.linalg.norm(P_, axis=1).max() * 1.1)
    for (slot, x, z, yaw, sc) in extra:
        inst.append((slot, x, z, yaw, sc, 1.0))
    vnames = ("TigreArbre", "TigreArbreB", "TigreFiguier", "TigreBananier", "TigreFougereArb", "TigreFougere",
              "TigreRocher", "TigreRocherG", "TigreBuisson")
    vmeshes = [(".\\Data\\Meshes\\Objects\\%s.3DA" % n, radius(meshes[n])) for n in vnames]
    count = b.set_vegetation(vmeshes, inst)
    b.trees = [(s, x, z, sc) for (s, x, z, _, sc, _) in inst]

    def keep(x, z):
        X_, Z_ = np.array(x), np.array(z)
        if lay.pool_e(X_, Z_) < 1.2 or lay.plaza_d(X_, Z_) < 800 or lay.in_avenue(X_, Z_, 30):
            return False
        return lay.trail_d(X_, Z_) > 90 and not steep(x, z)
    kept, dropped = b.update_grass_sprites(keep)
    print("   tigre : %d instances (grands %d, figuiers %d, devant %d, fougères %d), touffes %d gardées / %d"
          % (count, len(big), len(fig), len(front), len(ferns), kept, dropped))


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
    Hn = np.asarray(Image.fromarray(b.hworld.astype(np.float32), "F").resize((n, n), Image.BILINEAR))
    gz_, gx_ = np.gradient(Hn, TERRAIN / n)
    slope = np.hypot(gx_, gz_)
    w_out = P.outside(n, rect, margin=260, feather=300)

    n1, n2, n3 = P.noise(n, 10, rng), P.noise(n, 40, rng), P.noise(n, 160, rng, 2)
    # sol de jungle : vert profond, taches de terre rouge
    jungle = np.array([58, 104, 40])[None, None, :] * (0.8 + 0.3 * n1[..., None]) * (0.9 + 0.2 * n2[..., None])
    c = jungle
    mud = np.array([124, 82, 52])[None, None, :] * (0.85 + 0.25 * n3[..., None])
    c = P.mix(c, mud, np.clip((n1 - 0.62) / 0.1, 0, 1) * 0.6)
    # haut des falaises : plus sombre
    c = P.mix(c, np.array([40, 80, 34])[None, None, :] * (0.85 + 0.3 * n2[..., None]),
              np.clip((Hn - GROUND - 500) / 300, 0, 1) * 0.8)
    # litière sous les arbres
    trees = np.zeros((n, n))
    for s, x, z, sc in b.trees:
        if s in (0, 1, 2):
            i, j = int(z / TERRAIN * n), int(x / TERRAIN * n)
            if 0 <= i < n and 0 <= j < n:
                trees[i, j] = 1
    under = P.soft(P.blur(trees, 8) > 0.01, 8)
    litter = np.array([84, 80, 44])[None, None, :] * (0.75 + 0.4 * P.noise(n, 120, rng, 2)[..., None])
    c = P.mix(c, litter, under * 0.6)
    # parois : roche gris-brun, mousse en haut
    rockc = np.array([116, 106, 90])[None, None, :] * (0.75 + 0.35 * n2[..., None]) * (0.9 + 0.2 * n1[..., None])
    c = P.mix(c, rockc, np.clip((slope - 0.5) / 0.5, 0, 1))
    # sentiers de terre
    td = lay.trail_d(X, Z)
    c = P.mix(c, np.array([132, 92, 58])[None, None, :] * (0.85 + 0.2 * n2[..., None]), P.soft((td < 85).astype(float), 3))
    # allée et place dallées : grandes dalles, joints moussus, dalles manquantes
    pav = np.maximum(lay.in_avenue(X, Z).astype(float), (lay.plaza_d(X, Z) < 820).astype(float))
    pav = P.soft(pav, 3)
    slab = 120.0
    u, v = (X / slab) % 1.0, (Z / slab) % 1.0
    joint = ((np.abs(u - 0.5) > 0.45) | (np.abs(v - 0.5) > 0.45)).astype(float)
    cell = (np.floor(X / slab) * 7.1 + np.floor(Z / slab) * 13.7)
    tone = 0.85 + 0.2 * ((np.sin(cell) * 43758.5) % 1.0)[..., None]
    stone = np.array([158, 148, 122])[None, None, :] * tone * (0.92 + 0.12 * n1[..., None])
    stone = P.mix(stone, np.array([70, 100, 44])[None, None, :], joint * 0.85)
    missing = (((np.sin(cell * 1.7) * 12345.6) % 1.0) < 0.12).astype(float)
    stone = P.mix(stone, jungle, missing * 0.85)
    c = P.mix(c, stone, pav)
    # bassin : fond sombre, berge de galets mouillés
    e = lay.pool_e(X, Z)
    c = P.mix(c, np.array([30, 66, 62])[None, None, :], np.clip((1.05 - e) / 0.1, 0, 1))
    c = P.mix(c, np.array([92, 88, 76])[None, None, :] * (0.75 + 0.4 * P.noise(n, 300, rng, 1)[..., None]),
              np.clip(1 - np.abs(e - 1.1) / 0.12, 0, 1))
    c = P.mix(c0, c, w_out)

    # ombres : relief éclairé du côté caméra, arbres, objets
    ns = 256
    Hs = np.asarray(Image.fromarray(b.hworld.astype(np.float32), "F").resize((ns, ns), Image.BILINEAR))
    gzs, gxs = np.gradient(Hs, TERRAIN / ns)
    nrm = np.stack([-gxs, np.ones_like(Hs), -gzs], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    sun = np.array([-0.55, 0.75, 0.35])
    sun /= np.linalg.norm(sun)
    lam = np.clip(nrm @ sun, 0, 1)
    flat = float(np.array([0, 1, 0]) @ sun)
    shade = 255 * np.clip(0.80 + 0.5 * (lam - flat), 0.55, 1.0)
    Xs, Zs = P.grid(ns)
    tsh = np.zeros((ns, ns))
    for s, x, z, sc in b.trees:
        r = {0: 300, 1: 280, 2: 220, 3: 110, 4: 120}.get(s)
        if r is None:
            continue
        r *= sc
        i0, i1 = int(max(0, (z - 2 * r) / TERRAIN * ns)), int(min(ns, (z + 2 * r) / TERRAIN * ns + 1))
        j0, j1 = int(max(0, (x - 2 * r) / TERRAIN * ns)), int(min(ns, (x + 2 * r) / TERRAIN * ns + 1))
        if i0 >= i1 or j0 >= j1:
            continue
        dd = np.hypot(Xs[i0:i1, j0:j1] - (x + r * 0.45), Zs[i0:i1, j0:j1] - (z - r * 0.25)) / r
        tsh[i0:i1, j0:j1] = np.maximum(tsh[i0:i1, j0:j1], np.clip(1.1 - dd, 0, 1))
    shade = shade * (1 - 0.4 * np.clip(tsh, 0, 1))
    shade = P.shadow_blobs(shade, [(m, x, z) for (m, x, z) in b.added if m not in ("TigreBassin", "TigreCascade")], ns)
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
        pxl = im.load()
        col = {0: (10, 60, 10), 1: (30, 90, 20), 2: (120, 170, 40), 3: (200, 230, 60), 4: (60, 200, 120)}
        for s_, x, z, sc in b.trees:
            if s_ in col:
                u_, v_ = int(x / TERRAIN * 768), int(z / TERRAIN * 768)
                if 0 <= u_ < 768 and 0 <= v_ < 768:
                    pxl[u_, v_] = col[s_]
        for mesh, x, z in b.added:
            u_, v_ = int(x / TERRAIN * 768), int(z / TERRAIN * 768)
            for du in (-2, -1, 0, 1, 2):
                for dv in (-2, -1, 0, 1, 2):
                    if 0 <= u_ + du < 768 and 0 <= v_ + dv < 768:
                        pxl[u_ + du, v_ + dv] = (255, 0, 0)
        im.save(os.path.join(preview_dir, "%s.png" % spec["key"]))
