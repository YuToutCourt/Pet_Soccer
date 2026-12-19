"""Objets de décor neufs pour les stades (2026-12-17) : maillage fixe .3DA, éclairage .cmp, textures.

Un objet de décor du jeu est un .3DA à un seul nœud fixe (type 1, repère Y en haut, voir notes/3da-format.md).
On part du banc (Lawka.3DA : transformations identité, un matériau) et on remplace son maillage et ses matériaux.

Chaque triangle a ses propres sommets (pas de partage) : rendu facetté pour les constructions, normales lissées
fournies à la main pour les formes organiques.

Éclairage d'un objet posé dans la map : LMaps\\<maillage>_<numéro>.cmp, une couleur RVB par coin de face :
    "CMP_" u32 0x100, u32 longueur + nom, u32 numéro, u32 1, u32 0, u32 1, u32 F,
    puis F × (u32 0, u32 0, u32 face, 3 × RVB)
0x80 assombrit nettement (essai du 2026-12-17) : les rochers des Grenouilles vont de 0x80 à 0xFF, on éclaire
autour de 0xC0-0xFF.
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "mods", "art", "tda"))
import tda  # noqa: E402

TEMPLATE = os.path.join(ROOT, "game_pristine", "Data", "Meshes", "Objects", "Lawka.3DA")
MAT_SIZE = 0xA4

# Détail réduit (2026-12-19) : les maillages de la couche d'arbres sont dessinés des centaines de fois. Avec le
# détail plein, la végétation des 4 stades faisait 0,3 à 1 million de triangles (Grenouilles d'origine : 0,3 million,
# surtout des touffes à 12 triangles) : ~200 i/s contre ~1100 sur les maps d'origine, et des saccades chez les
# joueurs à petite carte graphique. Sous `low_detail()`, les boules passent à l'icosphère 1 (80 faces au lieu de
# 320) et les tubes à `tube_sides` côtés au plus.
LOW = {"blob_sub": None, "tube_sides": None}


class low_detail:
    def __init__(self, blob_sub=1, tube_sides=5):
        self.v = {"blob_sub": blob_sub, "tube_sides": tube_sides}

    def __enter__(self):
        self.old = dict(LOW)
        LOW.update(self.v)

    def __exit__(self, *a):
        LOW.update(self.old)


def build_prop(props, name, low_names, **kw):
    """Fabrique props[name], en détail réduit si name est dans low_names (maillages de la couche d'arbres)."""
    if name in low_names:
        with low_detail(**kw):
            return props[name]()
    return props[name]()


# direction de la lumière (vers le soleil) : du côté de la caméra (x petits), en hauteur
SUN = np.array([-0.55, 0.75, 0.35])
SUN = SUN / np.linalg.norm(SUN)


def _n(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


class Region:
    """Rectangle d'une texture (u0, v0, u1, v1), coordonnées 0..1, origine en haut à gauche."""

    def __init__(self, mat, u0, v0, u1, v1):
        self.mat, self.u0, self.v0, self.u1, self.v1 = mat, u0, v0, u1, v1

    def uv(self, s, t):
        """s, t dans 0..1 (répétés au besoin) -> uv de la texture."""
        s = s % 1.0 if s not in (1.0,) else 1.0
        t = t % 1.0 if t not in (1.0,) else 1.0
        return (self.u0 + (self.u1 - self.u0) * s, self.v0 + (self.v1 - self.v0) * t)

    def mid(self):
        return ((self.u0 + self.u1) / 2, (self.v0 + self.v1) / 2)


class Mesh:
    def __init__(self):
        self.p = []    # sommets (3 par triangle)
        self.n = []    # normales par sommet
        self.uv = []   # uv par sommet
        self.mat = []  # matériau par triangle
        self.tint = []  # facteur d'éclairage cuit par sommet (occlusion), 1 = rien

    # -- triangles ----------------------------------------------------------------------
    def tri(self, a, b, c, ua, ub, uc, mat, normals=None, tint=(1.0, 1.0, 1.0), two_sided=False):
        a, b, c = (np.asarray(x, float) for x in (a, b, c))
        fn = np.cross(b - a, c - a)
        if np.linalg.norm(fn) < 1e-9:
            return
        fn = _n(fn)
        ns = normals if normals is not None else (fn, fn, fn)
        self.p += [a, b, c]
        self.n += [_n(x) for x in ns]
        self.uv += [ua, ub, uc]
        self.mat.append(mat)
        self.tint += list(tint)
        if two_sided:
            self.p += [a, c, b]
            self.n += [-_n(x) for x in (ns[0], ns[2], ns[1])]
            self.uv += [ua, uc, ub]
            self.mat.append(mat)
            self.tint += [tint[0], tint[2], tint[1]]

    def quad(self, a, b, c, d, reg, st=((0, 1), (1, 1), (1, 0), (0, 0)), normals=None, tint=(1, 1, 1, 1), two_sided=False):
        """a b c d dans le sens trigonométrique vu de l'extérieur (normale = (b-a) x (c-a))."""
        uvs = [reg.uv(*x) for x in st]
        na = normals or (None,) * 4
        nn = None if normals is None else (na[0], na[1], na[2])
        self.tri(a, b, c, uvs[0], uvs[1], uvs[2], reg.mat, nn, (tint[0], tint[1], tint[2]), two_sided)
        nn = None if normals is None else (na[0], na[2], na[3])
        self.tri(a, c, d, uvs[0], uvs[2], uvs[3], reg.mat, nn, (tint[0], tint[2], tint[3]), two_sided)

    def extend(self, other, xf=None):
        """Ajoute un autre maillage, transformé par xf (fonction point -> point, normale -> normale)."""
        for i in range(0, len(other.p), 3):
            ps = other.p[i:i + 3]
            ns = other.n[i:i + 3]
            if xf:
                ps = [xf(x, False) for x in ps]
                ns = [_n(xf(x, True)) for x in ns]
            self.p += ps
            self.n += ns
            self.uv += other.uv[i:i + 3]
            self.mat.append(other.mat[i // 3])
            self.tint += other.tint[i:i + 3]

    @property
    def F(self):
        return len(self.mat)

    # -- primitives ---------------------------------------------------------------------
    def box(self, c, size, reg, yaw=0.0, top=None, bottom=True, rep=(1, 1)):
        """Pavé centré en c (centre de la base en y), size = (sx, sy, sz)."""
        cx, cy, cz = c
        sx, sy, sz = size[0] / 2, size[1], size[2] / 2
        cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def P(x, y, z):
            return (cx + x * cs - z * sn, cy + y, cz + x * sn + z * cs)
        pts = {k: P(*k) for k in [(x, y, z) for x in (-sx, sx) for y in (0, sy) for z in (-sz, sz)]}
        r = rep
        st = ((0, r[1]), (r[0], r[1]), (r[0], 0), (0, 0))
        # faces latérales
        for (x0, z0), (x1, z1) in [((-sx, sz), (sx, sz)), ((sx, sz), (sx, -sz)), ((sx, -sz), (-sx, -sz)), ((-sx, -sz), (-sx, sz))]:
            self.quad(pts[(x0, 0, z0)], pts[(x1, 0, z1)], pts[(x1, sy, z1)], pts[(x0, sy, z0)], reg, st)
        self.quad(pts[(-sx, sy, sz)], pts[(sx, sy, sz)], pts[(sx, sy, -sz)], pts[(-sx, sy, -sz)], top or reg)
        if bottom:
            self.quad(pts[(-sx, 0, -sz)], pts[(sx, 0, -sz)], pts[(sx, 0, sz)], pts[(-sx, 0, sz)], reg)

    def tube(self, p0, p1, r0, r1, reg, sides=8, cap_top=True, cap_bottom=False, smooth=True, rep=(1, 1),
             top_reg=None, phase=0.0):
        """Tronc de cône de p0 (rayon r0) à p1 (rayon r1)."""
        if LOW["tube_sides"]:
            sides = min(sides, LOW["tube_sides"])
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = _n(p1 - p0)
        ref = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 0, 1.0])
        u = _n(np.cross(ax, ref))
        v = np.cross(ax, u)
        ring = []
        for k in range(sides + 1):
            a = 2 * math.pi * (k / sides) + phase
            d = u * math.cos(a) + v * math.sin(a)
            ring.append(d)
        slope = (r0 - r1) / max(np.linalg.norm(p1 - p0), 1e-6)
        for k in range(sides):
            d0, d1 = ring[k], ring[k + 1]
            a0, a1 = p0 + d0 * r0, p0 + d1 * r0
            b0, b1 = p1 + d0 * r1, p1 + d1 * r1
            s0, s1 = rep[0] * k / sides, rep[0] * (k + 1) / sides
            st = ((s0, rep[1]), (s1, rep[1]), (s1, 0), (s0, 0))
            if smooth:
                n0, n1 = _n(d0 + ax * slope), _n(d1 + ax * slope)
                self.quad(a0, a1, b1, b0, reg, st, normals=(n0, n1, n1, n0))
            else:
                self.quad(a0, a1, b1, b0, reg, st)
        if cap_top and r1 > 0:
            tr = top_reg or reg
            for k in range(sides):
                self.tri(p1, p1 + ring[k] * r1, p1 + ring[k + 1] * r1, tr.mid(), tr.uv(0.5 + 0.5 * math.cos(2 * math.pi * k / sides), 0.5 + 0.5 * math.sin(2 * math.pi * k / sides)),
                         tr.uv(0.5 + 0.5 * math.cos(2 * math.pi * (k + 1) / sides), 0.5 + 0.5 * math.sin(2 * math.pi * (k + 1) / sides)), tr.mat)
        if cap_bottom and r0 > 0:
            for k in range(sides):
                self.tri(p0, p0 + ring[k + 1] * r0, p0 + ring[k] * r0, reg.mid(), reg.mid(), reg.mid(), reg.mat)

    def blob(self, c, radii, reg, sub=2, noise=0.18, seed=0, flat_bottom=0.35, rep=1.0, seam=0.0):
        """Boule déformée (feuillage, rocher) : icosphère, bruit radial, bas aplati. Normales lissées.
        seam : angle (radians, autour de y) ajouté à la longitude ; la couture de texture est à -x quand seam = 0,
        à +x quand seam = pi."""
        rng = np.random.RandomState(seed)
        if LOW["blob_sub"] is not None:
            sub = min(sub, LOW["blob_sub"])
        verts, faces = icosphere(sub)
        dirs = rng.normal(size=(6, 3))
        amp = rng.uniform(0.5, 1.0, 6)
        disp = np.ones(len(verts))
        for d, a in zip(dirs, amp):
            disp += noise * a * np.sin(verts @ (d * 2.2) + rng.uniform(0, 6))
        P = verts * disp[:, None] * np.asarray(radii)
        if flat_bottom is not None:
            yb = -radii[1] * flat_bottom
            P[:, 1] = np.maximum(P[:, 1], yb)
        P = P + np.asarray(c)
        # normales lissées
        N = np.zeros_like(P)
        for f in faces:
            a, b, cc = P[f]
            fn = np.cross(b - a, cc - a)
            for i in f:
                N[i] += fn
        N = np.array([_n(x) for x in N])
        for f in faces:
            uvs = []
            for i in f:
                v = verts[i]
                a = math.atan2(v[2], v[0]) + seam
                a = (a + math.pi) % (2 * math.pi) - math.pi
                s = 0.5 + a / (2 * math.pi)
                t = 0.5 - math.asin(max(-1, min(1, v[1]))) / math.pi
                uvs.append(reg.uv((s * rep) % 1.0, (t * rep) % 1.0))
            occ = [0.72 + 0.28 * (verts[i][1] * 0.5 + 0.5) for i in f]
            self.tri(P[f[0]], P[f[1]], P[f[2]], uvs[0], uvs[1], uvs[2], reg.mat, (N[f[0]], N[f[1]], N[f[2]]),
                     tint=tuple(occ))

    def card(self, c, w, h, reg, yaw=0.0, tilt=0.0):
        """Plan vertical double face (feuillage en texture à transparence), base au centre c."""
        c = np.asarray(c, float)
        a = math.radians(yaw)
        d = np.array([math.cos(a), 0, math.sin(a)]) * w / 2
        up = np.array([math.sin(math.radians(tilt)) * math.cos(a + math.pi / 2), math.cos(math.radians(tilt)),
                       math.sin(math.radians(tilt)) * math.sin(a + math.pi / 2)]) * h
        nrm = _n(np.cross(d, up))
        upn = np.array([0, 1.0, 0])
        ns = (_n(nrm * 0.4 + upn), ) * 4
        self.quad(c - d, c + d, c + d + up, c - d + up, reg, normals=ns, two_sided=True)

    # -- sortie -------------------------------------------------------------------------
    def arrays(self):
        P = np.array(self.p, np.float32)
        N = np.array(self.n, np.float32)
        UV = np.array(self.uv, np.float32)
        F = len(self.mat)
        faces = np.arange(3 * F, dtype=np.uint16).reshape(F, 3)
        return P, N, UV, faces, np.array(self.mat, np.uint16)

    def bbox(self):
        P = np.array(self.p)
        return P.min(0), P.max(0)


def icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    verts = [_n(x) for x in v]
    for _ in range(sub):
        cache = {}
        nf = []

        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                verts.append(_n((verts[i] + verts[j]) / 2))
                cache[k] = len(verts) - 1
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return np.array(verts), np.array(f)


# ---------------------------------------------------------------- écriture

def write_3da(mesh, path, textures, node_name):
    """textures : noms de fichiers (Data\\Textures), un par matériau (index de Region.mat)."""
    tpl = tda.Model(TEMPLATE)
    P, N, UV, faces, fmat = mesh.arrays()
    assert len(P) <= 0xFFFF, (path, len(P))
    m = tda.Mesh(P, N, faces, fmat, faces.copy(), UV)
    data, _ = tpl.replace_meshes({tpl.nodes[0].name: m})
    d = bytearray(data)
    # matériaux : copie du premier (un étage), nom de texture changé
    base = bytes(d[0x10:0x10 + MAT_SIZE])
    for i, tex in enumerate(textures):
        mt = bytearray(base)
        mt[0:0x20] = tex.encode("latin1").ljust(0x20, b"\0")[:0x20]
        d[0x10 + MAT_SIZE * i:0x10 + MAT_SIZE * (i + 1)] = mt
    struct.pack_into("<I", d, 0x1490, len(textures))
    # boîte globale = celle du nouveau maillage seul
    lo, hi = P.min(0), P.max(0)
    struct.pack_into("<6f", d, 0x14A0, *lo, *hi)
    # nom du nœud
    off = tpl.nodes[0].off
    d[off + 4:off + 36] = node_name.encode("latin1").ljust(32, b"\0")[:32]
    with open(path, "wb") as f:
        f.write(d)
    # relecture
    back = tda.Model(path)
    assert back.nodes[0].mesh.F == mesh.F
    return path


def write_obj(m, path, tex_dir, textures):
    """Export .obj/.mtl pour contrôler les formes dans Blender (textures : un fichier par matériau)."""
    P, N, UV, faces, fmat = m.arrays()
    base = os.path.splitext(path)[0]
    with open(base + ".mtl", "w") as f:
        for i, t in enumerate(textures):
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


def light_values(mesh, yaw_deg=0.0, scale=1.0, ambient=0.62, diffuse=0.45, base=245):
    """Couleur par coin : lambert (soleil SUN dans le repère de la map ; l'objet est tourné de yaw)."""
    a = math.radians(yaw_deg)
    # yaw de Obj.yaw : x' = x cos - z sin, z' = x sin + z cos
    c, s = math.cos(a), math.sin(a)
    out = []
    for nrm, t in zip(mesh.n, mesh.tint):
        nw = np.array([nrm[0] * c - nrm[2] * s, nrm[1], nrm[0] * s + nrm[2] * c])
        lam = max(0.0, float(nw @ SUN))
        v = (ambient + diffuse * lam) * t
        out.append(int(max(0, min(255, round(base * v)))))
    return out


def write_cmp(mesh, path, obj_name, oid, yaw_deg=0.0):
    vals = light_values(mesh, yaw_deg)
    nm = obj_name.encode("latin1")
    out = bytearray(b"CMP_" + struct.pack("<II", 0x100, len(nm)) + nm)
    out += struct.pack("<IIIII", oid, 1, 0, 1, mesh.F)
    for f in range(mesh.F):
        out += struct.pack("<III", 0, 0, f)
        for k in range(3):
            v = vals[3 * f + k]
            out += bytes((v, v, v))
    with open(path, "wb") as fh:
        fh.write(out)


def check_cmp_layout():
    """Contrôle du format sur un .cmp d'origine (glazLas des Grenouilles)."""
    p = os.path.join(ROOT, "game_pristine", "Data", "Levels", "Zaby", "LMaps", "glazLas_435.cmp")
    d = open(p, "rb").read()
    n = struct.unpack_from("<I", d, 8)[0]
    oid, a, b, c, F = struct.unpack_from("<5I", d, 12 + n)
    assert (oid, a, b, c) == (435, 1, 0, 1) and len(d) == 12 + n + 20 + 21 * F, (oid, a, b, c, F, len(d))
    return True


if __name__ == "__main__":
    print(check_cmp_layout())
