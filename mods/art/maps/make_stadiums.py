"""Stades à domicile des 4 nouvelles équipes (2026-12-17, voir notes/stadiums.md) : Panda, Tigre, Pingouin, Éléphant.

Chaque stade part d'une map d'origine (game_pristine) et n'utilise que des décors 3D du jeu :
  - dossier neuf, du même nombre de lettres que celui de la map de base : tous les chemins internes
    (.\\Data\\Levels\\<base>\\PS_C_<base>.png...) se remplacent sur place, sans toucher aux tailles des blocs ;
  - ciel changé (tampon de taille fixe du bloc 9), maillages de la forêt changés (couche d'arbres, bloc 5203) ;
  - objets retirés, ou greffés depuis une autre map (bloc entier, nouveau numéro, lightmap recopiée sous le
    nouveau numéro : LMaps\\<maillage>_<numéro>.cmp), posés sur le relief (PS_H[z][x] / 255 x échelle du terrain) ;
  - sol repeint (PS_C : couleur, PS_S : ombres) par paint_stadiums.py, relief (PS_H) parfois retouché.

    py mods\\art\\maps\\make_stadiums.py [dossier d'aperçus]   ->  mods\\data\\Data\\Levels\\<stade>\\
"""
import math
import os
import random
import re
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mapfile as M  # noqa: E402
import paint_stadiums as P  # noqa: E402
import stadium_panda  # noqa: E402
import stadium_tiger  # noqa: E402
import stadium_penguin  # noqa: E402
import stadium_elephant  # noqa: E402

ROOT = M.ROOT
PRISTINE = M.PRISTINE_LEVELS
OUT = os.path.join(ROOT, "mods", "data", "Data", "Levels")
TERRAIN = 15000.0  # côté du terrain (unités du jeu), PS_C couvre tout le terrain

# ---------------------------------------------------------------- objets


class Obj:
    """Un objet de la map (bloc 3 de premier niveau)."""

    def __init__(self, chunk):
        self.chunk = chunk

    def _kid(self, cid):
        for k in self.chunk.kids or []:
            if k.cid == cid and k.kids is None:
                return k
        return None

    @property
    def cls(self):
        k = self._kid(23)
        return k.data[2:].decode("latin1") if k else None

    @property
    def mesh_path(self):
        k = self._kid(1001)
        if not k:
            return None
        ss = [s for _, s in M.strings(k.data)]
        return ss[ss.index("MeshName") + 1] if "MeshName" in ss else None

    @property
    def mesh(self):
        p = self.mesh_path
        return os.path.splitext(p.split("\\")[-1])[0] if p else None

    @property
    def oid(self):
        k = self._kid(20)
        return struct.unpack("<I", k.data)[0] if k and len(k.data) == 4 else None

    @oid.setter
    def oid(self, v):
        self._kid(20).data = struct.pack("<I", v)

    @property
    def pos(self):
        k = self._kid(4)
        return struct.unpack_from("<3f", k.data, 48)

    @pos.setter
    def pos(self, p):
        k = self._kid(4)
        d = bytearray(k.data)
        struct.pack_into("<3f", d, 48, *p)
        k.data = bytes(d)

    def yaw(self, deg):
        """Tourne l'objet autour de la verticale (les 3 premières lignes de la matrice : axes de l'objet)."""
        k = self._kid(4)
        f = list(struct.unpack("<16f", k.data))
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        for r in range(3):
            x, z = f[4 * r], f[4 * r + 2]
            f[4 * r], f[4 * r + 2] = x * c - z * s, x * s + z * c
        k.data = struct.pack("<16f", *f)

    def place(self, x, y, z, yaw_deg, size):
        """Matrice complète : rotation autour de la verticale, échelle uniforme, position (lignes = axes)."""
        c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        f = [size * c, 0, size * s, 0, 0, size, 0, 0, -size * s, 0, size * c, 0, x, y, z, 1]
        self._kid(4).data = struct.pack("<16f", *f)

    def set_mesh_path(self, path):
        k = self._kid(1001)
        b = path.encode("latin1")
        assert k.data.startswith(b"\x06\x08\x00MeshName") and k.data.endswith(b"\xff"), k.data[:20]
        k.data = b"\x06\x08\x00MeshName" + struct.pack("<H", len(b)) + b + b"\xff"

    def size(self):
        """Échelle de l'objet (norme du premier axe de la matrice)."""
        f = struct.unpack("<16f", self._kid(4).data)
        return math.sqrt(f[0] ** 2 + f[1] ** 2 + f[2] ** 2)

    def scale(self, mul):
        k = self._kid(4)
        f = list(struct.unpack("<16f", k.data))
        for i in range(12):
            if i % 4 != 3:
                f[i] *= mul
        k.data = struct.pack("<16f", *f)

    @property
    def name(self):
        k = self._kid(22)
        return M.strings(k.data, 1)[0][1] if k else None

    @name.setter
    def name(self, s):
        k = self._kid(22)
        b = s.encode("latin1")
        k.data = struct.pack("<H", len(b)) + b


