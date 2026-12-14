"""Panda (depuis mis.3DA), Tigre (pantera.3DA), Pingouin (kurczak.3DA) et Éléphant (Byk.3DA) : nouveaux maillages,
mêmes os et mêmes animations.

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


def add_pair(sh, center, radii, R, res, uv, paint, deform=None, flat=False):
    """Pièce à droite et son miroir (même îlot de texture). flat : ellipsoïde construit directement (sphère
    étirée) au lieu du lancer de rayons, qui rate le bord des pièces très plates (oreilles de l'éléphant)."""
    segs, rings = res[min(sh.lod, 2)]
    if flat:
        k = np.asarray(radii, np.float64)
        shape = hg.Shape([(E(center, (1.0, 1.0, 1.0), R), 0)])
        pc = hg.radial_piece(shape, center, segs, rings, uv, paint, 1.0, R=R,
                             deform=lambda L: deform(L * k) if deform is not None else L * k)
    else:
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


# --- pièces en tube (trompe) -------------------------------------------------------------------------------------------
def tube_piece(curve, radius, segs, rings, uvfun, paint, side=(1.0, 0.0, 0.0)):
    """Tube fermé le long de curve(t), t dans [0, 1], de rayon radius(t), dans le plan perpendiculaire à side.
    Même grille (θ, φ) que radial_piece : θ = π t le long du tube, φ = 0 vers l'avant de la courbe.
    Coordonnées locales (sin φ, t, cos φ)."""
    dirs, faces, corners = hg.latlong(segs, rings)
    th = np.arccos(np.clip(dirs[:, 1], -1, 1))
    ph = np.arctan2(dirs[:, 0], dirs[:, 2])
    t = th / np.pi
    side = hg.normalize(np.asarray(side, np.float64))
    C = np.array([curve(x) for x in t])
    T = hg.normalize(np.array([np.asarray(curve(min(x + 1e-3, 1.0))) - curve(max(x - 1e-3, 0.0)) for x in t]))
    F = hg.normalize(np.cross(side, T))
    X = hg.normalize(np.cross(T, F))
    cap = np.clip(np.sin(np.pi * t) * 3.0, 0, 1) ** 0.5
    r = np.array([radius(x) for x in t]) * cap
    verts = C + r[:, None] * (np.cos(ph)[:, None] * F + np.sin(ph)[:, None] * X)
    local = np.stack([np.sin(ph), t, np.cos(ph)], 1)
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    n = np.cross(b - a, c - a)
    tc = t[faces].mean(1)
    cc = np.array([curve(x) for x in tc])
    if (np.einsum("ij,ij->i", n, (a + b + c) / 3 - cc) < 0).mean() > 0.5:
        faces, corners = faces[:, [0, 2, 1]], corners[:, [0, 2, 1]]
    return hg.Piece(verts, faces, local, corners, uvfun, paint)


def part_weights(model, mesh):
    """(V,3) : poids des bras, des jambes, des pieds (os des deux côtés additionnés), pour la peinture du corps."""
    names = {n.index: n.name for n in model.nodes}
    out = np.zeros((mesh.V, 4))
    groups = (("Clavicle", "UpperArm", "Forearm", "Hand", "Finger"), ("Thigh", "Calf", "Foot", "Toe"), ("Foot", "Toe"),
              ("Ponytail", "Tail"))
    for i, e in enumerate(mesh.skin):
        for b, w in ((e["b0"], e["w0"]), (e["b1"], e["w1"])):
            for k, g in enumerate(groups):
                if any(x in names[int(b)] for x in g):
                    out[i, k] += w
    return out


def body_bake(model, paint, shapers):
    """Peinture du corps (hors tête) cuite depuis la pose de liaison des maillages déformés (shapers, du plus
    grossier au plus fin : le plus fin l'emporte ; les niveaux grossiers couvrent les texels que lui n'utilise pas,
    sinon la couleur du modèle d'origine y reste). Chaque texel reçoit paint(P, N, L), L = poids (bras, jambes,
    pieds). Renvoie une image RGBA."""
    names = {n.index: n.name for n in model.nodes}
    pcs = []
    for sh in shapers:
        me = sh.me
        hw = np.array([sum(w for b, w in ((e["b0"], e["w0"]), (e["b1"], e["w1"])) if "Bip01 Head" in names[int(b)])
                       for e in me.skin])
        keep = hw[me.faces].min(1) <= 0.5
        W = part_weights(model, me)
        pc = hg.Piece(sh.v, me.faces[keep].astype(np.int64), W[:, :3],
                      me.uvs.astype(np.float64)[me.tfaces[keep].astype(np.int64)] * TEX, lambda c: c, None)
        pc.paint = paint
        pcs.append(pc)
    return hg.bake(pcs, TEX)


def kit_zone_bake(model, bones):
    """Texels où un maillot peut se trouver (os de `bones`) : image RGBA, rouge = poids de ces os."""
    me = max(model.skinned(), key=lambda n: n.mesh.V).mesh
    names = {n.index: n.name for n in model.nodes}
    w = np.array([sum(x for b, x in ((e["b0"], e["w0"]), (e["b1"], e["w1"])) if any(k in names[int(b)] for k in bones))
                  for e in me.skin])
    loc = np.stack([w, w, w], 1)
    pc = hg.Piece(me.verts.astype(np.float64), me.faces.astype(np.int64), loc,
                  me.uvs.astype(np.float64)[me.tfaces.astype(np.int64)] * TEX, lambda c: c, lambda P, N, L: L)
    return hg.bake([pc], TEX)


# --- Pingouin (sur kurczak.3DA, la poule) -----------------------------------------------------------------------------
G_HEAD_RECT = (3, 3, 168, 150)
G_EYE_RECT = (200, 134, 66, 46)
G_K = np.array([0.075, 0.085, 0.12])      # noir bleuté
G_W = np.array([0.97, 0.97, 0.95])
G_Y = np.array([1.0, 0.74, 0.16])         # taches des joues (manchot empereur)
G_O = np.array([0.98, 0.52, 0.12])        # bec et pattes
G_DROP = 6.5                              # tête descendue : pas de cou entre le maillot et la tête


def penguin_head():
    shape = hg.Shape([
        (E((0, 17.0, -8.2), (8.4, 7.6, 8.0)), 0),                    # crâne rond
        (E((0, 10.5, -8.8), (7.8, 6.5, 7.6)), 3.5),                   # base, recouvre le cou
        *sym([E((4.6, 14.2, -4.2), (4.0, 3.6, 4.0))], 2.5),          # joues
        (E((0, 14.6, 0.4), (2.0, 1.5, 3.9)), 0.9),                    # bec
    ])
    C, = lowered(shape, G_DROP, (0.0, 15.0, -8.4))
    eye_p, eye_n = shape.surface(C, (0.36, 0.30, 1.0))
    return shape, C, eye_p, eye_n


def penguin(sh):
    shape, C, eye_p, eye_n = penguin_head()
    up = np.array([0, G_DROP, 0])   # la peinture est décrite avant la descente de la tête
    e0 = eye_p + up

    def paint(P, N, L):
        P = P + up
        x, y, z = P.T
        ax = np.abs(x)
        Q = np.stack([ax, y, z], 1)
        col = np.tile(G_K, (len(P), 1))
        # visage blanc en cœur sous les yeux, gorge blanche
        face = ss(1.08, 0.92, hg.ell(Q, (0, 12.8, -2.6), (6.4, 4.2, 5.6)))
        face = np.maximum(face, ss(1.08, 0.92, hg.ell(Q, e0 + (0.3, -1.0, -0.8), (3.5, 3.3, 3.5))))
        face = np.maximum(face, ss(-0.1, 0.3, N[:, 2]) * ss(12.5, 10.5, y))
        col = mix(col, G_W, face)
        # taches jaune orangé sur les côtés de la tête
        patch = ss(1.1, 0.85, hg.ell(Q, (7.2, 12.4, -9.6), (2.6, 4.0, 3.6), hg.rot_x(0.35)))
        col = mix(col, G_Y, patch)
        # bec orange, pointe plus sombre, trait de la bouche
        beak = ss(1.06, 0.9, hg.ell(Q, (0, 14.6, 0.6), (2.4, 1.8, 4.5)))
        bc = mix(G_O, G_O * [0.7, 0.45, 0.4], ss(2.0, 4.6, z))
        col = mix(col, bc, beak)
        col = mix(col, (0.15, 0.07, 0.05), beak * ss(0.35, 0.12, np.abs(y - 14.45)) * ss(1.5, 2.2, z))
        return fur(col, P, N, 0.35 * (1 - beak), 21)

    add_head(sh, shape, C, paint, G_HEAD_RECT, gamma=1.25)
    Re = hg.frame(eye_n)
    add_pair(sh, eye_p - eye_n * 0.5, (2.0, 2.3, 1.2), Re, EYE_RES, hg.rect_uv(G_EYE_RECT, mirror=False),
             eye_paint(Re, iris=(0.25, 0.16, 0.1), pupil_r=0.42, iris_r=0.62))

    # membres : cuisses courtes et dodues, ailerons plats (mais pas en lame)
    sh.thicken({"Thigh": 1.6, "Calf": 1.35, "UpperArm": (0.8, 2.0), "Forearm": (0.75, 2.4), "Hand": (0.7, 2.2)})
    # tronc en œuf : bassin, colonne et cou projetés sur une seule surface lisse (plus de cou de poule), le maillot
    # suit alors la forme du corps au lieu d'un cône posé sur une tige
    limbs = sh.weight("Clavicle", "UpperArm", "Forearm", "Hand", "Finger", "Thigh", "Calf", "Foot", "Toe")
    trunk = np.clip(sh.weight("Pelvis", "Spine", "Neck") - limbs, 0, 1)
    # restes de la tête de poule (faces à moitié sur la tête, gardées) : rentrés dans l'œuf, donc sous la tête neuve
    trunk = np.where(sh.weight("Bip01 Head") > 0, 1.0, smooth(trunk * 1.25))
    sh.apply(penguin_egg, trunk)
    # ailerons et cuisses repoussés vers la surface de l'œuf (sinon enfouis dedans)
    arm = sh.weight("Clavicle", "UpperArm", "Forearm", "Hand", "Finger")
    leg = sh.weight("Thigh", "Calf", "Foot", "Toe")

    hand = sh.weight("Hand", "Finger")
    finger = sh.weight("Finger")

    def push(p):
        y = p[:, 1]
        sgn = np.sign(p[:, 0])
        # ailerons : plus courts (rapprochés de l'épaule), doigts fondus dans une pointe arrondie
        S = np.stack([sgn * 4.0, np.full(len(p), -0.5), np.full(len(p), -9.7)], 1)
        k = 1.0 - 0.08 * arm - 0.08 * hand - 0.25 * finger
        p = p + ((S + (p - S) * k[:, None]) - p) * arm[:, None]
        p[:, 0] += sgn * (2.2 * arm + 1.9 * leg * smooth((y + 19.0) / 5.0))
        p[:, 2] += 0.8 * leg * smooth((y + 19.0) / 5.0)
        return p
    sh.apply(push)
    return shape


# profil de l'œuf : y -> demi-largeur ; le haut (cou) passe sous la base de la tête
EGG_Y = np.array([-17.0, -16.0, -14.5, -12.5, -10.0, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 11.0, 15.0])
EGG_R = np.array([0.0, 2.8, 5.6, 7.4, 8.2, 8.3, 7.8, 6.9, 5.9, 5.0, 4.4, 3.9, 3.0])
EGG_Z = -9.0


def penguin_egg(p):
    y = np.clip(p[:, 1], EGG_Y[0], EGG_Y[-1])
    r = np.interp(y, EGG_Y, EGG_R)
    dx, dz = p[:, 0], p[:, 2] - EGG_Z
    a = np.arctan2(dx, dz)
    front = smooth((np.cos(a) + 0.2) / 1.2)
    rz = r * (0.95 + 0.17 * front * smooth((5.0 - y) / 8.0))     # ventre bombé vers l'avant
    p[:, 0] = np.sin(a) * r
    p[:, 2] = EGG_Z + np.cos(a) * rz
    p[:, 1] = y
    return p


def penguin_body(P, N, L):
    arm, leg, foot = L[:, 0], L[:, 1], L[:, 2]
    x, y, z = P.T
    col = np.tile(G_K, (len(P), 1))
    # devant blanc (cou et torse), dos noir
    front = ss(-0.05, 0.35, N[:, 2]) * (1 - arm) * (1 - leg)
    col = mix(col, G_W, front)
    # ailerons : dessous blanc
    under = ss(0.1, 0.6, -N[:, 0] * np.sign(x) - 0.2 * N[:, 1]) * arm
    col = mix(col, G_W * 0.92, under)
    # pattes : noires, pieds orange
    col = mix(col, G_K * 1.3, leg * (1 - foot))
    col = mix(col, G_O, foot)
    return fur(col, P, N, 0.3, 23)


# --- Éléphant (sur Byk.3DA, le taureau) ----------------------------------------------------------------------------------
L_HEAD_RECT = (2, 2, 300, 86)
L_TRUNK_RECT = (306, 2, 204, 86)
L_EAR_RECT = (2, 132, 112, 58)
L_TUSK_RECT = (118, 132, 50, 28)
L_EYE_RECT = (2, 250, 60, 40)
L_G = np.array([0.55, 0.57, 0.62])        # gris
L_PINK = np.array([0.86, 0.62, 0.63])
L_IVORY = np.array([0.98, 0.95, 0.84])


def elephant_head():
    shape = hg.Shape([
        (E((0, 27.0, -6.0), (18.5, 17.0, 17.5)), 0),                  # crâne
        (E((0, 33.5, 3.0), (14.5, 11.0, 12.5)), 6.0),                  # front bombé
        (E((0, 17.0, -27.0), (18.5, 10.5, 13.5)), 7.0),                # base, recouvre le cou
        *sym([E((9.5, 19.5, 5.0), (8.5, 8.5, 9.0))], 5.0),            # joues
        (E((0, 21.0, 11.0), (7.5, 8.0, 7.5)), 5.0),                    # racine de la trompe
    ])
    C = np.array([0.0, 25.0, -6.0])
    eye_p, eye_n = shape.surface(C, (0.62, 0.22, 1.0))
    ear_p, ear_n = shape.surface(C, (1.0, 0.25, -0.15))
    return shape, C, eye_p, eye_n, ear_p, ear_n


def trunk_curve(t):
    pts = np.array([(0, 21.0, 12.0), (0, 13.0, 20.0), (0, 2.0, 22.5), (0, -8.0, 21.0), (0, -14.5, 24.0),
                    (0, -15.5, 29.0)])
    k = t * (len(pts) - 1)
    i = min(int(k), len(pts) - 2)
    f = k - i
    p0, p1 = pts[max(i - 1, 0)], pts[i]
    p2, p3 = pts[i + 1], pts[min(i + 2, len(pts) - 1)]
    # Catmull-Rom
    return 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)


