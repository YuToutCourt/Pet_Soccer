"""Sols des 4 stades (appelé par make_stadiums.py) : PS_C (couleur 1024²), PS_S (ombres 256²), PS_H (relief 129²)
et l'horizon 4x4, écrits dans mods\\data\\Data\\Levels\\<dossier>\\ (le moteur n'exige pas de .tex).

Pixel (colonne, ligne) = (x, z) × taille / 15000. Le terrain de jeu et une marge autour ne changent pas :
lignes, buts et pelouse restent ceux de la map de base.
"""
import os

import numpy as np
from PIL import Image, ImageFilter

TERRAIN = 15000.0
FIELD_MARGIN = 220.0   # unités autour du terrain gardées telles quelles
FIELD_FEATHER = 260.0  # fondu entre le sol d'origine et le sol repeint


def ELEPHANT_POND(xmin, xmax, zmin, zmax):
    """Point d'eau des Éléphants : (cx, cz, rx, rz), côté du fond (x élevés, face à la caméra), vers zmin."""
    length = zmax - zmin
    return xmax + 1650.0, zmin + 0.25 * length, 950.0, 1300.0


# ---------------------------------------------------------------- outils


def grid(n):
    c = (np.arange(n) + 0.5) / n * TERRAIN
    return np.meshgrid(c, c)  # X le long des colonnes, Z le long des lignes


def field_dist(n, rect):
    """Distance (unités) au rectangle du terrain, 0 dedans."""
    xmin, xmax, zmin, zmax = rect
    X, Z = grid(n)
    dx = np.maximum(np.maximum(xmin - X, X - xmax), 0)
    dz = np.maximum(np.maximum(zmin - Z, Z - zmax), 0)
    return np.hypot(dx, dz)


def outside(n, rect, margin=FIELD_MARGIN, feather=FIELD_FEATHER):
    """Poids du sol repeint : 0 sur le terrain et sa marge, 1 au-delà du fondu."""
    return np.clip((field_dist(n, rect) - margin) / feather, 0, 1)


def noise(n, cells, rng, octaves=3):
    """Bruit lissé dans [0, 1]."""
    acc = np.zeros((n, n))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        k = cells * 2 ** o
        small = Image.fromarray((rng.random((k + 1, k + 1)) * 255).astype(np.uint8))
        acc += amp * np.asarray(small.resize((n, n), Image.BICUBIC), dtype=float) / 255.0
        tot += amp
        amp *= 0.5
    acc /= tot
    return (acc - acc.min()) / max(acc.max() - acc.min(), 1e-6)


def blur(a, r):
    """Flou gaussien d'un tableau 2D ou RGB (float)."""
    if a.ndim == 2:
        im = Image.fromarray(np.clip(a * 255 if a.max() <= 1.0 else a, 0, 255).astype(np.uint8))
        out = np.asarray(im.filter(ImageFilter.GaussianBlur(r)), dtype=float)
        return out / 255.0 if a.max() <= 1.0 else out
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), dtype=float)


def soft(mask, r):
    return np.clip(blur(mask.astype(float), r), 0, 1)


def hsv(rgb):
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("HSV")
    return np.asarray(im, dtype=float)


def hue_mask(h, lo, hi, smin=40):
    """Masque des pixels dont la teinte (0-255) est dans [lo, hi] et assez saturés."""
    return ((h[..., 0] >= lo) & (h[..., 0] <= hi) & (h[..., 1] >= smin)).astype(float)


def luma(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def mix(a, b, w):
    a = np.asarray(a, dtype=float)
    if a.ndim == 3 and w.ndim == 2:
        w = w[..., None]
    return a * (1 - w) + b * w


def tint(lum, color, lo=0.75, hi=1.15):
    """Couleur qui garde le relief de la luminance d'origine (lum dans [0, 255])."""
    m = lum / max(lum.mean(), 1.0)
    f = np.clip(lo + (hi - lo) * (m - m.min()) / max(m.max() - m.min(), 1e-6), lo, hi)
    return np.asarray(color, dtype=float)[None, None, :] * f[..., None]


def ellipse(n, cx, cz, rx, rz):
    """Distance normalisée à l'ellipse (1 = bord)."""
    X, Z = grid(n)
    return np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)