def objects(root):
    return [Obj(k) for k in root.kids if k.cid == 3]


def mesh_objects(root):
    return [o for o in objects(root) if o.cls == "MeshObject"]


class Level:
    """Map de base chargée, plus ce qu'il faut pour poser des objets et recopier des lightmaps."""

    def __init__(self, name):
        self.name = name
        self.dir = os.path.join(PRISTINE, name)
        self.path = os.path.join(self.dir, name + ".map")
        self.root = M.load(self.path)
        raw = open(self.path, "rb").read()
        m = re.search(rb"PS_H_[^\x00]*\x00", raw)
        j = raw.find(struct.pack("<f", TERRAIN), m.end()) if m else -1
        self.height_scale = struct.unpack_from("<f", raw, j + 4)[0] if j >= 0 else None
        from PIL import Image
        hp = os.path.join(self.dir, "PS_H_%s.png" % name)
        self.heights = Image.open(hp).convert("L") if os.path.exists(hp) else None  # donneuses : pas besoin
        self.lmaps = {}  # (maillage en minuscules, numéro) -> [fichiers]
        ld = os.path.join(self.dir, "LMaps")
        for f in os.listdir(ld) if os.path.isdir(ld) else []:
            m = re.match(r"(.+)_(\d+)\.", f)
            if m:
                self.lmaps.setdefault((m.group(1).lower(), int(m.group(2))), []).append(f)

    def ground(self, x, z, heights=None):
        """Hauteur du sol en (x, z) : PS_H[z][x] interpolé."""
        h = heights or self.heights
        n = h.size[0] - 1
        u, v = x / TERRAIN * n, z / TERRAIN * n
        i0, j0 = int(v), int(u)
        fi, fj = v - i0, u - j0
        i1, j1 = min(i0 + 1, n), min(j0 + 1, n)
        p = h.load()
        val = (p[j0, i0] * (1 - fi) * (1 - fj) + p[j0, i1] * fi * (1 - fj) + p[j1, i0] * (1 - fi) * fj + p[j1, i1] * fi * fj)
        return val / 255.0 * self.height_scale


_CACHE = {}


def level(name):
    if name not in _CACHE:
        _CACHE[name] = Level(name)
    return _CACHE[name]


def donor(map_name, mesh):
    """Premier objet d'un maillage dans une map d'origine (avec sa lightmap s'il en a une)."""
    lv = level(map_name)
    for o in mesh_objects(lv.root):
        if o.mesh and o.mesh.lower() == mesh.lower():
            return lv, o
    raise KeyError("%s : pas de %s" % (map_name, mesh))


# ---------------------------------------------------------------- construction d'un stade