def skin(col, P, N, seed, wrinkle=1.0):
    """Peau d'éléphant : grain, plis, ombrage du dessous."""
    n = hg.fbm(P, 3.0, seed) * 0.6 + hg.noise3(P * [1, 4, 1], 1.6, seed + 3) * 0.4
    col = col * (0.88 + 0.2 * wrinkle * n)[:, None]
    shade = 1 - 0.25 * ss(-0.15, -0.9, N[:, 1])
    return col * shade[:, None]


def elephant(sh):
    shape, C, eye_p, eye_n, ear_p, ear_n = elephant_head()

    def paint(P, N, L):
        x, y, z = P.T
        Q = np.stack([np.abs(x), y, z], 1)
        col = np.tile(L_G, (len(P), 1))
        col = mix(col, L_G * 1.12, ss(30, 40, y) * 0.6)                        # dessus plus clair
        # plis autour des yeux
        d = hg.ell(Q, eye_p, (3.6, 3.0, 3.2))
        col = mix(col, L_G * 0.7, ss(1.35, 1.15, d) * ss(0.95, 1.15, d) * 0.8)
        # plis horizontaux de la racine de la trompe
        root = ss(1.2, 0.9, hg.ell(Q, (0, 21.0, 11.0), (8.5, 9.0, 8.5)))
        rings = ss(0.55, 0.95, np.cos(y * 1.6)) * root
        col = mix(col, L_G * 0.72, rings * 0.7)
        return skin(col, P, N, 31)

    add_head(sh, shape, C, paint, L_HEAD_RECT, gamma=1.2)

    # trompe
    def trunk_paint(P, N, L):
        t = L[:, 1]
        col = np.tile(L_G, (len(P), 1))
        rings = ss(0.6, 0.95, np.cos(t * 95.0)) * ss(0.95, 0.75, t)
        col = mix(col, L_G * 0.7, rings * (0.4 + 0.5 * ss(-0.3, 0.6, L[:, 2])))
        col = mix(col, L_PINK * 0.85, ss(0.93, 0.99, t))                    # bout rose
        col = mix(col, L_G * 1.08, ss(0.2, -0.6, L[:, 2]) * 0.6)             # dessous plus clair
        return skin(col, P, N, 33, 0.6)
    segs, rings = ((16, 18), (10, 10), (7, 6))[min(sh.lod, 2)]
    radius = lambda t: 6.6 - 3.6 * t
    sh.new.append(tube_piece(trunk_curve, radius, segs, rings, hg.rect_uv(L_TRUNK_RECT, mirror=True), trunk_paint))

    # oreilles : grands disques plats, un peu creusés, intérieur rose
    Rr = hg.frame(hg.normalize(np.array([0.45, 0.0, 1.0])))
    ear_c = ear_p + np.array([5.0, -3.0, 1.0])
    rx, ry = 16.0, 16.5

    def cup(L):
        L = L.copy()
        r2 = (L[:, 0] / rx) ** 2 + (L[:, 1] / ry) ** 2
        L[:, 2] += 2.5 * r2                     # bord ramené vers l'avant
        L[:, 1] -= 2.5 * np.clip(L[:, 0] / rx, 0, 1) ** 2   # lobe tombant vers l'extérieur
        return L

    def ear_paint(P, N, L):
        col = np.tile(L_G, (len(P), 1))
        front = ss(-0.3, 0.3, L[:, 2] - 2.5 * ((L[:, 0] / rx) ** 2 + (L[:, 1] / ry) ** 2))
        inner = front * ss(0.92, 0.7, np.hypot(L[:, 0] / rx, L[:, 1] / ry))
        col = mix(col, L_PINK, inner)
        veins = ss(0.75, 0.95, np.sin(np.arctan2(L[:, 1], L[:, 0]) * 7 + hg.fbm(P, 4, 41) * 3)) * inner
        col = mix(col, L_PINK * 0.8, veins * 0.5)
        return skin(col, P, N, 43, 0.7)
    add_pair(sh, ear_c, (rx, ry, 2.2), Rr, ((14, 8), (10, 6), (7, 4)), hg.rect_uv(L_EAR_RECT, mirror=False),
             ear_paint, deform=cup, flat=True)

    # défenses
    tdir = hg.normalize(np.array([0.22, -0.35, 1.0]))
    Rt = hg.frame(tdir)
    tusk_c = np.array([8.0, 13.0, 15.0]) + tdir * 7.5

    def tusk_paint(P, N, L):
        col = np.tile(L_IVORY, (len(P), 1))
        return col * (0.9 + 0.1 * ss(-0.5, 0.5, N[:, 1]))[:, None]
    add_pair(sh, tusk_c, (2.3, 2.3, 9.5), Rt, ((8, 6), (6, 4), (5, 3)), hg.rect_uv(L_TUSK_RECT, mirror=False),
             tusk_paint, flat=True)

    # petits yeux
    Re = hg.frame(eye_n)
    add_pair(sh, eye_p - eye_n * 0.6, (2.2, 1.9, 1.3), Re, EYE_RES, hg.rect_uv(L_EYE_RECT, mirror=False),
             eye_paint(Re, iris=(0.3, 0.2, 0.12), pupil_r=0.5, iris_r=0.75))

    # pattes épaisses en colonnes
    sh.thicken({"Thigh": 1.35, "Calf": 1.5, "Foot": 1.4, "UpperArm": 1.3, "Forearm": 1.45, "Hand": 1.35})
    return shape


