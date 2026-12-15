"""Dégage la vue de la caméra sur les maps où le décor passe devant quand on dézoome (Requin, Dino).

Les arbres d'une map (couche « Drzewa » du .map, positions déjà calculées par l'éditeur) et les objets de décor
(MeshObject : buissons, rochers, chaises longues...) qui se trouvent entre la caméra et le terrain sont enfoncés
loin sous le sol. Le fichier garde sa taille et sa structure : seules des coordonnées Y changent.

Zone dégagée (la caméra « horizontale » est du côté des x petits, voir SoccerCamera.m_vCamModeHorizontal) :
  - tout le côté proche de la caméra : x < ligne de touche proche + NEAR_MARGIN ;
  - derrière les buts (z hors du terrain), sur la moitié proche de la caméra.
Le côté opposé (le fond de l'image) garde son décor.

    py mods\\art\\maps\\clear_view.py            # écrit mods\\data\\Data\\Levels\\<map>\\<map>.map + plans de contrôle
"""
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PRISTINE = os.path.join(ROOT, "game_pristine", "Data", "Levels")
OUT = os.path.join(ROOT, "mods", "data", "Data", "Levels")

MAPS = ["Rekiny", "Dinozaury"]
NEAR_MARGIN = 150.0   # au-delà de la ligne de touche proche, vers le terrain
SINK = 50000.0        # de combien on enfonce un objet retiré

# Objets de jeu ou d'interface, jamais touchés
KEEP = ("bramka", "slupek", "choragiewka", "dot", "pilka.3da", "zarowka", "niebo")


def field(d):
    """Coins du terrain (FieldCorner) : (xmin, xmax, zmin, zmax)."""
    pts = []
    for m in re.finditer(rb"FieldCorner", d):
        for i in range(m.end(), m.end() + 600):
            x, y, z, w = struct.unpack_from("<4f", d, i)
            if w == 1.0 and 500 < abs(x) < 30000 and 500 < abs(z) < 30000:
                pts.append((x, z))
                break
    assert len(pts) == 4, pts
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return min(xs), max(xs), min(zs), max(zs)


def is_matrix(d, i):
    """Les 12 floats avant la position : matrice rotation × échelle (valeurs petites, pas toutes nulles)."""
    try:
        f = struct.unpack_from("<12f", d, i - 48)
    except struct.error:
        return False
    return all(abs(v) < 20 for v in f) and any(abs(v) > 0.05 for v in f)


def trees(d):
    """Positions des arbres de la couche Drzewa : liste de (offset de x, x, y, z)."""
    a = d.find(b"Drzewa")
    if a < 0:
        return []
    # la couche s'arrête à la liste des maillages qui suit (le premier objet nommé MeshObject5)
    b = d.find(b"MeshObject5", a)
    out = []
    i = a
    while i < b - 16:
        x, y, z, w = struct.unpack_from("<4f", d, i)
        if w == 1.0 and 500 < x < 30000 and -2000 < y < 5000 and 500 < z < 30000 and is_matrix(d, i):
            out.append((i, x, y, z))
            i += 16
        else:
            i += 1
    return out


def objects(d):
    """Objets de décor (MeshName ...3DA) : liste de (offset de x, x, y, z, nom)."""
    out = []
    for m in re.finditer(rb"MeshName", d):
        e = d.find(b".3", m.end(), m.end() + 200)
        if e < 0:
            continue
        name = d[m.end():e + 4].split(b"\\")[-1].decode("latin1").lower()
        if any(k in name for k in KEEP):
            continue
        for i in range(e, e + 400):
            x, y, z, w = struct.unpack_from("<4f", d, i)
            if w == 1.0 and 500 < x < 30000 and -2000 < y < 5000 and 500 < z < 30000 and is_matrix(d, i):
                out.append((i, x, y, z, name))
                break
    return out


def in_view(x, z, f):
    xmin, xmax, zmin, zmax = f
    if x < xmin + NEAR_MARGIN:
        return True
    if (z < zmin or z > zmax) and x < (xmin + xmax) / 2:
        return True
    return False


def preview(path, f, kept, removed):
    from PIL import Image, ImageDraw
    allp = kept + removed
    x0 = min(p[0] for p in allp) - 300
    x1 = max(p[0] for p in allp) + 300
    z0 = min(p[1] for p in allp) - 300
    z1 = max(p[1] for p in allp) + 300
    s = 900 / max(x1 - x0, z1 - z0)
    # comme à l'écran en caméra horizontale : z de gauche à droite, x vers le haut (caméra en bas)
    W, H = int((z1 - z0) * s) + 20, int((x1 - x0) * s) + 60
    img = Image.new("RGB", (W, H), (30, 30, 30))
    dr = ImageDraw.Draw(img)

    def P(x, z):
        return 10 + (z - z0) * s, 10 + (x1 - x) * s

    xmin, xmax, zmin, zmax = f
    a, b = P(xmax, zmin), P(xmin, zmax)
    dr.rectangle([a, b], outline=(255, 255, 255), width=2)
    for x, z in kept:
        cx, cy = P(x, z)
        dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(60, 200, 60))
    for x, z in removed:
        cx, cy = P(x, z)
        dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(230, 60, 60))
    dr.text((10, H - 40), "camera en bas   vert = garde   rouge = retire", fill=(255, 255, 255))
    img.save(path)


def main():
    prev_dir = sys.argv[1] if len(sys.argv) > 1 else None
    for name in MAPS:
        src = os.path.join(PRISTINE, name, name + ".map")
        d = bytearray(open(src, "rb").read())
        f = field(d)
        kept, removed = [], []
        items = [(i, x, y, z, "arbre") for i, x, y, z in trees(d)] + objects(d)
        counts = {}
        for i, x, y, z, what in items:
            if in_view(x, z, f):
                struct.pack_into("<f", d, i + 4, y - SINK)
                removed.append((x, z))
                counts[what] = counts.get(what, 0) + 1
            else:
                kept.append((x, z))
        dst_dir = os.path.join(OUT, name)
        os.makedirs(dst_dir, exist_ok=True)
        with open(os.path.join(dst_dir, name + ".map"), "wb") as fo:
            fo.write(d)
        print("%s : %d retirés sur %d  %s" % (name, len(removed), len(items), counts))
        if prev_dir:
            preview(os.path.join(prev_dir, name + ".png"), f, kept, removed)


if __name__ == "__main__":
    main()
