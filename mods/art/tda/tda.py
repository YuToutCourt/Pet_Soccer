"""Lecture et réécriture des modèles .3DA de ChromeEngine (Pet Soccer).

Format relevé dans ChromeEngine.dll (FUN_10179690 : vérifie "3DA_" + version 0x101 puis
transforme les offsets du fichier en pointeurs) et sur mis.3DA / pantera.3DA.
Voir notes/3da-format.md.

Le fichier est une image mémoire : tous les « pointeurs » sont des offsets absolus dans le
fichier. On peut donc remplacer les tableaux d'un maillage en les ajoutant en fin de fichier
et en corrigeant l'en-tête du nœud, sans déplacer aucun autre nœud (os et pistes d'animation
restent intacts, octet pour octet).

Nécessite numpy (Python du système, ou celui de Blender : D:/Blender/5.3/python/bin/python.exe).
"""
import struct
import numpy as np

MAGIC = b"3DA_"
NODE_HDR = 0x9C
SKIN_ENTRY = 36
# types de nœud
T_STATIC, T_SKINNED, T_DUMMY, T_BONE = 1, 2, 3, 4
# index des pointeurs dans l'en-tête de nœud (offset 0x6c + 4*i)
P_POS, P_ROT, P_SCL, P_UNK, P_FACES, P_FMAT, P_TFACES, P_UVS, P_VERTS, P_NORMS, P_SKIN = range(11)


class Mesh:
    """Tableaux d'un nœud maillage (type 1 ou 2), dans l'espace local du nœud."""

    def __init__(self, verts, norms, faces, fmat, tfaces, uvs, skin=None):
        self.verts = np.asarray(verts, np.float32).reshape(-1, 3)
        self.norms = np.asarray(norms, np.float32).reshape(-1, 3)
        self.faces = np.asarray(faces, np.uint16).reshape(-1, 3)
        self.fmat = np.asarray(fmat, np.uint16).reshape(-1)
        self.tfaces = np.asarray(tfaces, np.uint16).reshape(-1, 3)
        self.uvs = np.asarray(uvs, np.float32).reshape(-1, 2)
        # skin : tableau structuré (b0, b1, off0[3], off1[3], w0, w1)
        self.skin = skin

    @property
    def V(self):
        return len(self.verts)

    @property
    def F(self):
        return len(self.faces)

    @property
    def T(self):
        return len(self.uvs)


SKIN_DTYPE = np.dtype([("b0", "<u2"), ("b1", "<u2"), ("off0", "<f4", 3), ("off1", "<f4", 3),
                       ("w0", "<f4"), ("w1", "<f4")])
assert SKIN_DTYPE.itemsize == SKIN_ENTRY


class Node:
    def __init__(self, data, index, off):
        self.index = index
        self.off = off
        self.type = struct.unpack_from("<I", data, off)[0]
        self.name = data[off + 4:off + 36].split(b"\0")[0].decode("latin-1")
        self.counts = list(struct.unpack_from("<9I", data, off + 0x24))
        self.bbox = struct.unpack_from("<6f", data, off + 0x50)
        self.parent = struct.unpack_from("<H", data, off + 0x68)[0]
        self.ptr = list(struct.unpack_from("<11I", data, off + 0x6C))
        self.next = struct.unpack_from("<I", data, off + 0x98)[0]
        self.mesh = None
        if self.type in (T_STATIC, T_SKINNED):
            V, F, T = self.counts[0], self.counts[1], self.counts[7]
            fr = lambda p, dt, n: np.frombuffer(data, dt, n, self.ptr[p]).copy()
            skin = None
            if self.type == T_SKINNED:
                skin = np.frombuffer(data, SKIN_DTYPE, V, self.ptr[P_SKIN]).copy()
            self.mesh = Mesh(fr(P_VERTS, "<f4", V * 3), fr(P_NORMS, "<f4", V * 3),
                             fr(P_FACES, "<u2", F * 3), fr(P_FMAT, "<u2", F),
                             fr(P_TFACES, "<u2", F * 3), fr(P_UVS, "<f4", T * 2), skin)

    def __repr__(self):
        return f"<Node {self.index} type={self.type} {self.name!r} parent={self.parent}>"


