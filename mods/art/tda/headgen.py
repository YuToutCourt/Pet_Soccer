"""Têtes neuves pour les modèles .3DA : formes implicites, maillage, dépliage UV et peinture cuite dans la texture.

- Forme : union lisse d'ellipsoïdes (SDF approchée), chacun orientable.
- Maillage : grille latitude/longitude autour d'un centre, chaque direction lancée vers la surface (la forme doit
  être « étoilée » vue du centre). Pôles en haut et en bas, colonne φ = 0 vers l'avant (+Z), dos en φ = ±π.
- Dépliage : fonction de (θ, φ) par coin de face ; les deux moitiés symétriques partagent la même zone de texture.
- Peinture : chaque texel de l'îlot reçoit la couleur d'une fonction du point 3D (position, normale, coordonnées
  locales de la pièce), évaluée sur le maillage le plus fin. Les niveaux de détail plus grossiers ont le même
  paramétrage (θ, φ), donc lisent la même peinture.

Repère des .3DA : Y en haut, Z vers l'avant, X sur le côté.
"""
import numpy as np


# --- outils -------------------------------------------------------------------------------------------------------
def normalize(v):
    v = np.asarray(v, np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n == 0, 1, n)


def frame(z, up=(0, 1, 0)):
    """Repère (colonnes x, y, z) dont l'axe z local vaut z et l'axe y local est proche de up."""
    z = normalize(z)
    x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((0, 0, 1), z)
    x = normalize(x)
    y = np.cross(z, x)
    return np.stack([x, y, z], axis=1)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, np.float64) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float64)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def _hash3(i, j, k, seed):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 144269504) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise3(P, scale, seed=0):
    """Bruit de valeur 3D lissé, dans [0, 1]."""
    q = np.asarray(P, np.float64) / scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(P, scale, seed=0, octaves=3):
    tot, amp, s, norm = 0, 1.0, scale, 0
    for o in range(octaves):
        tot = tot + amp * noise3(P, s, seed + o)
        norm += amp
        amp *= 0.5
        s *= 0.5
    return tot / norm


def ell(P, c, axes, R=None):
    """Distance normalisée à un ellipsoïde (1 sur le bord) ; R : repère (colonnes) de ses axes."""
    q = np.asarray(P, np.float64) - c
    if R is not None:
        q = q @ np.asarray(R)
    return np.linalg.norm(q / np.asarray(axes, np.float64), axis=-1)