def voronoi_cracks(n, count, rng, width=1.6):
    """Fissures : pixels proches de la frontière entre deux cellules de Voronoï (0..1)."""
    pts = rng.random((count, 2)) * n
    out = np.zeros((n, n))
    ys = np.arange(n, dtype=float)
    xs = np.arange(n, dtype=float)
    for r0 in range(0, n, 128):
        Y = ys[r0:r0 + 128][:, None, None]
        Xg = xs[None, :, None]
        d = np.sqrt((Xg - pts[None, None, :, 0]) ** 2 + (Y - pts[None, None, :, 1]) ** 2)
        d.sort(axis=2)
        gap = d[..., 1] - d[..., 0]
        out[r0:r0 + 128] = np.clip(1 - gap / width, 0, 1)
    return out


def shadow_blobs(shadow, added, n_shadow):
    """Ombres douces sous les objets ajoutés (PS_S : 255 = clair, 127 = ombre)."""
    radius = {"palmatropik": 230, "palmatropik1": 230, "palmatropik2": 230, "namiotszejka": 330, "jeep": 260,
              "iglo": 220, "lawka": 90}
    X, Z = grid(n_shadow)
    for mesh, x, z in added:
        r = radius.get(mesh.lower(), 110)
        d = np.hypot(X - (x + r * 0.35), Z - (z + r * 0.2)) / r
        w = np.clip(1.15 - d, 0, 1) ** 1.5
        shadow = np.minimum(shadow, 255 - (255 - 150) * w)
    return shadow


# ---------------------------------------------------------------- les quatre thèmes


def paint_panda(c, s, rect, rng, spec, objs):
    """Jardin zen : le sable devient du gravier ratissé, l'eau devient jade, pétales roses sur l'herbe."""
    n = c.shape[0]
    out = outside(n, rect)
    h = hsv(c)
    lum = luma(c)
    sand = soft(hue_mask(h, 22, 48, 90), 1.5) * out
    water = soft(hue_mask(h, 110, 170, 40), 1.5) * out
    grass = soft(hue_mask(h, 49, 109, 50), 1.5) * out
    # gravier : gris beige, lignes de râteau qui suivent le contour du terrain
    d = field_dist(n, rect)
    rake = 0.5 + 0.5 * np.sin(d / 75.0 * 2 * np.pi + 2.0 * noise(n, 12, rng, 2))
    gravel = tint(lum, (214, 208, 196), 0.88, 1.06) * (0.95 + 0.05 * rake)[..., None]
    gravel *= (0.95 + 0.08 * noise(n, 64, rng, 2))[..., None]
    c = mix(c, gravel, sand)
    # eau jade, plus calme
    jade = tint(lum, (78, 150, 128), 0.8, 1.1)
    c = mix(c, jade, water * 0.85)
    # herbe un peu plus froide et profonde
    c = mix(c, c * np.array([0.88, 1.0, 0.93]), grass)
    # pétales de cerisier
    petals = (rng.random((n, n)) > 0.9965).astype(float)
    petals = soft(petals, 0.8) * 3
    pink = np.array([244, 176, 204], dtype=float)
    c = mix(c, np.broadcast_to(pink, c.shape), np.clip(petals, 0, 1) * grass * 0.9)
    return c, s, (0.92, 1.0, 0.94)


def paint_tiger(c, s, rect, rng, spec, objs):
    """Jungle : verts saturés et plus sombres, chemin de terre rouge autour du terrain, flaques de boue."""
    n = c.shape[0]
    out = outside(n, rect)
    lum = luma(c)
    # verts profonds et saturés
    g = lum[..., None]
    sat = g + (c - g) * 1.12
    lush = sat * np.array([0.8, 0.9, 0.7])
    c = mix(c, lush, out)
    # chemin de terre qui fait le tour du terrain
    d = field_dist(n, rect)
    edge = 110 * (noise(n, 24, rng, 3) - 0.5)
    path = ((d + edge > 260) & (d + edge < 560)).astype(float)
    path = soft(path, 1.6)
    earth = tint(lum, (150, 92, 54), 0.8, 1.15) * (0.9 + 0.2 * noise(n, 96, rng, 2))[..., None]
    # la terre n'est pas sous les arbres (zones sombres de PS_S)
    s_up = np.asarray(Image.fromarray(s.astype(np.uint8)).resize((n, n), Image.BILINEAR), dtype=float)
    open_ground = np.clip((s_up - 175) / 50, 0, 1)
    c = mix(c, earth, path * open_ground * 0.9)
    # flaques de boue dans les clairières
    mud = (noise(n, 10, rng, 3) > 0.72).astype(float)
    mud = soft(mud, 2.5) * open_ground * out * (d > 600)
    c = mix(c, tint(lum, (96, 70, 44), 0.8, 1.05), mud * 0.75)
    return c, s, (0.85, 0.98, 0.75)