class Model:
    def __init__(self, path):
        self.path = path
        self.data = bytearray(open(path, "rb").read())
        d = self.data
        if d[:4] != MAGIC or struct.unpack_from("<I", d, 4)[0] != 0x101:
            raise ValueError(f"{path}: pas un .3DA version 0x101")
        self.node_count, self.frames = struct.unpack_from("<II", d, 8)
        self.materials = []
        mat_count = struct.unpack_from("<I", d, 0x1490)[0]
        for i in range(mat_count):
            self.materials.append(d[0x10 + 0xA4 * i:0x10 + 0xA4 * i + 0x80].split(b"\0")[0].decode("latin-1"))
        self.nodes = []
        off = struct.unpack_from("<I", d, 0x149C)[0]
        for i in range(self.node_count):
            n = Node(d, i, off)
            self.nodes.append(n)
            off += n.next
        try:
            self.normals_file = open(path + ".normals", "rb").read()
        except OSError:
            self.normals_file = None

    def node(self, name):
        for n in self.nodes:
            if n.name == name:
                return n
        raise KeyError(name)

    def skinned(self):
        return [n for n in self.nodes if n.type == T_SKINNED]

    # -- normales par os (fichier .normals) -------------------------------------------
    def bone_normals(self):
        """{index nœud: (V,6) normales dans l'espace de b0 puis de b1}"""
        out, o = {}, 0
        for n in self.skinned():
            V = n.mesh.V
            out[n.index] = np.frombuffer(self.normals_file, "<f4", V * 6, o).reshape(V, 6).copy()
            o += V * 24
        return out

    # -- matrices de liaison des os -----------------------------------------------------
    def bind_matrices(self, min_samples=4, max_res=0.05):
        """Pour chaque os, similitude (s, R, t) telle que  v_local_maillage = s*R@offset + t.

        Ajustée (Umeyama) sur les sommets de tous les LOD rattachés à un seul os (w0 == 1),
        puis sur tous les échantillons si pas assez. Renvoie {os: (s, R, t, résidu max)}.
        """
        samples = {}
        for n in self.skinned():
            m = n.mesh
            for k in range(m.V):
                e = m.skin[k]
                single = e["b0"] == e["b1"] or e["w1"] == 0
                samples.setdefault(int(e["b0"]), []).append((e["off0"], m.verts[k], single))
                if e["b1"] != e["b0"]:
                    samples.setdefault(int(e["b1"]), []).append((e["off1"], m.verts[k], False))
        out = {}
        for b, p in samples.items():
            sel = [x for x in p if x[2]]
            if len(sel) < min_samples:
                sel = p
            L = np.array([x[0] for x in sel], np.float64)
            W = np.array([x[1] for x in sel], np.float64)
            fit = _umeyama(L, W)
            # écarter les échantillons aberrants (sommets « déformables » de Physique)
            for _ in range(3):
                res = np.linalg.norm(fit[0] * L @ fit[1].T + fit[2] - W, axis=1)
                keep = res < max(max_res, np.median(res) * 3)
                if keep.all() or keep.sum() < min_samples:
                    break
                L, W = L[keep], W[keep]
                fit = _umeyama(L, W)
            res = np.linalg.norm(fit[0] * L @ fit[1].T + fit[2] - W, axis=1).max()
            out[b] = (fit[0], fit[1], fit[2], float(res))
        return out

    # -- retouches en place (tailles inchangées) ----------------------------------------
    def collapse_static(self, name):
        """Ramène tous les sommets d'un maillage fixe (type 1) en un point : la pièce disparaît
        sans changer la structure du fichier (ex. yeux Oko_* de la panthère)."""
        n = self.node(name)
        if n.type != T_STATIC:
            raise ValueError(f"{name} n'est pas un maillage fixe")
        V = n.counts[0]
        self.data[n.ptr[P_VERTS]:n.ptr[P_VERTS] + 12 * V] = bytes(12 * V)
        self.data[n.off + 0x50:n.off + 0x68] = bytes(24)

    # -- réécriture ---------------------------------------------------------------------
    def replace_meshes(self, new_meshes, bind=None):
        """new_meshes : {nom de nœud: Mesh}. Les maillages skinnés doivent avoir .skin rempli
        (voir make_skin). Renvoie (octets .3DA, octets .normals)."""
        d = bytearray(self.data)
        normals_by_node = self.bone_normals() if self.normals_file else {}
        for name, m in new_meshes.items():
            n = self.node(name)
            if n.type not in (T_STATIC, T_SKINNED):
                raise ValueError(f"{name} n'est pas un maillage")
            if (m.skin is not None) != (n.type == T_SKINNED):
                raise ValueError(f"{name} : présence du skin incohérente avec le type {n.type}")
            if m.faces.max() >= m.V or m.tfaces.max() >= m.T:
                raise ValueError(f"{name} : index hors limites")
            if m.V > 0xFFFF or m.T > 0xFFFF:
                raise ValueError(f"{name} : trop de sommets")
            blocks = [(P_FACES, m.faces.astype("<u2").tobytes()), (P_FMAT, m.fmat.astype("<u2").tobytes()),
                      (P_TFACES, m.tfaces.astype("<u2").tobytes()), (P_UVS, m.uvs.astype("<f4").tobytes()),
                      (P_VERTS, m.verts.astype("<f4").tobytes()), (P_NORMS, m.norms.astype("<f4").tobytes())]
            if m.skin is not None:
                blocks.append((P_SKIN, m.skin.astype(SKIN_DTYPE).tobytes()))
            for p, blob in blocks:
                while len(d) % 4:
                    d.append(0)
                struct.pack_into("<I", d, n.off + 0x6C + 4 * p, len(d))
                d += blob
            counts = list(n.counts)
            counts[0], counts[1], counts[3], counts[7] = m.V, m.F, m.F, m.T
            struct.pack_into("<9I", d, n.off + 0x24, *counts)
            lo, hi = m.verts.min(0), m.verts.max(0)
            struct.pack_into("<6f", d, n.off + 0x50, *lo, *hi)
            if m.skin is not None:
                normals_by_node[n.index] = skin_normals(m, bind)
        # totaux de l'en-tête (sommes sur tous les nœuds)
        tot_v = tot_f = 0
        for n in self.nodes:
            c = struct.unpack_from("<2I", d, n.off + 0x24)
            tot_v += c[0]
            tot_f += c[1]
        struct.pack_into("<2I", d, 0x1494, tot_f, tot_v)
        # boîte globale : union de l'ancienne et des nouveaux maillages
        bb = list(struct.unpack_from("<6f", d, 0x14A0))
        for m in new_meshes.values():
            lo, hi = m.verts.min(0), m.verts.max(0)
            bb = [min(bb[0], lo[0]), min(bb[1], lo[1]), min(bb[2], lo[2]),
                  max(bb[3], hi[0]), max(bb[4], hi[1]), max(bb[5], hi[2])]
        struct.pack_into("<6f", d, 0x14A0, *bb)
        nrm = b"".join(normals_by_node[n.index].astype("<f4").tobytes() for n in self.skinned())
        return bytes(d), nrm


