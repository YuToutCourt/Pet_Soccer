"""Panda (depuis mis.3DA) et Tigre (depuis pantera.3DA) : nouveaux maillages, mêmes os et mêmes animations.

  python mods/art/tda/make_animal_meshes.py [dossier de sortie] [panda] [tygrys]
  (Python du système avec numpy et Pillow, ou celui de Blender pour les maillages seuls)

- Corps : celui du modèle source, déformé (os épaissis), mêmes UV.
- Tête : celle du modèle source est retirée et remplacée par une tête neuve (headgen.py) : crâne, museau, joues
  fondus en une seule surface, oreilles et yeux en pièces séparées, le tout rattaché à l'os Bip01 Head. Elle a son
  propre dépliage, placé dans la partie de la texture que l'ancienne tête occupait.
- Peinture de la tête : cuite dans heads/<nom>_head.png (RGBA, alpha = zone peinte), que make_team_textures.py
  pose sur toutes les textures de l'équipe (maillots, gardien, public, arbitre).
Sortie : panda.3DA et tygrys.3DA (+ .normals) dans mods/data/Data/Meshes/Animals.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tda  # noqa: E402
import headgen as hg  # noqa: E402
from headgen import Ellipsoid as E, smoothstep as ss, mix  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "game_pristine", "Data", "Meshes", "Animals")
OUT = os.path.join(ROOT, "mods", "data", "Data", "Meshes", "Animals")
HEADS = os.path.join(HERE, "heads")
TEX = 512
MX = np.diag([-1.0, 1.0, 1.0])


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def sym(prims, k):
    """Primitive à droite (x > 0) et son miroir."""
    out = []
    for p in prims:
        out.append((p, k))
        out.append((E(p.c * [-1, 1, 1], p.r, MX @ p.R), k))
    return out


class Shaper:
    """Déformations du corps d'un maillage skinné (pose de liaison), retrait de la tête, pièces ajoutées."""

    def __init__(self, model, bind, mesh, lod=0):
        self.m, self.bind, self.me, self.lod = model, bind, mesh, lod
        self.v = mesh.verts.astype(np.float64).copy()
        self.names = {n.index: n.name for n in model.nodes}
        self.wb = [((int(e["b0"]), float(e["w0"])), (int(e["b1"]), float(e["w1"]))) for e in mesh.skin]
        self.new = []   # pièces neuves (headgen.Piece)
        par = list(range(mesh.V))

        def f(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        for a, b, c in mesh.faces:
            par[f(int(a))] = f(int(b))
            par[f(int(b))] = f(int(c))
        comps = {}
        for i in range(mesh.V):
            comps.setdefault(f(i), []).append(i)
        big = max(comps.values(), key=len)
        self.rigid = [np.array(c) for c in comps.values() if c is not big]

    def weight(self, *names):
        """Poids total des os dont le nom contient l'un des motifs (les deux places du skin additionnées)."""
        w = np.zeros(len(self.v))
        for k, pair in enumerate(self.wb):
            for b, x in pair:
                if any(n in self.names[b] for n in names):
                    w[k] += x
        return w

    def thicken(self, factors):
        """factors : {motif de nom d'os: k} ; section élargie de k autour de l'axe X local de l'os
        (le dernier motif reconnu l'emporte). Un tuple (ky, kz) élargit différemment les deux axes."""
        out = np.zeros_like(self.v)
        for k, pair in enumerate(self.wb):
            p = self.v[k]
            acc, seen = np.zeros(3), {}
            for b, w in pair:
                seen[b] = seen.get(b, 0) + w
            for b, w in seen.items():
                kk = 1.0
                for pat, val in factors.items():
                    if pat in self.names[b]:
                        kk = val
                ky, kz = kk if isinstance(kk, tuple) else (kk, kk)
                s, R, t, _ = self.bind[b]
                l = R.T @ (p - t) / s
                l = np.array([l[0], l[1] * ky, l[2] * kz])
                acc += w * (s * R @ l + t)
            out[k] = acc
        self._set(out)

    def apply(self, fn, mask=None):
        """fn(points (N,3)) -> points ; mask : poids 0..1 par sommet."""
        new = fn(self.v.copy())
        if mask is not None:
            new = self.v + (new - self.v) * mask[:, None]
        self._set(new)

    def _set(self, new):
        for ix in self.rigid:   # petites pièces séparées : déplacées en bloc
            new[ix] = self.v[ix] + (new[ix].mean(0) - self.v[ix].mean(0))
        self.v = new

    def bone(self, name):
        return self.m.node(name).index

    def result(self, head_shape=None):
        me = self.me
        head = self.weight("Bip01 Head")
        faces = me.faces.astype(np.int64)
        keep_f = head[faces].min(1) <= 0.5          # ancienne tête retirée
        faces, tfaces, fmat = faces[keep_f], me.tfaces.astype(np.int64)[keep_f], me.fmat[keep_f]
        used = np.unique(faces)
        remap = -np.ones(me.V, np.int64)
        remap[used] = np.arange(len(used))
        V = self.v[used]
        faces = remap[faces]
        weights = [[(b, w) for b, w in self.wb[i] if w > 0] or [self.wb[i][0]] for i in used]
        if head_shape is not None:   # le cou restant doit être caché dans la tête neuve
            hv = V[head[used] > 0.3]
            d = head_shape.sdf(hv)
            if d.max() > -0.1:
                print(f"  attention : {np.sum(d > -0.1)} sommets du cou affleurent (max {d.max():.2f})")
        uvs = me.uvs.astype(np.float64)
        hb = self.bone("Bip01 Head")
        skin_mat = np.bincount(me.fmat).argmax()    # matériau de la peau (panthère : 1, le 0 est le sifflet)
        for pc in self.new:
            px = pc.uv_pixels().reshape(-1, 2) / TEX
            key = np.round(px, 6)
            uniq, inv = np.unique(key, axis=0, return_inverse=True)
            base_v, base_t = len(V), len(uvs)
            V = np.vstack([V, pc.verts])
            faces = np.vstack([faces, pc.faces + base_v])
            uvs = np.vstack([uvs, uniq])
            tfaces = np.vstack([tfaces, inv.reshape(-1, 3) + base_t])
            fmat = np.concatenate([fmat, np.full(len(pc.faces), skin_mat, np.uint16)])
            weights += [[(hb, 1.0)]] * len(pc.verts)
        norms = tda.vertex_normals(V, faces)
        out = tda.Mesh(V, norms, faces, fmat, tfaces, uvs)
        out.skin = tda.make_skin(V, weights, self.bind)
        return out


# --- réglages communs ------------------------------------------------------------------------------------------------
HEAD_RES = ((28, 16), (16, 9), (10, 6))
EAR_RES = ((10, 6), (8, 5), (6, 3))
EYE_RES = ((8, 5), (6, 4), (5, 3))
HEAD_U = lambda u: u ** 0.8                                 # l'avant de la tête reçoit plus de texels
HEAD_V = lambda v: np.interp(v, [0, 0.72, 1], [0, 0.9, 1])  # le dessous (caché) en reçoit moins


def fur(col, P, N, grain=1.0, seed=0):
    """Variations de fourrure et ombrage doux du dessous."""
    n = hg.fbm(P, 2.2, seed) * 0.7 + hg.noise3(P * [3, 1, 3], 0.45, seed + 7) * 0.3
    col = col * (0.9 + 0.17 * grain * n)[:, None]
    shade = 1 - 0.22 * ss(-0.15, -0.9, N[:, 1])
    return col * shade[:, None]


def eye_paint(R, iris, pupil_r, iris_r, sclera=(0.97, 0.97, 0.95), look=(0.0, 0.05, 1.0)):
    """Œil peint en coordonnées locales de la pièce (z local = vers l'extérieur) ; angles en radians."""
    lk = hg.normalize(np.asarray(look, np.float64) @ R)   # direction du regard, dans le repère de la pièce
    hl = hg.normalize(lk + np.array([-0.35, 0.45, 0.4]))   # reflet en haut, côté intérieur

    def paint(P, N, L):
        d = hg.normalize(L)
        a = np.arccos(np.clip(d @ lk, -1, 1))
        col = np.tile(np.asarray(sclera, np.float64), (len(P), 1))
        col = mix(col, iris, ss(iris_r + 0.04, iris_r - 0.04, a))
        ring = ss(iris_r - 0.12, iris_r - 0.02, a) * ss(iris_r + 0.03, iris_r - 0.02, a)
        col = mix(col, np.asarray(iris) * 0.45, ring)
        col = mix(col, (0.03, 0.03, 0.04), ss(pupil_r + 0.03, pupil_r - 0.03, a))
        h = np.arccos(np.clip(d @ hl, -1, 1))
        col = mix(col, (1, 1, 1), ss(0.2, 0.12, h))
        # paupière : le bord qui rentre dans la tête est sombre
        col = mix(col, (0.05, 0.04, 0.04), ss(0.15, -0.25, d[:, 2]))
        return col
    return paint


def lowered(shape, dy, *points):
    """Descend toute la tête de dy (cou plus court) : primitives et points de repère."""
    off = np.array([0.0, -dy, 0.0])
    for prim, _ in shape.parts:
        prim.c = prim.c + off
    return [np.asarray(q, np.float64) + off for q in points]


def add_head(sh, shape, center, paint, rect, gamma=1.35):
    segs, rings = HEAD_RES[min(sh.lod, 2)]
    pc = hg.radial_piece(shape, center, segs, rings, hg.rect_uv(rect, HEAD_U, HEAD_V, mirror=True), paint, gamma)
    sh.new.append(pc)
    return pc


def add_pair(sh, center, radii, R, res, uv, paint, deform=None):
    """Pièce à droite et son miroir (même îlot de texture)."""
    segs, rings = res[min(sh.lod, 2)]
    shape = hg.Shape([(E(center, radii, R), 0)])
    pc = hg.radial_piece(shape, center, segs, rings, uv, paint, 1.0, R=R, deform=deform)
    sh.new += [pc, pc.mirrored()]
    return pc


# --- Panda ----------------------------------------------------------------------------------------------------------
P_HEAD_RECT = (131, 4, 168, 172)
P_EAR_RECT = (305, 4, 96, 64)
P_EYE_RECT = (405, 4, 64, 44)
PANDA_W = np.array([0.95, 0.94, 0.9])
PANDA_K = np.array([0.075, 0.075, 0.09])
PANDA_DROP = 4.5


def panda_head():
    shape = hg.Shape([
        (E((0, 35.5, -6.0), (15.5, 13.2, 13.5)), 0),                 # crâne
        (E((0, 27.0, -8.5), (13.8, 7.8, 13.8)), 5.0),                 # base, recouvre le cou
        *sym([E((8.6, 29.5, -0.5), (6.6, 5.8, 6.6))], 4.0),          # joues
        (E((0, 29.8, 5.5), (7.0, 5.0, 7.0)), 3.5),                    # museau court
        (E((0, 32.3, 12.0), (3.1, 2.0, 1.8)), 1.2),                   # nez
    ])
    C, nose_c = lowered(shape, PANDA_DROP, (0.0, 35.0, -5.0), (0, 32.3, 12.0))
    eye_p, eye_n = shape.surface(C, (0.40, 0.13, 1.0))
    ear_p, ear_n = shape.surface(C, (0.66, 0.74, -0.18))
    return shape, C, eye_p, eye_n, ear_p, ear_n, nose_c


def panda(sh):
    shape, C, eye_p, eye_n, ear_p, ear_n, nose_c = panda_head()
    up = np.array([0, PANDA_DROP, 0])   # la peinture est décrite avant la descente de la tête

    def paint(P, N, L):
        P = P + up
        x, y, z = P.T
        ax = np.abs(x)
        Q = np.stack([ax, y, z], 1)
        e = eye_p + up
        # taches des yeux : rond autour de l'œil prolongé en goutte vers le bas et l'extérieur
        d1 = hg.ell(Q, e + (0.2, -0.4, -0.6), (4.1, 4.7, 4.6))
        d2 = hg.ell(Q, e + (1.9, -3.9, -1.6), (3.3, 3.8, 4.4), hg.rot_z(0.45))
        patch = ss(1.06, 0.94, np.minimum(d1, d2))
        col = np.tile(PANDA_W, (len(P), 1))
        col = mix(col, (0.97, 0.95, 0.89), ss(1.2, 0.8, hg.ell(Q, (0, 29.6, 7.5), (7.5, 5.5, 6))))  # museau
        col = mix(col, PANDA_K, patch)
        # nez noir, reflet
        nc = nose_c + up
        nose = ss(1.05, 0.92, hg.ell(Q, nc + (0, 0.1, 0.2), (3.3, 2.25, 2.4)))
        col = mix(col, PANDA_K, nose)
        col = mix(col, (0.55, 0.55, 0.6), ss(1.0, 0.5, hg.ell(Q, nc + (0.9, 1.0, 1.4), (1.0, 0.5, 0.8))))
        # bouche
        p2 = np.stack([ax, y], 1)
        ny = nc[1]
        m = hg.poly_dist(p2, [(0, ny - 2.0), (0, ny - 3.5)])
        m = np.minimum(m, hg.poly_dist(p2, [(0, ny - 3.5), (1.3, ny - 4.3), (2.7, ny - 3.8), (3.3, ny - 3.2)]))
        col = mix(col, (0.18, 0.16, 0.17), ss(0.38, 0.2, m) * ss(7.5, 9.5, z))
        return fur(col, P, N, 1.0 - 0.6 * patch)

    head = add_head(sh, shape, C, paint, P_HEAD_RECT)

    # oreilles : disques ronds et épais, noirs
    Rr = hg.frame(hg.normalize(ear_n * 0.45 + np.array([0.12, 0.1, 1.0])))
    ear_c = ear_p + ear_n * 1.4

    def ear_paint(P, N, L):
        col = np.tile(PANDA_K * 1.05, (len(P), 1))
        inner = ss(0.85, 0.6, np.hypot(L[:, 0] / 5.6, L[:, 1] / 5.6)) * ss(0.0, 0.8, L[:, 2])
        col = mix(col, PANDA_K * 1.7, inner * 0.5)
        return fur(col, P, N, 0.5, 3)
    add_pair(sh, ear_c, (5.7, 5.7, 2.5), Rr, EAR_RES, hg.rect_uv(P_EAR_RECT, mirror=False), ear_paint)

    # yeux : petits, brillants, dans les taches
    Re = hg.frame(eye_n)
    add_pair(sh, eye_p - eye_n * 0.55, (1.9, 2.15, 1.3), Re, EYE_RES, hg.rect_uv(P_EYE_RECT, mirror=False),
             eye_paint(Re, iris=(0.22, 0.13, 0.08), pupil_r=0.5, iris_r=0.78))

    # corps rond, membres plus dodus
    sh.thicken({"Pelvis": 1.25, "Spine": 1.25, "Spine1": 1.2, "Neck": 1.45,
                "UpperArm": 1.25, "Forearm": 1.2, "Thigh": 1.25, "Calf": 1.18})
    belly = sh.weight("Spine", "Pelvis") * (1 - sh.weight("Head"))

    def tummy(p):
        y = p[:, 1]
        t = smooth(1 - np.abs(y + 14.0) / 16.0)
        front = smooth((p[:, 2] + 6.0) / 10.0)
        p[:, 2] += 4.5 * t * front
        return p
    sh.apply(tummy, belly)
    return shape


# --- Tigre ----------------------------------------------------------------------------------------------------------
T_HEAD_RECT = (4, 32, 163, 172)
T_EAR_RECT = (178, 38, 96, 62)
T_EYE_RECT = (280, 38, 64, 44)
TIGER_O = np.array([0.97, 0.36, 0.04])
TIGER_W = np.array([1.0, 0.98, 0.92])
TIGER_K = np.array([0.07, 0.04, 0.03])
TIGER_DROP = 3.5


def tiger_head():
    tufts = [E((14.6, 27.0, 0.0), (4.4, 2.3, 3.3), hg.rot_z(-0.35)),
             E((13.9, 23.6, 0.6), (4.0, 2.2, 3.1), hg.rot_z(-0.8)),
             E((11.4, 20.9, 1.6), (3.5, 2.0, 2.9), hg.rot_z(-1.15))]
    shape = hg.Shape([
        (E((0, 31.0, -1.5), (12.2, 10.0, 11.5)), 0),                  # crâne
        (E((0, 25.0, -2.5), (9.5, 6.0, 9.5)), 4.0),                    # base, recouvre le cou
        (E((0, 33.5, 3.5), (9.5, 6.5, 7.0)), 4.0),                     # front large
        *sym([E((8.6, 26.5, 1.5), (7.2, 6.0, 7.0))], 3.5),            # joues
        *sym(tufts, 1.6),                                              # collerette de joues
        (E((0, 30.5, 7.5), (5.0, 4.2, 7.5)), 3.0),                     # chanfrein
        *sym([E((3.4, 27.0, 11.8), (4.4, 3.6, 4.0))], 2.5),           # coussinets des moustaches
        (E((0, 23.3, 8.5), (4.0, 2.6, 4.6)), 2.5),                     # menton
        (E((0, 29.6, 15.0), (2.5, 1.7, 1.7)), 1.0),                    # truffe
        *sym([E((4.8, 34.6, 7.6), (3.4, 1.8, 3.0))], 2.0),            # arcades
    ])
    C, nose_c = lowered(shape, TIGER_DROP, (0.0, 30.0, 0.0), (0, 29.6, 15.0))
    eye_p, eye_n = shape.surface(C, (0.37, 0.24, 1.0))
    ear_p, ear_n = shape.surface(C, (0.55, 0.8, -0.25))
    return shape, C, eye_p, eye_n, ear_p, ear_n, nose_c


def tiger(sh):
    shape, C, eye_p, eye_n, ear_p, ear_n, nose_c = tiger_head()
    up = np.array([0, TIGER_DROP, 0])   # la peinture est décrite avant la descente de la tête
    e, nc, C0 = eye_p + up, nose_c + up, C + up

    def paint(P, N, L):
        P = P + up
        x, y, z = P.T
        ax = np.abs(x)
        Q = np.stack([ax, y, z], 1)
        col = np.tile(TIGER_O, (len(P), 1))
        col = mix(col, TIGER_O * [1.0, 1.25, 1.6], ss(29, 22, y) * 0.35)
        # blanc : coussinets, menton, dessous de la mâchoire, collerette basse, taches au-dessus des yeux
        white = ss(1.08, 0.92, hg.ell(Q, (3.3, 26.8, 12.0), (5.6, 4.6, 5.8)))
        white = np.maximum(white, ss(1.1, 0.9, hg.ell(Q, (0, 23.5, 8.0), (5.6, 3.8, 6.5))))
        white = np.maximum(white, ss(-0.2, -0.6, N[:, 1]) * ss(-4, 2, z))
        white = np.maximum(white, ss(26.5, 23.5, y + 0.25 * z) * ss(7.0, 10.0, ax))
        white = np.maximum(white, ss(1.1, 0.85, hg.ell(Q, e + (0.4, 3.3, -0.6), (2.3, 1.3, 2.2))))
        col = mix(col, TIGER_W, white)
        # rayures
        K = np.zeros(len(P))
        p2 = np.stack([ax, y], 1)
        front = ss(2.0, 5.0, z)
        K = np.maximum(K, ss(0.75, 0.45, hg.poly_dist(p2, [(0, 39.5), (0, 37.6)])) * front)             # front
        for dx in (2.4,):
            K = np.maximum(K, ss(0.6, 0.35, hg.poly_dist(p2, [(dx - 0.3, 40.5), (dx + 0.2, 38.8), (dx - 0.1, 37.4)])) * front)
        K = np.maximum(K, ss(0.55, 0.3, hg.poly_dist(p2, [(4.4, 39.6), (5.6, 38.6), (6.2, 37.5)])) * front)
        # dessus et arrière : rayures le long des méridiens
        r = P - C0
        th = np.arccos(np.clip(r[:, 1] / np.linalg.norm(r, axis=1), -1, 1))
        ph = np.abs(np.arctan2(r[:, 0], r[:, 2]))
        wav = ph * 6.5 + 0.9 * np.sin(th * 3.0) + 1.2 * hg.fbm(Q, 6, 5)
        band = np.cos(wav)
        thr = 0.45 + 0.5 * ss(1.2, 2.2, th) + 0.25 * ss(1.3, 0.6, ph)
        K = np.maximum(K, ss(thr, thr + 0.12, band) * ss(0.65, 1.0, ph) * ss(2.25, 1.6, th))
        # joues : deux bandes horizontales de la collerette vers l'œil
        for y0, w in ((29.8, 0.8), (26.9, 0.75)):
            yy = y - (y0 - 0.22 * (z - 2.0) + 0.4 * np.sin(z * 0.6))
            taper = ss(9.0, 3.0, z) * ss(6.5, 9.5, ax)
            K = np.maximum(K, ss(w * taper, w * taper - 0.3, np.abs(yy)) * (taper > 0.05))
        # contour et trait de l'œil
        K = np.maximum(K, ss(1.1, 0.95, hg.ell(Q, e, (3.6, 2.8, 3.0))))
        K = np.maximum(K, ss(1.05, 0.9, hg.ell(Q, e + (2.6, -0.9, -2.2), (2.6, 0.55, 1.6), hg.rot_z(0.35))))
        col = mix(col, TIGER_K, K * (1 - 0.85 * white))
        # truffe rose bordée de sombre, bouche
        nose = ss(1.08, 0.94, hg.ell(Q, nc + (0, 0.2, 0.3), (2.9, 2.0, 2.3)))
        col = mix(col, TIGER_K, nose)
        col = mix(col, (0.86, 0.47, 0.45), nose * ss(1.0, 0.75, hg.ell(Q, nc + (0, 0.45, 0.4), (2.5, 1.5, 2.2))))
        ny = nc[1]
        m = hg.poly_dist(p2, [(0, ny - 1.6), (0, ny - 3.1)])
        m = np.minimum(m, hg.poly_dist(p2, [(0, ny - 3.1), (1.4, ny - 4.0), (3.0, ny - 3.8), (4.4, ny - 3.0)]))
        col = mix(col, TIGER_K, ss(0.36, 0.2, m) * ss(9.0, 11.0, z))
        # points des moustaches
        for px, py in ((2.4, 27.6), (3.8, 27.9), (5.0, 27.3), (3.0, 26.3), (4.4, 26.4)):
            col = mix(col, (0.35, 0.25, 0.2), ss(0.42, 0.25, np.hypot(ax - px, y - py)) * ss(8.0, 11.0, z))
        return fur(col, P, N, 1.0 - 0.5 * K, 11)

    add_head(sh, shape, C, paint, T_HEAD_RECT)

    # oreilles : triangles arrondis, intérieur blanc, dos noir avec tache blanche
    Rr = hg.frame(hg.normalize(ear_n * 0.35 + np.array([0.25, 0.05, 1.0])))
    ear_c = ear_p + ear_n * 1.1
    rx, ry = 4.0, 4.6

    def tri(L):
        t = np.clip((L[:, 1] / ry + 1) / 2, 0, 1)
        L = L.copy()
        L[:, 0] *= 1 - 0.6 * t ** 1.6
        L[:, 1] += 0.6 * t
        return L

    def ear_paint(P, N, L):
        col = np.tile(TIGER_O, (len(P), 1))
        rim = np.hypot(L[:, 0] / rx, (L[:, 1] + 0.6) / ry)
        front = ss(-0.2, 0.4, L[:, 2])
        col = mix(col, TIGER_W, front * ss(0.8, 0.6, rim))
        back = 1 - front
        col = mix(col, TIGER_K, back * ss(0.35, 0.5, rim))
        col = mix(col, TIGER_W, back * ss(0.35, 0.22, np.hypot(L[:, 0] / rx, (L[:, 1] + 0.4) / ry)))
        return fur(col, P, N, 0.6, 13)
    add_pair(sh, ear_c, (rx, ry, 1.5), Rr, EAR_RES, hg.rect_uv(T_EAR_RECT, mirror=False), ear_paint, deform=tri)

    # yeux en amande, ambre, inclinés (coin extérieur plus haut)
    Re = hg.frame(eye_n) @ hg.rot_z(0.22)
    add_pair(sh, eye_p - eye_n * 0.45, (3.0, 2.2, 1.4), Re, EYE_RES, hg.rect_uv(T_EYE_RECT, mirror=False),
             eye_paint(Re, iris=(0.95, 0.66, 0.1), pupil_r=0.3, iris_r=0.62, sclera=(0.99, 0.97, 0.9)))

    sh.thicken({"Neck": 3.2, "Neck1": 3.1, "Neck2": 2.8,
                "Pelvis": 1.15, "Spine": 1.25, "Spine1": 1.3, "Clavicle": 1.4,
                "UpperArm": 1.6, "Forearm": 1.5, "Hand": 1.1,
                "Thigh": 1.45, "Calf": 1.45, "Tail": 2.0})
    return shape


SPECS = {
    "panda": ("mis", panda, []),
    "tygrys": ("pantera", tiger, ["Oko_l_0", "Oko_p_0", "Oko_l_1", "Oko_p_1", "Oko_l_2", "Oko_p_2"]),
}


def used_mask(model):
    """Texels utilisés par le reste du maillage (toutes LOD), élargis de 3 px."""
    from PIL import Image, ImageDraw, ImageFilter
    names = {n.index: n.name for n in model.nodes}
    im = Image.new("L", (TEX, TEX), 0)
    d = ImageDraw.Draw(im)
    for n in model.skinned():
        me = n.mesh
        hw = np.array([sum(w for b, w in ((e["b0"], e["w0"]), (e["b1"], e["w1"])) if "Bip01 Head" in names[int(b)])
                       for e in me.skin])
        keep = hw[me.faces].min(1) <= 0.5
        for fi in np.nonzero(keep)[0]:
            d.polygon([tuple(me.uvs[int(k)] * TEX) for k in me.tfaces[fi]], fill=255, outline=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(7))) > 0


