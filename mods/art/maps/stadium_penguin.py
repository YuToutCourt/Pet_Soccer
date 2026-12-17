"""Stade du Pingouin, refait le 2026-12-17 : banquise au bord de la mer polaire.

Part de la map des Ours (Niedzwiedzie) pour garder le terrain, les buts et les points de départ ; tous les sapins,
igloos et poutres partent. Neuf : relief (plaine de neige qui monte en pente douce vers une falaise de glace, mer au
fond et derrière le but côté zmax, cap rocheux du phare), mer (objet PingouinMer, penguin_props.py), icebergs,
floes, glaçons, rochers, congères, séracs et colonie de manchots (couche de végétation), objets (arche et statues de
glace, station polaire, phare, brise-glace, balises), sol repeint. Neige des Ours (WeatherLevel 23 -> 0).
"""
import math
import os

import numpy as np
from PIL import Image

import paint_stadiums as P
import stadium_panda as SP
import penguin_props as PP

TERRAIN = 15000.0
PIX = TERRAIN / 128
HSCALE = 800.0
FIELD_H = 2 / 255 * 800.0  # 6,27 : terrain des Ours (pixel 2), gardé exactement
GROUND = 16.0
SHELF = 170.0              # haut de la falaise de glace
SEA_Y = PP.SEA_Y

smooth = SP.smooth
poisson = SP.poisson


class Layout:
    def __init__(self, rect):
        xmin, xmax, zmin, zmax = rect
        self.rect = rect
        L = zmax - zmin
        self.L = L
        self.zc = zc = (zmin + zmax) / 2
        self.shore_x = xmax + 1950.0   # bord de la falaise (en moyenne) côté fond
        self.shore_z = zmax + 2650.0   # bord côté baie (derrière le but zmax)
        self.arch = (xmax + 760.0, zc)
        self.station = (xmax + 1150.0, zmin + 0.16 * L)
        self.cape = (xmax + 2650.0, zmax + 1500.0)  # cap du phare, dans l'angle des deux mers
        self.ship = (xmax + 4300.0, zc + 0.12 * L)