def paint_penguin(c, s, rect, rng, spec, objs):
    """Banquise : la neige devient de la glace bleutée fissurée, les ombres des sapins disparaissent presque."""
    n = c.shape[0]
    out = outside(n, rect, FIELD_MARGIN, 700.0)
    # formes des sapins cuites dans le sol, terrain compris : on retire les moyennes fréquences (taches de 10 à
    # 60 pixels) et on garde les détails fins (lignes du terrain) et les grandes variations
    c = np.clip(c - blur(c, 10) + blur(c, 60), 0, 255)
    # couleur du terrain (sa glace) : la banquise s'en rapproche près du terrain
    xmin, xmax, zmin, zmax = rect
    k = n / TERRAIN
    field_col = c[int(zmin * k):int(zmax * k), int(xmin * k):int(xmax * k)].reshape(-1, 3).mean(axis=0)
    # les formes des sapins (cuites dans le sol) s'effacent dans un flou
    smooth = blur(c, 14)
    base = mix(c, smooth, np.full((n, n), 0.75))
    lum = luma(base)
    far = np.clip((field_dist(n, rect) - 400) / 1400, 0, 1)
    ice_col = mix(field_col[None, None, :], np.array([222, 240, 252], dtype=float)[None, None, :], far)
    # la glace ne suit plus la luminance d'origine (elle garderait la forme des sapins)
    ice = ice_col * (0.93 + 0.09 * noise(n, 40, rng, 3) + 0.03 * (lum / 255.0 - 0.5))[..., None]
    c = mix(c, ice, out)
    # fissures (deux tailles de cellules), plus marquées loin du terrain
    cracks = np.maximum(voronoi_cracks(n, 60, rng, 1.6), 0.5 * voronoi_cracks(n, 220, rng, 1.1))
    crack_col = np.array([120, 172, 214], dtype=float)
    c = mix(c, np.broadcast_to(crack_col, c.shape), cracks * far * 0.7)
    # quelques trous d'eau sombre loin du terrain, jamais sous un objet
    X, Z = grid(n)
    free = np.ones((n, n))
    for x, z in objs:
        free *= np.clip((np.hypot(X - x, Z - z) - 250) / 150, 0, 1)
    holes = (noise(n, 8, rng, 2) > 0.82).astype(float) * (far > 0.6) * (free > 0.99)
    holes = soft(holes, 2.0)
    c = mix(c, np.broadcast_to(np.array([40, 82, 128], dtype=float), c.shape), holes * 0.85)
    # ombres : on ne garde presque rien des ombres des sapins, terrain compris (plus de sapins)
    s = 255 - (255 - s) * 0.12
    return c, s, (0.95, 0.99, 1.03)


def paint_elephant(c, s, rect, rng, spec, objs):
    """Savane sèche, terre rouge, point d'eau boueux."""
    n = c.shape[0]
    out = outside(n, rect)
    lum = luma(c)
    cx, cz, rx, rz = ELEPHANT_POND(*rect)
    # zone dégagée autour de la mare : les ombres des arbres retirés sont effacées
    clear = ellipse(n, cx, cz, rx + 330, rz + 330)
    clear_w = np.clip((1.12 - clear) / 0.12, 0, 1)
    ring = (clear > 1.0) & (clear < 1.25)
    sand_col = np.median(c[ring], axis=0)
    sand = sand_col[None, None, :] * (0.92 + 0.12 * noise(n, 48, rng, 3))[..., None]
    c = mix(c, sand, clear_w)
    # savane plus chaude, plaques de terre rouge
    warm = c * np.array([1.02, 0.95, 0.88])
    c = mix(c, warm, out)
    red = (noise(n, 14, rng, 3) > 0.7).astype(float)
    red = soft(red, 4) * out
    c = mix(c, tint(lum, (196, 122, 78), 0.88, 1.08), red * 0.4)
    # la mare : bord irrégulier, boue humide, eau
    wobble = 0.1 * (noise(n, 20, rng, 2) - 0.5)
    e = ellipse(n, cx, cz, rx, rz) + wobble
    mud = np.clip((1.18 - e) / 0.06, 0, 1)
    wet = np.clip((1.06 - e) / 0.05, 0, 1)
    water = np.clip((1.0 - e) / 0.04, 0, 1)
    c = mix(c, np.broadcast_to(np.array([128, 96, 62], dtype=float), c.shape), mud * 0.8)
    c = mix(c, np.broadcast_to(np.array([88, 66, 44], dtype=float), c.shape), wet * 0.85)
    depth = np.clip(1 - e, 0, 1)
    ripples = 0.92 + 0.12 * noise(n, 70, rng, 2)
    shallow = np.array([96, 140, 128], dtype=float)
    deep = np.array([46, 92, 112], dtype=float)
    wcol = mix(np.broadcast_to(shallow, c.shape), np.broadcast_to(deep, c.shape), np.clip(depth * 2.2, 0, 1))
    c = mix(c, wcol * ripples[..., None], water)
    # ombres : rien dans la zone dégagée
    ns = s.shape[0]
    cl = ellipse(ns, cx, cz, rx + 330, rz + 330)
    s = mix(s, np.full_like(s, 250.0), np.clip((1.12 - cl) / 0.12, 0, 1))
    return c, s, (1.04, 0.94, 0.82)