def build(name, out_dir, paint=True):
    src, fn, hide = SPECS[name]
    m = tda.Model(os.path.join(SRC, src + ".3DA"))
    bind = m.bind_matrices()
    for h in hide:
        m.collapse_static(h)
    new, lod0 = {}, None
    for lod, n in enumerate(m.skinned()):
        sh = Shaper(m, bind, n.mesh, lod)
        shape = fn(sh)
        new[n.name] = sh.result(shape if lod == 0 else None)
        if lod == 0:
            lod0 = sh
    data, nrm = m.replace_meshes(new, bind)
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, name + ".3DA")
    open(p, "wb").write(data)
    open(p + ".normals", "wb").write(nrm)
    print(f"{p}: {len(data)} octets, LOD {[x.V for x in new.values()]} sommets, {[x.F for x in new.values()]} faces")
    if paint:
        from PIL import Image
        img = hg.bake(lod0.new, TEX)
        clash = (img[..., 3] > 0) & used_mask(m)
        if clash.any():
            print(f"  attention : {clash.sum()} texels de la tête empiètent sur le reste du dépliage")
        img[..., 3] *= ~clash
        os.makedirs(HEADS, exist_ok=True)
        hp = os.path.join(HEADS, name + "_head.png")
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(hp)
        print(f"  peinture : {hp}")
    return p


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    which = sys.argv[2:] or list(SPECS)
    for nm in which:
        build(nm, out)