def design_heights(rect, rng):
    xmin, xmax, zmin, zmax = rect
    lay = Layout(rect)
    n = 129
    c = np.arange(n) / (n - 1) * TERRAIN
    X, Z = np.meshgrid(c, c)
    nz = P.noise(n, 4, rng)
    nx = P.noise(n, 3, rng)
    H = GROUND + 14 * (P.noise(n, 9, rng) - 0.5)
    # pente douce vers la falaise du fond
    nf = P.noise(n, 14, rng)
    sx = lay.shore_x + 300 * (nz - 0.5) + 420 * (nf - 0.5)
    H = np.maximum(H, GROUND + (SHELF - GROUND) * smooth((X - (xmax + 600)) / 1300) * (0.85 + 0.3 * nx))
    # pente douce vers la baie, derrière le but zmax
    sz = lay.shore_z + 300 * (nx - 0.5) + 420 * (nf.T - 0.5)
    H = np.maximum(H, GROUND + (SHELF - GROUND) * smooth((Z - (zmax + 1100)) / 1500) * (0.85 + 0.3 * nz))
    # derrière le but zmin : grandes congères
    dz = zmin - Z
    H = np.maximum(H, GROUND + 120 * smooth((dz - 1500) / 1800) * nz)
    # côté caméra : ondulations
    H = np.maximum(H, GROUND + 90 * smooth((xmin - 1800 - X) / 2500) * nz)
    # cap du phare : rocher qui avance dans la mer
    cx, cz = lay.cape
    dc = np.hypot((X - cx) / 1.3, Z - cz)
    cape = dc < 520 + 60 * (nz - 0.5)
    H = np.where(cape, np.maximum(H, SHELF + 60 + 40 * nx), H)
    # mer : fond à 0 au-delà du bord (falaise franche sur un pixel)
    sea = ((X > sx) | (Z > sz)) & ~cape
    H = np.where(sea, 0.0, H)
    # le plan d'eau couvre x >= SEA_X et z >= SEA_Z : là, tout ce qui n'est pas mer doit rester au-dessus de l'eau
    inside = ((X >= PP.SEA_X - PIX) | (Z >= PP.SEA_Z - PIX)) & ~sea
    H = np.where(inside, np.maximum(H, SEA_Y + 45), H)
    # terrain et sa marge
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
    assert abs(xmax - 9112) < 2 and abs(zmax - 10408) < 2, "penguin_props.SEA_* suppose le terrain des Ours"
    rng = np.random.default_rng(b.spec["seed"])
    lay = Layout(rect)
    b.layout = lay
    b.set_height_scale(HSCALE)
    H = design_heights(rect, rng)
    px, Hq = quantize(H)
    assert px[int((zmin + zmax) / 2 / PIX), int((xmin + xmax) / 2 / PIX)] == 2
    b.hworld = Hq
    b.hpixels = px
    b.remove(lambda o: True)
    meshes = {n: PP.mesh(n) for n in PP.PROPS}

    def put(name, x, z, yaw=0.0, size=1.0, y=None, dy=0.0):
        return b.add_new(name, meshes[name], x, z, yaw=yaw, size=size, y=y, dy=dy)

    zc = lay.zc
    put("PingouinMer", 0.0, 0.0, y=SEA_Y)
    ax, az = lay.arch
    put("PingouinArche", ax, az, yaw=0, size=1.25)
    for s in (-1, 1):
        put("PingouinStatue", xmax + 430, zc + s * 640, yaw=0, size=1.0)
    stx, stz = lay.station
    put("PingouinStation", stx, stz, yaw=0, size=1.15)
    cx, cz = lay.cape
    put("PingouinPhare", cx, cz, yaw=0, size=1.2, y=b.ground(cx, cz) - 60)
    shx, shz = lay.ship
    put("PingouinBateau", shx, shz, yaw=25, size=1.3, y=SEA_Y)
    # balises le long de la touche du fond
    z = zmin + 300
    k = 0
    while z < zmax - 200:
        if abs(z - zc) > 900:
            put("PingouinBalise", xmax + 380, z, yaw=rng.uniform(-20, 20), size=1.0)
        z += 900
        k += 1
    # statues derrière les buts
    xc = (xmin + xmax) / 2
    put("PingouinStatue", xc, zmin - 900, yaw=-90, size=1.0)
    put("PingouinStatue", xc, zmax + 900, yaw=90, size=1.0)

    # ---- couche de végétation : icebergs, floes, glaçons, rochers, congères, manchots, séracs
    def field_d(x, z):
        return math.hypot(max(xmin - x, x - xmax, 0), max(zmin - z, z - zmax, 0))

    def is_sea(x, z):
        return b.ground(x, z) < 5

    clear = [(ax, az, 520), (stx, stz, 700), (cx, cz, 300), (shx, shz, 1100), (xc, zmin - 900, 250),
             (xc, zmax + 900, 250)]

    def free(x, z, r=0.0):
        for (ox, oz, rr) in clear:
            if (x - ox) ** 2 + (z - oz) ** 2 < (rr + r) ** 2:
                return False
        return True

    inst = []
    # icebergs au large
    bergs = poisson(rng, 26, 1500, lambda x, z: 1.0 if is_sea(x, z) and free(x, z, 600) and
                    (x > lay.shore_x + 800 or z > lay.shore_z + 800) else 0.0, (0, 15000, 0, 15000))
    for (x, z) in bergs:
        inst.append((0 if rng.random() < 0.55 else 1, x, z, rng.uniform(0, 360), rng.uniform(0.7, 1.3), 1.0))
    # floes près du bord
    floes = poisson(rng, 120, 420, lambda x, z: 1.0 if is_sea(x, z) and free(x, z, 200) else 0.0,
                    (0, 15000, 0, 15000), existing=bergs)
    for (x, z) in floes:
        inst.append((2, x, z, rng.uniform(0, 360), rng.uniform(0.6, 1.4), 1.0))
    # colonie de manchots : groupes sur la banquise près du bord, et sur le cap
    colony = []
    centers = [(lay.shore_x - 350, zmin + 0.45 * lay.L), (lay.shore_x - 300, zmin + 0.75 * lay.L),
               (xmax + 1200, zmax + 1300), (xmin + 800, lay.shore_z - 400), (cx - 250, cz - 380)]
    for (gx, gz) in centers:
        for k in range(rng.integers(14, 24)):
            x, z = gx + rng.normal(0, 170), gz + rng.normal(0, 220)
            if is_sea(x, z) or not free(x, z, 60) or field_d(x, z) < 500:
                continue
            colony.append((x, z))
            inst.append((6 if rng.random() < 0.6 else 7, x, z, rng.normal(0, 45),
                         rng.uniform(0.85, 1.15), 1.0))
    # rochers en chapelets (colonie de rochers) près du bord et derrière le but zmin
    def acc_rock(x, z):
        if is_sea(x, z) or field_d(x, z) < 900 or not free(x, z, 150) or x < xmin - 300:
            return 0.0
        near_shore = abs(x - lay.shore_x) < 600 or abs(z - lay.shore_z) < 600
        return 0.9 if near_shore or z < zmin - 1500 else 0.08
    rocks = poisson(rng, 70, 330, acc_rock, (0, 15000, 0, 15000), existing=colony)
    for (x, z) in rocks:
        inst.append((4, x, z, rng.uniform(0, 360), rng.uniform(0.6, 1.5), 1.0))
    # glaçons et séracs sur la banquise
    def acc_ice(x, z):
        if is_sea(x, z) or field_d(x, z) < 700 or not free(x, z, 120):
            return 0.0
        return 0.0 if x < xmin - 200 else 0.5
    ice = poisson(rng, 90, 380, acc_ice, (0, 15000, 0, 15000), existing=colony + rocks)
    for (x, z) in ice:
        inst.append((3 if rng.random() < 0.6 else 8, x, z, rng.uniform(0, 360), rng.uniform(0.7, 1.3), 1.0))
    # congères partout (basses : aussi côté caméra)
    def acc_drift(x, z):
        if is_sea(x, z) or field_d(x, z) < 450 or not free(x, z, 100):
            return 0.0
        if x < xmin and field_d(x, z) < 2500:  # côté caméra : rien de blanc et haut dans le champ
            return 0.0
        return 0.6
    drifts = poisson(rng, 260, 420, acc_drift, (0, 15000, 0, 15000), existing=colony + rocks + ice)
    for (x, z) in drifts:
        inst.append((5, x, z, rng.uniform(0, 360), rng.uniform(0.7, 1.6), 1.0))

    def radius(m):
        P_ = np.array(m.p)
        return float(np.linalg.norm(P_, axis=1).max() * 1.1)
    vnames = ("PingouinIceberg", "PingouinIcebergB", "PingouinFloe", "PingouinGlacons", "PingouinRocher",
              "PingouinCongere", "PingouinManchot", "PingouinManchotB", "PingouinSeracs")
    vmeshes = [(".\\Data\\Meshes\\Objects\\%s.3DA" % n, radius(meshes[n])) for n in vnames]
    count = b.set_vegetation(vmeshes, inst)
    b.trees = [(s, x, z, sc) for (s, x, z, _, sc, _) in inst]
    print("   pingouin : %d instances (icebergs %d, floes %d, manchots %d, rochers %d, glace %d, congères %d)"
          % (count, len(bergs), len(floes), len(colony), len(rocks), len(ice), len(drifts)))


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
    # bordure bleu foncé du terrain des Ours : on ne garde que le terrain et 40 unités autour
    w_out = P.outside(n, rect, margin=40, feather=220)
    # ombres des sapins des Ours cuites dans le sol, terrain compris : moyennes fréquences retirées (comme la 1re
    # version) et ombres presque effacées
    c0 = np.clip(c0 - P.blur(c0, 10) + P.blur(c0, 60), 0, 255)
    s0 = 255 - (255 - s0) * 0.12
    n1, n2, n3 = P.noise(n, 10, rng), P.noise(n, 40, rng), P.noise(n, 160, rng, 2)
    # neige : blanc bleuté, sillons de vent (sastrugi) en diagonale
    sast = 0.5 + 0.5 * np.sin((X * 0.8 + Z * 0.6) / 55.0 + 6 * n1)
    snow = np.array([236, 243, 250])[None, None, :] * (0.93 + 0.06 * n2[..., None]) * (0.96 + 0.04 * sast[..., None])
    c = snow
    c = P.mix(c, np.array([206, 222, 240])[None, None, :], np.clip((n1 - 0.6) / 0.15, 0, 1) * 0.6)
    # plaques de glace vive près du bord
    shore = np.minimum(np.abs(X - lay.shore_x), np.abs(Z - lay.shore_z))
    glaze = np.clip((n3 - 0.55) / 0.1, 0, 1) * np.clip(1 - shore / 900, 0, 1)
    c = P.mix(c, np.array([170, 210, 232])[None, None, :] * (0.9 + 0.15 * n2[..., None]), glaze * 0.8)
    # falaises de glace
    c = P.mix(c, np.array([120, 178, 214])[None, None, :] * (0.85 + 0.2 * n1[..., None]), np.clip((slope - 0.3) / 0.4, 0, 1))
    # fond de la mer : couleur de l'eau (cache le contact eau / fond)
    sea = (Hn < 2.0).astype(float)  # fond de la mer (0) ; le terrain des Ours est à 6,3
    c = P.mix(c, np.array(PP.SEA_RGB)[None, None, :] * 0.9, P.soft(sea, 1.5))
    # rochers : taches grises sous les rochers et le cap
    rk = np.zeros((n, n))
    for s, x, z, sc in b.trees:
        if s == 4:
            i, j = int(z / TERRAIN * n), int(x / TERRAIN * n)
            if 0 <= i < n and 0 <= j < n:
                rk[i, j] = 1
    cxp, czp = lay.cape
    rk = np.maximum(P.blur(rk, 5) > 0.01, np.hypot((X - cxp) / 1.3, Z - czp) < 480).astype(float)
    c = P.mix(c, np.array([96, 96, 104])[None, None, :] * (0.8 + 0.3 * n2[..., None]), P.soft(rk, 3) * 0.7)
    # traces de pas des manchots et piste de la station
    stx, stz = lay.station
    tr = np.abs(Z - stz - 0.18 * (X - stx)) < 50
    tr &= (X > xmax + 300) & (X < stx)
    c = P.mix(c, np.array([210, 220, 232])[None, None, :], P.soft(tr.astype(float), 2) * 0.8)
    c = P.mix(c0, c, w_out)

    ns = 256
    Hs = np.asarray(Image.fromarray(b.hworld.astype(np.float32), "F").resize((ns, ns), Image.BILINEAR))
    gzs, gxs = np.gradient(Hs, TERRAIN / ns)
    nrm = np.stack([-gxs, np.ones_like(Hs), -gzs], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    sun = np.array([-0.55, 0.75, 0.35])
    sun /= np.linalg.norm(sun)
    lam = np.clip(nrm @ sun, 0, 1)
    flat = float(np.array([0, 1, 0]) @ sun)
    shade = 255 * np.clip(0.86 + 0.5 * (lam - flat), 0.6, 1.0)
    Xs, Zs = P.grid(ns)
    tsh = np.zeros((ns, ns))
    for s, x, z, sc in b.trees:
        r = {0: 900, 1: 750, 3: 120, 4: 150, 8: 90}.get(s)
        if r is None:
            continue
        r *= sc
        i0, i1 = int(max(0, (z - 2 * r) / TERRAIN * ns)), int(min(ns, (z + 2 * r) / TERRAIN * ns + 1))
        j0, j1 = int(max(0, (x - 2 * r) / TERRAIN * ns)), int(min(ns, (x + 2 * r) / TERRAIN * ns + 1))
        if i0 >= i1 or j0 >= j1:
            continue
        dd = np.hypot(Xs[i0:i1, j0:j1] - (x + r * 0.45), Zs[i0:i1, j0:j1] - (z - r * 0.25)) / r
        tsh[i0:i1, j0:j1] = np.maximum(tsh[i0:i1, j0:j1], np.clip(1.1 - dd, 0, 1))
    shade = shade * (1 - 0.25 * np.clip(tsh, 0, 1))
    shade = P.shadow_blobs(shade, [(m, x, z) for (m, x, z) in b.added if m not in ("PingouinMer", "PingouinBateau")], ns)
    ws = P.outside(ns, rect, margin=40, feather=220)
    s = s0 * (1 - ws) + shade * ws
    c8 = np.clip(np.round(c), 0, 255).astype(np.uint8)
    s8 = np.clip(np.round(s), 0, 255).astype(np.uint8)
    Image.fromarray(c8).save(os.path.join(d, "PS_C_%s.png" % name))
    Image.fromarray(np.stack([s8] * 3, -1)).save(os.path.join(d, "PS_S_%s.png" % name))
    hp = b.hpixels.astype(np.uint8)
    Image.fromarray(np.stack([hp] * 3, -1)).save(os.path.join(d, "PS_H_%s.png" % name))
    # horizon : couleur de la mer (au fond, la mer rejoint l'horizon)
    hz = np.array(PP.SEA_RGB, np.uint8)
    Image.fromarray(np.broadcast_to(hz, (4, 4, 3)).copy()).save(os.path.join(d, "PS_C_%s_horizon.png" % name))
    if preview_dir:
        lit = c * np.asarray(Image.fromarray(s8).resize((n, n), Image.BILINEAR), dtype=float)[..., None] / 255
        im = Image.fromarray(np.clip(lit, 0, 255).astype(np.uint8)).resize((768, 768), Image.LANCZOS)
        pxl = im.load()
        col = {0: (255, 255, 255), 1: (220, 240, 255), 2: (180, 220, 255), 4: (60, 60, 60), 6: (0, 0, 0), 7: (0, 0, 0)}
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