def _umeyama(L, W):
    lc, wc = L.mean(0), W.mean(0)
    H = (L - lc).T @ (W - wc) / len(L)
    U, S, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    var = ((L - lc) ** 2).sum(1).mean()
    s = np.trace(np.diag(S) @ D) / var if var > 1e-12 else 1.0
    t = wc - s * R @ lc
    return s, R, t


def to_bone(bind, b, v):
    s, R, t, _ = bind[b]
    return (R.T @ (np.asarray(v, np.float64) - t)) / s


def make_skin(verts, weights, bind):
    """verts (V,3) espace local du maillage ; weights : liste de [(os, poids), ...] (1 ou 2 os,
    les poids sont renormalisés). Renvoie le tableau skin."""
    skin = np.zeros(len(verts), SKIN_DTYPE)
    for k, (v, ws) in enumerate(zip(verts, weights)):
        ws = sorted(ws, key=lambda x: -x[1])[:2]
        if len(ws) == 1 or ws[1][1] <= 0:
            ws = [(ws[0][0], 1.0), (ws[0][0], 0.0)]
        tot = ws[0][1] + ws[1][1]
        (b0, w0), (b1, w1) = (ws[0][0], ws[0][1] / tot), (ws[1][0], ws[1][1] / tot)
        skin[k] = (b0, b1, to_bone(bind, b0, v), to_bone(bind, b1, v), w0, w1)
    return skin


def skin_normals(m, bind):
    out = np.zeros((m.V, 6), np.float32)
    for k in range(m.V):
        e = m.skin[k]
        for j, b in enumerate((int(e["b0"]), int(e["b1"]))):
            R = bind[b][1]
            v = R.T @ m.norms[k].astype(np.float64)
            nv = np.linalg.norm(v)
            out[k, 3 * j:3 * j + 3] = v / nv if nv > 0 else v
    return out


def vertex_normals(verts, faces):
    n = np.zeros_like(verts, dtype=np.float64)
    tri = verts[faces.astype(np.int64)]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for i in range(3):
        np.add.at(n, faces[:, i].astype(np.int64), fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    return (n / ln).astype(np.float32)
