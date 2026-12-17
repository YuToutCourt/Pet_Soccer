"""Stade de l'Éléphant, refait le 2026-12-17 : savane, kopje de granit, point d'eau, camp de safari.

Part de la map des Girafes (Zyrafy) pour garder le terrain, les buts et les points de départ ; le terrain y est au
niveau 0 : la mare est un objet (elephant_props.py), posé dans une cuvette au niveau du terrain.
Neuf : relief (savane plate, escarpement lointain, butte du kopje), forêt (baobabs, acacias en parasol,
termitières, herbes hautes, buissons, blocs de granit), objets (kopje, mare, portique du camp, cases, tour de guet,
statues d'éléphants), sol repeint.
"""
import math
import os

import numpy as np
from PIL import Image

import paint_stadiums as P
import stadium_panda as SP
import elephant_props as EP

TERRAIN = 15000.0
HSCALE = 700.0
FIELD_H = 0.0
GROUND = 22.0
WATER_Y = 12.0

smooth = SP.smooth
poisson = SP.poisson


class Layout:
    def __init__(self, rect):
        xmin, xmax, zmin, zmax = rect
        self.rect = rect
        L = zmax - zmin
        self.L = L
        self.zc = zc = (zmin + zmax) / 2
        self.gate = (xmax + 720.0, zc)
        self.kopje = (xmax + 2750.0, zc - 0.10 * L)
        self.pond = (xmax + 1750.0, zmin + 0.14 * L, 560.0, 690.0)
        self.huts = [(xmax + 1500.0, zmin + 0.80 * L), (xmax + 1950.0, zmin + 0.90 * L), (xmax + 1350.0, zmax + 300.0)]
        self.tower = (xmax + 1050.0, zmin + 0.66 * L)
        self.camp = (xmax + 1650.0, zmin + 0.86 * L)

    def pond_e(self, X, Z):
        cx, cz, rx, rz = self.pond
        return np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)

    def trail_d(self, X, Z):
        gx, gz = self.gate
        out = None
        for (bx, bz) in (self.camp, (self.pond[0] - 300, self.pond[1] + 500), self.kopje):
            ax, az = gx + 150, gz
            vx, vz = bx - ax, bz - az
            t = np.clip(((X - ax) * vx + (Z - az) * vz) / (vx * vx + vz * vz), 0, 1)
            d = np.hypot(X - (ax + t * vx) - 70 * np.sin(t * 6), Z - (az + t * vz))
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
    H = GROUND + 16 * (P.noise(n, 8, rng) - 0.5)
    # escarpement lointain au fond et derrière les buts
    H = np.maximum(H, GROUND + 380 * smooth((X - (xmax + 3900 + 500 * (nz - 0.5))) / 1800))
    dz = np.maximum(zmin - Z, Z - zmax)
    H = np.maximum(H, GROUND + 260 * smooth((dz - 3000 - 500 * (nx - 0.5)) / 2000) * smooth((X - xmin + 1500) / 1500))
    # douces ondulations
    H = H + 30 * (nx - 0.5) * smooth((np.hypot(X - 7500, Z - 7500) - 3500) / 2000)
    # butte du kopje
    kx, kz = lay.kopje
    H = np.maximum(H, GROUND + 60 * smooth((900 - np.hypot(X - kx, Z - kz)) / 600))
    # mare : cuvette au niveau du terrain, berge de boue un peu relevée
    e = lay.pond_e(X, Z)
    H = np.where(e < 1.5, np.maximum(H, GROUND + 14 * smooth(1 - np.abs(e - 1.12) / 0.3)), H)
    H = np.where(e < 1.0, np.minimum(H, FIELD_H), H)
    fd = np.hypot(np.maximum(np.maximum(xmin - X, X - xmax), 0), np.maximum(np.maximum(zmin - Z, Z - zmax), 0))
    wf = smooth((fd - 300) / 500)
    return FIELD_H * (1 - wf) + np.maximum(H, 0) * wf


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
    meshes = {n: EP.mesh(n) for n in EP.PROPS}

    def put(name, x, z, yaw=0.0, size=1.0, y=None, dy=0.0):
        return b.add_new(name, meshes[name], x, z, yaw=yaw, size=size, y=y, dy=dy)

    zc = lay.zc
    gx, gz = lay.gate
    put("ElephantPorte", gx, gz, yaw=0, size=1.15)
    kx, kz = lay.kopje
    put("ElephantKopje", kx, kz, yaw=15, size=1.35)
    cx, cz, rx, rz = lay.pond
    put("ElephantMare", cx, cz, yaw=0, size=1.08, y=WATER_Y)
    for (x, z) in lay.huts:
        put("ElephantCase", x, z, yaw=rng.uniform(-20, 20), size=1.0)
    tx, tz = lay.tower
    put("ElephantTour", tx, tz, yaw=0, size=1.0)

    def field_d(x, z):
        return math.hypot(max(xmin - x, x - xmax, 0), max(zmin - z, z - zmax, 0))

    clear = [(gx, gz, 560), (kx, kz, 950), (tx, tz, 300)]
    clear += [(x, z, 380) for (x, z) in lay.huts]
    clear += [(xmax + 450, zc + s * 640, 260) for s in (-1, 1)]

    def free(x, z, r=0.0):
        X_, Z_ = np.float64(x), np.float64(z)
        if lay.pond_e(X_, Z_) < 1.25 + r / 500:
            return False
        if lay.trail_d(X_, Z_) < 80 + r * 0.5:
            return False
        for (ox, oz, rr) in clear:
            if (x - ox) ** 2 + (z - oz) ** 2 < (rr + r) ** 2:
                return False
        return True

    def camera_far(x, z):
        """Côté caméra : seulement loin du terrain."""
        return x > xmin - 200 or field_d(x, z) > 2600

    inst = []
    baob = poisson(rng, 30, 1000, lambda x, z: 1.0 if free(x, z, 250) and field_d(x, z) > 1100 and camera_far(x, z)
                   else 0.0, (0, 15000, 0, 15000))
    for (x, z) in baob:
        inst.append((0, x, z, rng.uniform(0, 360), rng.uniform(1.0, 1.5), 1.0))
    acc = poisson(rng, 110, 650, lambda x, z: 1.0 if free(x, z, 200) and field_d(x, z) > 850 and camera_far(x, z)
                  else 0.0, (0, 15000, 0, 15000), existing=baob)
    for (x, z) in acc:
        inst.append((1 if rng.random() < 0.6 else 2, x, z, rng.uniform(0, 360), rng.uniform(0.9, 1.3), 1.0))
    # acacias autour de la mare
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.5
        x, z = cx + (rx + 450) * math.cos(a), cz + (rz + 450) * math.sin(a)
        if math.cos(a) > -0.3 and free(x, z):
            inst.append((1, x, z, rng.uniform(0, 360), rng.uniform(1.0, 1.3), 1.0))
    term = poisson(rng, 40, 700, lambda x, z: 0.8 if free(x, z, 100) and field_d(x, z) > 700 and camera_far(x, z)
                   else 0.0, (0, 15000, 0, 15000), existing=baob + acc)
    for (x, z) in term:
        inst.append((3, x, z, rng.uniform(0, 360), rng.uniform(0.7, 1.4), 1.0))
    bushes = poisson(rng, 120, 450, lambda x, z: 0.6 if free(x, z, 60) and field_d(x, z) > 600 and
                     (x > xmin or field_d(x, z) > 1200) else 0.0, (0, 15000, 0, 15000), existing=baob + acc + term)
    for (x, z) in bushes:
        inst.append((5, x, z, rng.uniform(0, 360), rng.uniform(0.8, 1.4), 1.0))
    # blocs de granit : autour du kopje et épars
    rocks = []
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(950, 1500)
        x, z = kx + r * math.cos(a), kz + r * math.sin(a)
        if free(x, z) and field_d(x, z) > 900:
            rocks.append((x, z))
            inst.append((6, x, z, rng.uniform(0, 360), rng.uniform(0.9, 1.8), 1.0))
    # herbes hautes : nappes denses (bruit), basses côté caméra
    gn = P.noise(129, 6, rng)

    def acc_grass(x, z):
        if field_d(x, z) < 420 or not free(x, z, -60):
            return 0.0
        g = gn[min(128, int(z / TERRAIN * 128)), min(128, int(x / TERRAIN * 128))]
        return float(np.clip((g - 0.35) / 0.3, 0, 1))
    grass = poisson(rng, 1800, 150, acc_grass, (0, 15000, 0, 15000), existing=baob + acc + term + bushes + rocks)
    for (x, z) in grass:
        sc = rng.uniform(1.2, 2.0) if camera_far(x, z) else rng.uniform(0.8, 1.1)
        inst.append((4, x, z, rng.uniform(0, 360), sc, 1.0))

    def radius(m):
        P_ = np.array(m.p)
        return float(np.linalg.norm(P_, axis=1).max() * 1.1)
    vnames = ("ElephantBaobab", "ElephantAcacia", "ElephantAcaciaB", "ElephantTermitiere", "ElephantHerbe",
              "ElephantBuisson", "ElephantRochers")
    vmeshes = [(".\\Data\\Meshes\\Objects\\%s.3DA" % n, radius(meshes[n])) for n in vnames]
    count = b.set_vegetation(vmeshes, inst)
    b.trees = [(s, x, z, sc) for (s, x, z, _, sc, _) in inst]

    def keep(x, z):
        X_, Z_ = np.float64(x), np.float64(z)
        if lay.pond_e(X_, Z_) < 1.15 or lay.trail_d(X_, Z_) < 90:
            return False
        for (hx, hz) in lay.huts:
            if (x - hx) ** 2 + (z - hz) ** 2 < 330 ** 2:
                return False
        return True
    kept, dropped = b.update_grass_sprites(keep)
    print("   éléphant : %d instances (baobabs %d, acacias %d, termitières %d, buissons %d, herbes %d), touffes %d / %d"
          % (count, len(baob), len(acc), len(term), len(bushes), len(grass), kept, dropped))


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
    w_out = P.outside(n, rect, margin=260, feather=300)
    n1, n2, n3 = P.noise(n, 10, rng), P.noise(n, 40, rng), P.noise(n, 160, rng, 2)
    # herbe sèche dorée, plaques plus vertes et plaques de terre rouge
    savanna = np.array([204, 174, 104])[None, None, :] * (0.88 + 0.2 * n1[..., None]) * (0.94 + 0.1 * n2[..., None])
    c = savanna
    c = P.mix(c, np.array([150, 150, 84])[None, None, :] * (0.9 + 0.2 * n2[..., None]), np.clip((n1 - 0.6) / 0.12, 0, 1) * 0.55)
    red = np.array([182, 108, 64])[None, None, :] * (0.85 + 0.25 * n3[..., None])
    c = P.mix(c, red, np.clip((0.33 - n1) / 0.1, 0, 1) * 0.6)
    # verdure autour de la mare, boue, eau
    e = lay.pond_e(X, Z)
    c = P.mix(c, np.array([124, 140, 72])[None, None, :] * (0.9 + 0.2 * n2[..., None]), np.clip((2.2 - e) / 0.8, 0, 1) * 0.7)
    c = P.mix(c, np.array([112, 84, 58])[None, None, :] * (0.85 + 0.25 * P.noise(n, 300, rng, 1)[..., None]),
              np.clip((1.35 - e) / 0.2, 0, 1))
    c = P.mix(c, np.array([62, 98, 92])[None, None, :], np.clip((1.02 - e) / 0.08, 0, 1))
    # pistes de terre rouge
    td = lay.trail_d(X, Z)
    c = P.mix(c, np.array([176, 104, 62])[None, None, :] * (0.9 + 0.15 * n2[..., None]), P.soft((td < 95).astype(float), 3))
    # sol battu du camp, granit sous le kopje
    cxm, czm = lay.camp
    c = P.mix(c, np.array([184, 128, 80])[None, None, :] * (0.9 + 0.15 * n2[..., None]),
              P.soft((np.hypot(X - cxm, Z - czm) < 700 + 120 * (n1 - 0.5)).astype(float), 6) * 0.8)
    kx, kz = lay.kopje
    c = P.mix(c, np.array([168, 146, 124])[None, None, :] * (0.85 + 0.25 * n2[..., None]),
              P.soft((np.hypot(X - kx, Z - kz) < 900).astype(float), 8) * 0.8)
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
    shade = 255 * np.clip(0.84 + 0.5 * (lam - flat), 0.6, 1.0)
    Xs, Zs = P.grid(ns)
    tsh = np.zeros((ns, ns))
    for s, x, z, sc in b.trees:
        r = {0: 260, 1: 380, 2: 260, 3: 90, 5: 90, 6: 140}.get(s)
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
    shade = P.shadow_blobs(shade, [(m, x, z) for (m, x, z) in b.added if m != "ElephantMare"], ns)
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
    hz = np.clip(border.mean(axis=0) * 0.95, 0, 255).astype(np.uint8)
    Image.fromarray(np.broadcast_to(hz, (4, 4, 3)).copy()).save(os.path.join(d, "PS_C_%s_horizon.png" % name))
    if preview_dir:
        lit = c * np.asarray(Image.fromarray(s8).resize((n, n), Image.BILINEAR), dtype=float)[..., None] / 255
        im = Image.fromarray(np.clip(lit, 0, 255).astype(np.uint8)).resize((768, 768), Image.LANCZOS)
        pxl = im.load()
        col = {0: (120, 90, 70), 1: (40, 100, 30), 2: (60, 130, 40), 3: (190, 90, 50), 6: (90, 90, 90)}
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