def elephant_body(P, N, L):
    arm, leg, foot = L[:, 0], L[:, 1], L[:, 2]
    col = np.tile(L_G, (len(P), 1))
    # ongles : demi-lunes ivoire au bout des pieds et des mains
    toe = foot * ss(0.2, 0.8, N[:, 2]) * ss(0.2, 0.6, np.cos(P[:, 0] * 1.1))
    col = mix(col, L_IVORY * 0.95, toe)
    return skin(col, P, N, 45)


# 3.0 : os qui peuvent porter le maillot ; le reste de la peau est toujours repeint (manches de la poule = ailerons)
KIT_BONES = {
    "pingwin": ("Spine", "Pelvis", "Thigh"),
    "slon": ("Spine", "Pelvis", "Thigh"),
}

SPECS = {
    "panda": ("mis", panda, [], None),
    "tygrys": ("pantera", tiger, ["Oko_l_0", "Oko_p_0", "Oko_l_1", "Oko_p_1", "Oko_l_2", "Oko_p_2"], None),
    # 3.0 : corps repeint en entier (peinture cuite dans heads/<nom>_body.png, posée sur la peau par make_team_textures)
    "pingwin": ("kurczak", penguin, [], penguin_body),
    "slon": ("Byk", elephant, ["Ring_0", "Ring_1", "Ring_2"], elephant_body),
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
    src, fn, hide, body = SPECS[name]
    m = tda.Model(os.path.join(SRC, src + ".3DA"))
    bind = m.bind_matrices()
    for h in hide:
        m.collapse_static(h)
    new, lod0, shapers = {}, None, []
    # niveaux de détail du plus fin au plus grossier (Byk.3DA les range dans un autre ordre)
    for lod, n in enumerate(sorted(m.skinned(), key=lambda n: -n.mesh.V)):
        sh = Shaper(m, bind, n.mesh, lod)
        shape = fn(sh)
        new[n.name] = sh.result(shape if lod == 0 else None)
        shapers.insert(0, sh)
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
        if body is not None:
            bimg = body_bake(m, body, shapers)
            bp = os.path.join(HEADS, name + "_body.png")
            Image.fromarray((np.clip(bimg, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(bp)
            print(f"  corps : {bp}")
            kimg = kit_zone_bake(tda.Model(os.path.join(SRC, src + ".3DA")), KIT_BONES[name])
            kp = os.path.join(HEADS, name + "_kit.png")
            Image.fromarray((np.clip(kimg, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(kp)
    return p


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    which = sys.argv[2:] or list(SPECS)
    for nm in which:
        build(nm, out)