THEMES = {"panda": paint_panda, "tiger": paint_tiger, "penguin": paint_penguin, "elephant": paint_elephant}


def flatten_pond(heights, rect, scale):
    """Relief des Éléphants : fond plat (le plus bas de la mare) avec un bord en pente douce."""
    h = np.asarray(heights.convert("L"), dtype=float)
    n = h.shape[0]
    cx, cz, rx, rz = ELEPHANT_POND(*rect)
    X, Z = np.meshgrid(np.arange(n) / (n - 1) * TERRAIN, np.arange(n) / (n - 1) * TERRAIN)
    e = np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)
    inside = e < 1.0
    floor = max(h[inside].min() - 4, 0)
    w = np.clip((1.35 - e) / 0.35, 0, 1)
    h = h * (1 - w) + floor * w
    return Image.fromarray(np.clip(np.round(h), 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- écriture


def paint(spec, b, preview_dir=None):
    import make_stadiums as S
    base = b.base
    rect = S.field_rect(b)
    rng = np.random.default_rng(spec["seed"])
    name = b.new
    c = np.asarray(Image.open(os.path.join(base.dir, "PS_C_%s.png" % base.name)).convert("RGB"), dtype=float)
    s = np.asarray(Image.open(os.path.join(base.dir, "PS_S_%s.png" % base.name)).convert("L"), dtype=float)
    objs = [(p[0], p[2]) for _, p in b.mesh_positions()] + b.tree_positions()
    c, s, hz_mul = THEMES[spec["key"]](c, s, rect, rng, spec, objs)
    s = shadow_blobs(s, b.added, s.shape[0])
    c8 = np.clip(np.round(c), 0, 255).astype(np.uint8)
    s8 = np.clip(np.round(s), 0, 255).astype(np.uint8)
    d = b.out_dir
    Image.fromarray(c8).save(os.path.join(d, "PS_C_%s.png" % name))
    Image.fromarray(np.stack([s8] * 3, -1)).save(os.path.join(d, "PS_S_%s.png" % name))
    heights = b.heights if b.heights is not None else base.heights
    heights.convert("RGB").save(os.path.join(d, "PS_H_%s.png" % name))
    # horizon : couleur moyenne du bord du sol repeint
    border = np.concatenate([c[:24].reshape(-1, 3), c[-24:].reshape(-1, 3), c[:, :24].reshape(-1, 3),
                             c[:, -24:].reshape(-1, 3)])
    hz = np.clip(border.mean(axis=0) * np.array(hz_mul), 0, 255).astype(np.uint8)
    Image.fromarray(np.broadcast_to(hz, (4, 4, 3)).copy()).save(os.path.join(d, "PS_C_%s_horizon.png" % name))
    if preview_dir:
        lit = c * np.asarray(Image.fromarray(s8).resize(c.shape[:2][::-1], Image.BILINEAR), dtype=float)[..., None] / 255
        im = Image.fromarray(np.clip(lit, 0, 255).astype(np.uint8)).resize((768, 768), Image.LANCZOS)
        px = im.load()
        for mesh, x, z in b.added:
            u, v = int(x / TERRAIN * 768), int(z / TERRAIN * 768)
            for du in (-1, 0, 1):
                for dv in (-1, 0, 1):
                    if 0 <= u + du < 768 and 0 <= v + dv < 768:
                        px[u + du, v + dv] = (255, 0, 0)
        im.save(os.path.join(preview_dir, "%s.png" % spec["key"]))