class Builder:
    def __init__(self, spec):
        self.spec = spec
        self.base = level(spec["base"])
        self.root = self.base.root.copy()
        self.new = spec["folder"]
        assert len(self.new) == len(spec["base"]), (self.new, spec["base"])
        self.out_dir = os.path.join(OUT, self.new)
        self.next_id = 1 + max(o.oid or 0 for o in objects(self.root))
        self.lmap_copies = []  # (dossier source, fichier source, nom cible)
        self.heights = None  # PS_H retouché (PIL) ou None
        self.rng = random.Random(spec["seed"])
        self.added = []  # (maillage, x, z) des objets greffés, pour leurs ombres au sol
        self.hscale = self.base.height_scale
        self.hworld = None  # relief neuf (tableau 129², unités du jeu) ou None
        self.new_cmps = []  # (nom du maillage, numéro, meshkit.Mesh, yaw) : éclairage des objets neufs
        self.extra_files = []  # (chemin source, chemin relatif dans Data) : maillages et textures neufs

    def ground(self, x, z):
        if self.hworld is None:
            return self.base.ground(x, z, self.heights)
        h = self.hworld
        n = h.shape[0] - 1
        u = min(max(x / TERRAIN * n, 0), n - 1e-6)
        v = min(max(z / TERRAIN * n, 0), n - 1e-6)
        j0, i0 = int(u), int(v)
        fj, fi = u - j0, v - i0
        return float(h[i0, j0] * (1 - fi) * (1 - fj) + h[i0 + 1, j0] * fi * (1 - fj) + h[i0, j0 + 1] * (1 - fi) * fj
                     + h[i0 + 1, j0 + 1] * fi * fj)

    def _block(self, cid):
        for ch, _, _ in self.root.walk():
            if ch.cid == cid and ch.kids is None:
                return ch
        raise KeyError(cid)

    def set_height_scale(self, scale):
        """Échelle du relief (bloc 2000, le float après 15000.0 qui suit le chemin de PS_H)."""
        ch = self._block(2000)
        d = bytearray(ch.data)
        j = d.find(struct.pack("<f", TERRAIN), d.find(b".png\x00"))
        assert struct.unpack_from("<f", d, j + 4)[0] == self.hscale, "échelle du relief introuvable"
        struct.pack_into("<f", d, j + 4, scale)
        ch.data = bytes(d)
        self.hscale = scale

    def replace_in_blocks(self, cids, old, new):
        """Remplace une chaîne à zéro final dans des blocs bruts (les listes à 128 octets fixes gardent leur taille)."""
        for ch, _, _ in self.root.walk():
            if ch.cid in cids and ch.kids is None and old in ch.data:
                d = ch.data
                if ch.cid == 12:  # liste des maillages : entrées de 128 octets
                    i = d.find(old)
                    j = d.find(b"\0", i)
                    a = d.rfind(b".\\Data", 0, i)
                    path = d[a:j].replace(old, new)
                    d = d[:a] + path.ljust(128, b"\0") + d[a + 128:]
                else:
                    d = d.replace(old + b"\0", new + b"\0")
                ch.data = d

    def set_water(self, level):
        """Niveau de l'eau (bloc 26, float à l'octet 8) ; l'eau couvre toute la map, visible là où le sol est plus bas."""
        ch = self._block(26)
        d = bytearray(ch.data)
        struct.pack_into("<f", d, 8, level)
        ch.data = bytes(d)

    def water_level(self):
        return struct.unpack_from("<f", self._block(26).data, 8)[0]

    def add_new(self, mesh_name, mesh, x, z, yaw=0.0, size=1.0, y=None, dy=0.0):
        """Pose un objet neuf (Data\\Meshes\\Objects\\<mesh_name>.3DA) ; son éclairage .cmp est calculé ici."""
        lv, src = donor("Kurczaki", "Lawka")
        o = Obj(src.chunk.copy())
        oid = self.next_id
        self.next_id += 1
        o.oid = oid
        o.name = "%s%d" % (mesh_name, oid)
        o.set_mesh_path("Data\\Meshes\\Objects\\%s.3DA" % mesh_name)
        yy = (self.ground(x, z) if y is None else y) + dy
        o.place(x, yy, z, yaw, size)
        self.added.append((mesh_name, x, z))
        self.new_cmps.append((mesh_name, oid, mesh, yaw))
        last = max(i for i, k in enumerate(self.root.kids) if k.cid == 3)
        self.root.kids.insert(last + 1, o.chunk)
        return o

    def set_vegetation(self, meshes, instances):
        """Réécrit la couche d'arbres (bloc 12) : grille 8x8 de cases de 2000, une entrée par instance, puis la liste
        `u32 n` + n × (128 octets de chemin, u32 type, f) : textures d'herbe (.png, type 2) puis maillages (type 0).
        Une instance désigne son maillage par son rang dans cette liste. La longueur varie selon la map (Zaby 9,
        Goryle 7, Niedzwiedzie et Zyrafy 2) : on garde les textures et on met nos maillages à la suite.

        meshes : (chemin .\\Data\\Meshes\\Objects\\X.3DA, rayon englobant) ;
        instances : (emplacement 0..len(meshes)-1, x, z, yaw, échelle, teinte 0..1).
        """
        ch = self._block(12)
        d = ch.data
        assert struct.unpack_from("<6f2I", d, 0)[6:] == (8, 8)
        # fin : la liste
        for k in range(64):
            tail = len(d) - 4 - 136 * k
            if tail >= 32 and struct.unpack_from("<I", d, tail)[0] == k:
                break
        else:
            raise ValueError("bloc 12 : liste des maillages introuvable")
        texs = [d[tail + 4 + 136 * i:tail + 4 + 136 * (i + 1)] for i in range(k)]
        texs = [e for e in texs if e[:128].split(b"\0")[0].lower().endswith(b".png")]
        first = len(texs)
        names = bytearray(struct.pack("<I", first + len(meshes)) + b"".join(texs))
        for path, _ in meshes:
            names += path.encode("latin1").ljust(128, b"\0") + struct.pack("<If", 0, 1.0)
        # bloc 30 (voisin dans le bloc 8) : 32 octets par entrée de la liste, (3,3,3,3,5,5,5,5) pour une texture,
        # zéros pour un maillage. Sa longueur doit suivre celle de la liste : sinon le jeu écrase sa mémoire au
        # chargement et ne trouve plus le ballon ni les repères du terrain (Tigre, 2026-12-17).
        b30 = self._block(30)
        assert len(b30.data) == 32 * k, (len(b30.data), k)
        b30.data = struct.pack("<8f", 3, 3, 3, 3, 5, 5, 5, 5) * first + b"\0" * (32 * len(meshes))
        cells = [[] for _ in range(64)]
        for slot, x, z, yaw, sc, tint in instances:
            if not (0 <= x < 16000 and 0 <= z < 16000):
                continue
            if self.in_entry(x, z):
                continue
            c = int(z // 2000) * 8 + int(x // 2000)
            cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            y = self.ground(x, z)
            rec = struct.pack("<16fIffI", sc * cs, 0, sc * sn, 0, 0, sc, 0, 0, -sc * sn, 0, sc * cs, 0, x, y, z, 1,
                              first + slot, meshes[slot][1], tint, 0)
            cells[c].append(rec)
        out = bytearray(d[:32])
        for c in cells:
            out += struct.pack("<I", len(c)) + b"".join(c)
        out += names
        ch.data = bytes(out)
        return sum(len(c) for c in cells)

    def update_grass_sprites(self, keep):
        """Touffes d'herbe (bloc 18) : hauteur recalée sur le relief neuf, touffes retirées là où keep(x, z) est faux.
        Cases : f ymin, f ymax, n × u16 (nombre de touffes par texture, n = textures de la liste : 3 chez les Grenouilles, 2 chez les Girafes), puis 24 octets par touffe (x y z w h rvb 0)."""
        ch = self._block(18)
        d = ch.data
        o = d.rfind(b".png") + 5
        out = bytearray(d[:o])
        nt = d[:o].count(b".png")
        fmt = "<2f%dH" % nt
        kept = dropped = 0
        for c in range(64):
            cnts = struct.unpack_from(fmt, d, o)[2:]
            o += struct.calcsize(fmt)
            groups = []
            ys = []
            for cnt in cnts:
                g = []
                for k in range(cnt):
                    x, y, z, w, h = struct.unpack_from("<5f", d, o)
                    tail = d[o + 20:o + 24]
                    o += 24
                    off = y - self.base.ground(x, z, None)
                    if not keep(x, z):
                        dropped += 1
                        continue
                    ny = self.ground(x, z) + max(off, -5.0)
                    g.append(struct.pack("<5f", x, ny, z, w, h) + tail)
                    ys += [ny, ny + h]
                    kept += 1
                groups.append(g)
            if ys:
                hdr = struct.pack(fmt, min(ys) - 10, max(ys) + 10, *[len(g) for g in groups])
            else:
                hdr = struct.pack(fmt, 1e30, -1e30, *([0] * nt))
            out += hdr + b"".join(b"".join(g) for g in groups)
        assert len(d) - o == struct.calcsize(fmt), (o, len(d))  # case vide finale
        out += d[o:]
        ch.data = bytes(out)
        return kept, dropped

    def remove(self, pred):
        keep, n = [], 0
        for k in self.root.kids:
            if k.cid == 3 and Obj(k).cls == "MeshObject" and pred(Obj(k)):
                n += 1
                continue
            keep.append(k)
        self.root.kids = keep
        return n

    def add(self, map_name, mesh, x, z, yaw=None, scale=1.0, dy=0.0, size=None):
        """Greffe un objet ; size : échelle absolue (sinon celle de l'objet donneur, fois scale)."""
        lv, src = donor(map_name, mesh)
        o = Obj(src.chunk.copy())
        oid = self.next_id
        self.next_id += 1
        old = o.oid
        o.oid = oid
        o.name = "%s%d" % (mesh, oid)
        if yaw is None:
            yaw = self.rng.uniform(0, 360)
        o.yaw(yaw)
        if size is not None:
            scale *= size / o.size()
        if scale != 1.0:
            o.scale(scale)
        o.pos = (x, self.base.ground(x, z, self.heights) + dy, z)
        self.added.append((mesh, x, z))
        for f in lv.lmaps.get((mesh.lower(), old), []):
            self.lmap_copies.append((os.path.join(lv.dir, "LMaps"), f, f.replace("_%d." % old, "_%d." % oid)))
        # avant les blocs de fin de map (après le dernier objet)
        last = max(i for i, k in enumerate(self.root.kids) if k.cid == 3)
        self.root.kids.insert(last + 1, o.chunk)
        return o

    def replace(self, pred, choices, keep_yaw=False):
        """Remplace chaque objet qui répond à pred par un objet greffé (choix tournant dans choices) au même endroit."""
        n = 0
        olds = [Obj(k) for k in self.root.kids if k.cid == 3 and Obj(k).cls == "MeshObject" and pred(Obj(k))]
        for i, o in enumerate(olds):
            x, y, z = o.pos
            map_name, mesh, size = choices[i % len(choices)]
            self.root.kids.remove(o.chunk)
            self.add(map_name, mesh, x, z, size=size)
            n += 1
        return n

    def tree_meshes(self, old_new):
        """Couche d'arbres (bloc 5203) : remplace les chemins de maillage (chaînes à zéro final)."""
        for ch, _, _ in self.root.walk():
            if ch.cid == 5203 and ch.kids is None:
                d = ch.data
                for old, new in old_new.items():
                    a = b"\\Objects\\" + old.encode() + b".3DA\x00"
                    assert a in d, (old, self.spec["base"])
                    d = d.replace(a, b"\\Objects\\" + new.encode() + b".3DA\x00")
                ch.data = d
                return
        raise KeyError("pas de couche d'arbres")

    def tree_positions(self):
        """Positions (x, z) des arbres de la couche (heuristique de clear_view : matrice + position)."""
        import clear_view
        raw = self.root.to_bytes()
        return [(x, z) for _, x, _, z in clear_view.trees(raw)]

    def entry_zone(self, pad=350.0):
        """Rectangle (x0, x1, z0, z1) qui couvre les points de départ hors du terrain (entrée des joueurs et de
        l'arbitre) et le couloir jusqu'au terrain. La couche d'arbres a des collisions : une plante posée là bloque
        les joueurs au coup d'envoi (Tigre, 2026-12-17 : départs jusqu'à 1450 unités du terrain chez les Gorilles)."""
        xmin, xmax, zmin, zmax = field_rect(self)
        pts = []
        for o in objects(self.root):
            if o.cls and o.cls.startswith("SpawnPoint"):
                x, _, z = o.pos
                if not (xmin <= x <= xmax and zmin <= z <= zmax):
                    pts.append((x, z))
        if not pts:
            return None
        xs, zs = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1 = min(xs) - pad, max(xs) + pad
        z0, z1 = min(zs) - pad, max(zs) + pad
        # couloir jusqu'au bord du terrain le plus proche (côté caméra : x < xmin)
        if x1 < xmin + pad:
            x1 = xmin
        elif x0 > xmax - pad:
            x0 = xmax
        return (x0, x1, z0, z1)

    def in_entry(self, x, z):
        if not hasattr(self, "_entry"):
            self._entry = self.entry_zone()
        e = self._entry
        return e is not None and e[0] <= x <= e[1] and e[2] <= z <= e[3]

    def mesh_positions(self):
        return [(o.mesh, o.pos) for o in mesh_objects(self.root)]

    def reground_spawns(self):
        """Points de départ (SpawnPoint*) recalés sur le relief neuf, à la même hauteur au-dessus du sol que dans la
        map de base. Le jeu teste l'arrivée d'un joueur à sa place en 3D (GoalGoToPos) : un point resté à la hauteur
        de l'ancien relief n'est jamais atteint et la mi-temps reste bloquée sur l'écran sombre (Pingouin, points
        de l'entrée 50 à 90 unités au-dessus de la banquise, 2026-12-19)."""
        if self.hworld is None and self.heights is None:
            return 0.0
        worst = 0.0
        for o in objects(self.root):
            if o.cls and o.cls.startswith("SpawnPoint"):
                x, y, z = o.pos
                off = min(max(y - self.base.ground(x, z, None), 0.0), 20.0)
                ny = self.ground(x, z) + off
                worst = max(worst, abs(ny - y))
                o.pos = (x, ny, z)
        return worst

    def finish(self):
        moved = self.reground_spawns()
        if moved > 1.0:
            print("%-13s points de départ recalés sur le relief (jusqu'à %.0f unités)" % (self.new, moved))
        raw = self.root.to_bytes()
        base = self.spec["base"]
        # chemins internes : même longueur, sans tenir compte des majuscules
        raw = re.sub(re.escape(base).encode(), self.new.encode(), raw, flags=re.I)
        # ciel : tampon fixe, chaîne à zéro final
        m = re.search(rb"\\Sky\\(Niebo[A-Za-z]+\.3DA)\x00", raw, flags=re.I)
        start = m.start(1)
        old_len = len(m.group(1))
        nb = self.spec["sky"].encode() + b".3DA"
        span = max(old_len, len(nb)) + 1
        # tampon de 0x390 octets (bloc 11) : après le zéro final il ne reste que des zéros ou des restes d'un nom
        # plus ancien, qu'on peut écraser
        assert b"\x0b\x00\x90\x03\x00\x00.\\Data\\" in raw[start - 32:start], "ciel : tampon inattendu"
        raw = raw[:start] + nb.ljust(span, b"\x00") + raw[start + span:]
        os.makedirs(self.out_dir, exist_ok=True)
        with open(os.path.join(self.out_dir, self.new + ".map"), "wb") as f:
            f.write(raw)
        # vérification : la map écrite se relit et garde la même structure de premier niveau
        back = M.load(os.path.join(self.out_dir, self.new + ".map"))
        assert len(back.kids) == len(self.root.kids)
        # lightmaps : celles de la base, plus celles des objets greffés
        ld = os.path.join(self.out_dir, "LMaps")
        if os.path.isdir(ld):
            shutil.rmtree(ld)
        os.makedirs(ld)
        src_ld = os.path.join(self.base.dir, "LMaps")
        for f in os.listdir(src_ld):
            shutil.copy(os.path.join(src_ld, f), ld)
        for d, f, g in self.lmap_copies:
            shutil.copy(os.path.join(d, f), os.path.join(ld, g))
        if self.new_cmps:
            import meshkit
            for name, oid, mesh, yaw in self.new_cmps:
                meshkit.write_cmp(mesh, os.path.join(ld, "%s_%d.cmp" % (name, oid)), "%s%d" % (name, oid), oid, yaw)
        return raw


def build(spec, preview_dir=None):
    b = Builder(spec)
    spec["edit"](b)
    b.finish()
    (spec.get("paint") or P.paint)(spec, b, preview_dir)
    print("%-13s <- %-13s %d objets, ciel %s" % (b.new, spec["base"], len(mesh_objects(b.root)), spec["sky"]))
    return b


# ---------------------------------------------------------------- les quatre stades

def field_rect(lv_or_builder):
    """(xmin, xmax, zmin, zmax) du terrain de jeu."""
    import clear_view
    root = lv_or_builder.root
    return clear_view.field(root.to_bytes())


def edit_penguin(b):
    # banquise : la forêt de sapins devient des congères et des blocs de glace, les sapins posés deviennent
    # des igloos et des bonshommes de neige
    b.tree_meshes({"choinkaZima2": "zaspa", "choinkaZima1": "iglo"})
    n = b.replace(lambda o: o.mesh.lower().startswith("choinka"),
                  [("Niedzwiedzie", "iglo", 1.8), ("Niedzwiedzie", "balwan", 1.5), ("Niedzwiedzie", "zaspa", 1.5)])
    xmin, xmax, zmin, zmax = field_rect(b)
    # bonshommes de neige le long de la touche du fond (côté x élevé : face à la caméra)
    for k in range(5):
        z = zmin + (zmax - zmin) * (0.1 + 0.2 * k)
        b.add("Niedzwiedzie", "balwan", xmax + 750 + b.rng.uniform(-80, 80), z, yaw=b.rng.uniform(150, 210), size=1.3)
    for k in range(3):
        b.add("Niedzwiedzie", "sanki", xmax + 1000 + b.rng.uniform(-100, 100), zmin + (zmax - zmin) * (0.25 + 0.25 * k), size=2.0)
    return n


def edit_elephant(b):
    # point d'eau : la mare remplace des arbres d'un côté du terrain ; jeep, tente et puits des Lions
    xmin, xmax, zmin, zmax = field_rect(b)
    pond = P.ELEPHANT_POND(xmin, xmax, zmin, zmax)
    cx, cz, rx, rz = pond
    b.heights = P.flatten_pond(b.base.heights, (xmin, xmax, zmin, zmax), b.base.height_scale)
    b.remove(lambda o: ((o.pos[0] - cx) / (rx + 250)) ** 2 + ((o.pos[2] - cz) / (rz + 250)) ** 2 < 1.0)
    b.add("Lwy", "Jeep", cx + rx * 0.1, cz + rz + 500, yaw=70, size=2.4)
    b.add("Lwy", "NamiotSzejka", xmax + 1800, zmin + (zmax - zmin) * 0.72, yaw=200, size=2.1)
    b.add("Lwy", "Studnia", xmax + 1100, zmin + (zmax - zmin) * 0.9, size=1.8)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.4
        b.add("Zyrafy", "glaz", cx + (rx + 120) * math.cos(a), cz + (rz + 120) * math.sin(a), size=b.rng.uniform(1.0, 1.8))
    for k in range(4):
        a = 2 * math.pi * k / 4 + 1.1
        b.add("Zyrafy", "Krzew_Sawanna", cx + (rx + 320) * math.cos(a), cz + (rz + 320) * math.sin(a), size=b.rng.uniform(1.5, 2.2))


def edit_tiger(b):
    # jungle : palmiers et plantes autour du terrain, champignons ; la forêt devient palmiers et grands arbres
    b.tree_meshes({"drzewo_wielkie1": "palmaTropik1"})
    xmin, xmax, zmin, zmax = field_rect(b)
    palms = ["palmaTropik", "palmaTropik1", "palmaTropik2"]
    # rien côté caméra (x petits) : un palmier y masquerait le jeu (voir clear_view.py)
    for k in range(7):
        z = zmin + (zmax - zmin) * (0.04 + 0.153 * k)
        x = xmax + 650 + b.rng.uniform(-80, 250)
        b.add("E2CutDownTrees", palms[k % 3], x, z, size=b.rng.uniform(1.5, 2.0))
    for k in range(8):
        z = zmin + (zmax - zmin) * (0.08 + 0.12 * k)
        b.add("Byki", ["roslinka1", "roslinka2", "roslinka3"][k % 3], xmax + 320 + b.rng.uniform(-50, 50), z, size=1.5)
    for k in range(5):
        b.add("Zaby", "muchomor", xmax + 420 + b.rng.uniform(-80, 80), zmin + (zmax - zmin) * (0.15 + 0.17 * k), size=1.0)


def edit_panda(b):
    # jardin zen : pierres et bancs à la place des champignons, lanternes de pierre (rochers) au bord de l'étang
    b.replace(lambda o: o.mesh.lower() == "muchomor", [("Zaby", "glazLas", 1.2)])
    xmin, xmax, zmin, zmax = field_rect(b)
    for k in range(4):
        b.add("Kurczaki", "Lawka", xmax + 450, zmin + (zmax - zmin) * (0.2 + 0.2 * k), yaw=90, size=1.5)
    for k in range(6):
        b.add("Zaby", "glazLas", xmax + 700 + b.rng.uniform(-80, 80), zmin + (zmax - zmin) * (0.1 + 0.16 * k), size=b.rng.uniform(0.9, 1.4))
    for k in range(4):
        b.add("Zaby", "kwiatek", xmax + 560, zmin + (zmax - zmin) * (0.3 + 0.13 * k), size=1.8)


SPECS = [
    dict(team=12, level=21, key="panda", base="Zaby", folder="Pand", sky="NieboZachod", seed=12, edit=stadium_panda.edit,
         paint=stadium_panda.paint),
    dict(team=13, level=22, key="tiger", base="Goryle", folder="Tygrys", sky="NieboUpal", seed=13, edit=stadium_tiger.edit,
         paint=stadium_tiger.paint),
    dict(team=14, level=23, key="penguin", base="Niedzwiedzie", folder="PingwinyLody", sky="NieboZorza", seed=14,
         edit=stadium_penguin.edit, paint=stadium_penguin.paint),
    dict(team=15, level=24, key="elephant", base="Zyrafy", folder="Slonie", sky="NieboPustynia", seed=15,
         edit=stadium_elephant.edit, paint=stadium_elephant.paint),
]


def main():
    prev = sys.argv[1] if len(sys.argv) > 1 else None
    only = sys.argv[2:] if len(sys.argv) > 2 else None
    if prev:
        os.makedirs(prev, exist_ok=True)
    for spec in SPECS:
        if only and spec["key"] not in only:
            continue
        build(spec, prev)


if __name__ == "__main__":
    main()