def seg_dist(p2, a, b):
    """Distance de points 2D (N,2) au segment ab."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    ab = b - a
    t = np.clip(((p2 - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p2 - (a + t[:, None] * ab), axis=1)


def poly_dist(p2, pts):
    return np.min([seg_dist(p2, pts[i], pts[i + 1]) for i in range(len(pts) - 1)], axis=0)


# --- formes implicites ----------------------------------------------------------------------------------------------
class Ellipsoid:
    def __init__(self, c, r, R=None):
        self.c = np.asarray(c, np.float64)
        self.r = np.asarray(r, np.float64)
        self.R = np.eye(3) if R is None else np.asarray(R, np.float64)

    def sdf(self, P):
        q = (P - self.c) @ self.R
        k0 = np.linalg.norm(q / self.r, axis=-1)
        k1 = np.linalg.norm(q / (self.r * self.r), axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


class Shape:
    """Union lisse : [(primitive, rayon de fusion)] ; le premier rayon est ignoré."""

    def __init__(self, parts):
        self.parts = parts

    def sdf(self, P):
        P = np.asarray(P, np.float64)
        d = None
        for prim, k in self.parts:
            x = prim.sdf(P)
            d = x if d is None else smin(d, x, k)
        return d

    def normal(self, P, h=0.05):
        P = np.atleast_2d(P)
        g = np.zeros_like(P)
        for i in range(3):
            e = np.zeros(3)
            e[i] = h
            g[:, i] = self.sdf(P + e) - self.sdf(P - e)
        return normalize(g)

    def cast(self, origin, dirs, rmax=60.0, steps=240):
        """Distance du centre à la surface, par direction (premier passage dedans en venant de l'extérieur)."""
        dirs = np.atleast_2d(np.asarray(dirs, np.float64))
        rs = np.linspace(rmax, 0, steps)
        f = self.sdf(origin + rs[:, None, None] * dirs[None]).reshape(steps, len(dirs))
        inside = f < 0
        if not inside.any(0).all():
            raise ValueError("rayon sans surface : centre hors de la forme ?")
        i = inside.argmax(0)
        lo = rs[i]
        hi = np.where(i > 0, rs[np.maximum(i - 1, 0)], rmax)
        for _ in range(30):
            mid = (lo + hi) / 2
            dn = self.sdf(origin + mid[:, None] * dirs) < 0
            lo, hi = np.where(dn, mid, lo), np.where(dn, hi, mid)
        return (lo + hi) / 2

    def surface(self, origin, direction):
        d = normalize(direction)
        r = self.cast(origin, d[None])[0]
        p = origin + r * d
        return p, self.normal(p)[0]


# --- pièces maillées --------------------------------------------------------------------------------------------------
class Piece:
    """Maillage fermé d'une pièce : sommets (espace du modèle), faces, coordonnées locales, (θ, φ) par coin."""

    def __init__(self, verts, faces, local, corners, uvfun, paint, bake=True):
        self.verts, self.faces, self.local, self.corners = verts, faces, local, corners
        self.uvfun = uvfun          # (F,3,2) (θ, φ) -> (F,3,2) pixels de texture
        self.paint = paint          # fn(P, N, L) -> (K,3) couleurs
        self.bake = bake            # False pour une copie miroir (même îlot)

    def uv_pixels(self):
        return self.uvfun(self.corners)

    def mirrored(self):
        v = self.verts * np.array([-1, 1, 1])
        loc = self.local * np.array([-1, 1, 1])
        return Piece(v, self.faces[:, [0, 2, 1]], loc, self.corners[:, [0, 2, 1]], self.uvfun, self.paint, bake=False)


def latlong(segs, rings, gamma=1.0):
    """Directions d'une grille latitude/longitude (pôles sur ±Y, φ = 0 vers +Z). gamma > 1 resserre l'avant."""
    th = np.pi * np.arange(1, rings) / rings
    s = -1 + 2 * np.arange(segs) / segs
    ph = np.pi * np.sign(s) * np.abs(s) ** gamma
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    dirs = np.stack([np.sin(TH) * np.sin(PH), np.cos(TH), np.sin(TH) * np.cos(PH)], -1).reshape(-1, 3)
    dirs = np.vstack([[0, 1, 0], dirs, [0, -1, 0]])
    angles = np.vstack([[0, 0], np.stack([TH, PH], -1).reshape(-1, 2), [np.pi, 0]])
    last = len(dirs) - 1
    ring = lambda r, k: 1 + (r - 1) * segs + (k % segs)
    faces = []
    for k in range(segs):
        faces.append((0, ring(1, k + 1), ring(1, k)))
        faces.append((last, ring(rings - 1, k), ring(rings - 1, k + 1)))
    for r in range(1, rings - 1):
        for k in range(segs):
            a, b, c, d = ring(r, k), ring(r, k + 1), ring(r + 1, k + 1), ring(r + 1, k)
            faces += [(a, b, c), (a, c, d)]
    faces = np.array(faces)
    # (θ, φ) par coin, φ déroulé dans chaque face ; pôles : φ moyen des deux autres coins
    corners = angles[faces].copy()
    ph0 = corners[:, :, 1]
    for f in range(len(faces)):
        ref = [c for c in range(3) if faces[f, c] not in (0, last)][0]
        for c in range(3):
            dphi = ph0[f, c] - ph0[f, ref]
            if dphi > np.pi:
                ph0[f, c] -= 2 * np.pi
            elif dphi < -np.pi:
                ph0[f, c] += 2 * np.pi
        for c in range(3):
            if faces[f, c] in (0, last):
                others = [x for x in range(3) if x != c]
                ph0[f, c] = ph0[f, others].mean()
        if ph0[f].min() < -np.pi - 1e-9:   # couture du dos : φ ramené dans [-π, π + δ]
            ph0[f] += 2 * np.pi
    return dirs, faces, corners


def orient_outward(verts, faces, inside_point):
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    n = np.cross(b - a, c - a)
    if (np.einsum("ij,ij->i", n, (a + b + c) / 3 - inside_point) < 0).mean() > 0.5:
        return faces[:, [0, 2, 1]], True
    return faces, False


def radial_piece(shape, center, segs, rings, uvfun, paint, gamma=1.0, R=None, deform=None):
    """Pièce dont la surface est trouvée par lancer de rayons depuis center (repère R : pôles sur son y)."""
    dirs, faces, corners = latlong(segs, rings, gamma)
    R = np.eye(3) if R is None else np.asarray(R)
    wdirs = dirs @ R.T
    r = shape.cast(center, wdirs)
    local = dirs * r[:, None]
    if deform is not None:
        local = deform(local)
    verts = center + local @ R.T
    faces2, flipped = orient_outward(verts, faces, center)
    if flipped:
        corners = corners[:, [0, 2, 1]]
    return Piece(verts, faces2, local, corners, uvfun, paint)


def rect_uv(rect, ufun=lambda u: u, vfun=lambda v: v, mirror=True):
    """(θ, φ) -> pixels dans rect = (x, y, w, h). mirror : u = |φ|/π (moitiés gauche/droite superposées),
    sinon u = (φ + π) / 2π."""
    x0, y0, w, h = rect

    def f(c):
        th, ph = c[..., 0], c[..., 1]
        u = np.abs(ph) / np.pi if mirror else (ph + np.pi) / (2 * np.pi)
        v = th / np.pi
        return np.stack([x0 + 0.5 + (w - 1) * ufun(np.clip(u, 0, 1)), y0 + 0.5 + (h - 1) * vfun(np.clip(v, 0, 1))], -1)
    return f


# --- cuisson de la peinture ------------------------------------------------------------------------------------------
def vertex_normals(verts, faces):
    n = np.zeros_like(verts)
    tri = verts[faces]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for i in range(3):
        np.add.at(n, faces[:, i], fn)
    return normalize(n)


def bake(pieces, size=512, ss=3):
    """Renvoie une image RGBA (size, size, 4) flottante : couleur des îlots, alpha = couverture."""
    S = size * ss
    acc = np.zeros((S, S, 3))
    cov = np.zeros((S, S))
    for pc in pieces:
        if not pc.bake:
            continue
        N = vertex_normals(pc.verts, pc.faces)
        uv = pc.uv_pixels() * ss
        pts, nrm, loc, pix = [], [], [], []
        for f in range(len(pc.faces)):
            t = uv[f]
            x0, y0 = np.floor(t.min(0)).astype(int)
            x1, y1 = np.ceil(t.max(0)).astype(int)
            xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, S)), np.arange(max(y0, 0), min(y1 + 1, S)))
            px = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
            if not len(px):
                continue
            a, b, c = t
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-9:
                continue
            l0 = ((b[1] - c[1]) * (px[:, 0] - c[0]) + (c[0] - b[0]) * (px[:, 1] - c[1])) / den
            l1 = ((c[1] - a[1]) * (px[:, 0] - c[0]) + (a[0] - c[0]) * (px[:, 1] - c[1])) / den
            l2 = 1 - l0 - l1
            eps = -0.02
            ok = (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
            if not ok.any():
                continue
            L = np.stack([l0[ok], l1[ok], l2[ok]], 1)
            vi = pc.faces[f]
            pts.append(L @ pc.verts[vi])
            nrm.append(L @ N[vi])
            loc.append(L @ pc.local[vi])
            pix.append(px[ok].astype(int))
        if not pts:
            continue
        P, Nn, Lc, pix = np.vstack(pts), normalize(np.vstack(nrm)), np.vstack(loc), np.vstack(pix)
        col = np.clip(pc.paint(P, Nn, Lc), 0, 1)
        acc[pix[:, 1], pix[:, 0]] = col
        cov[pix[:, 1], pix[:, 0]] = 1
    # sous-échantillonnage
    acc = acc.reshape(size, ss, size, ss, 3)
    cov = cov.reshape(size, ss, size, ss)
    w = cov.sum((1, 3))
    rgb = (acc * cov[..., None]).sum((1, 3)) / np.maximum(w, 1e-9)[..., None]
    alpha = w / (ss * ss)
    # couverture partielle sur les bords : couleur pleine (le fond sera recouvert par la dilatation)
    known = alpha > 0
    rgb, known = dilate(rgb, known, 4)
    return np.dstack([rgb, known.astype(np.float64)])


def _shift(a, dy, dx):
    """Décalage sans retour de l'autre côté (bords remplis de zéros)."""
    out = np.zeros_like(a)
    H, W = a.shape[:2]
    out[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = a[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
    return out


def dilate(rgb, known, n):
    """Prolonge les îlots de n texels (évite les liserés du filtrage de texture)."""
    for _ in range(n):
        acc = np.zeros_like(rgb)
        cnt = np.zeros(known.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                k = _shift(known, dy, dx)
                acc += _shift(rgb, dy, dx) * k[..., None]
                cnt += k
        new = (~known) & (cnt > 0)
        rgb = np.where(new[..., None], acc / np.maximum(cnt, 1)[..., None], rgb)
        known = known | new
    return rgb, known
