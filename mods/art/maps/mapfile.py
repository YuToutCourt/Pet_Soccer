"""Lecture / écriture des .map du ChromeEngine (stades de Pet Soccer).

Un .map est un arbre de blocs : identifiant u16, taille u32 (contenu seul), contenu. Un bloc est un conteneur si son
contenu se découpe exactement en blocs ; sinon c'est une donnée brute. Les chaînes sont précédées de leur longueur u16.
Ce découpage est une heuristique : `roundtrip()` vérifie qu'il réécrit chaque map d'origine octet pour octet.

    py mods\\art\\maps\\mapfile.py          # vérifie toutes les maps de game_pristine et affiche un résumé
"""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PRISTINE_LEVELS = os.path.join(ROOT, "game_pristine", "Data", "Levels")


class Chunk:
    __slots__ = ("cid", "data", "kids")

    def __init__(self, cid, data=None, kids=None):
        self.cid = cid
        self.data = data      # bytes si bloc brut
        self.kids = kids      # liste de Chunk si conteneur

    def size(self):
        if self.kids is None:
            return len(self.data)
        return sum(6 + k.size() for k in self.kids)

    def to_bytes(self):
        out = bytearray(struct.pack("<HI", self.cid, self.size()))
        if self.kids is None:
            out += self.data
        else:
            for k in self.kids:
                out += k.to_bytes()
        return bytes(out)

    def walk(self, depth=0, parent=None):
        yield self, depth, parent
        if self.kids:
            for k in self.kids:
                yield from k.walk(depth + 1, self)

    def copy(self):
        if self.kids is None:
            return Chunk(self.cid, bytes(self.data))
        return Chunk(self.cid, kids=[k.copy() for k in self.kids])


def _split(buf, a, b):
    """Découpe buf[a:b] en blocs ; None si ça ne tombe pas juste."""
    out = []
    i = a
    while i < b:
        if b - i < 6:
            return None
        cid, size = struct.unpack_from("<HI", buf, i)
        if size > b - i - 6:
            return None
        out.append((cid, i + 6, i + 6 + size))
        i += 6 + size
    return out if i == b else None


def _parse(buf, cid, a, b, depth):
    parts = _split(buf, a, b) if b - a >= 6 and depth < 40 else None
    if parts:
        return Chunk(cid, kids=[_parse(buf, c, x, y, depth + 1) for c, x, y in parts])
    return Chunk(cid, bytes(buf[a:b]))


def load(path):
    buf = open(path, "rb").read()
    cid, size = struct.unpack_from("<HI", buf, 0)
    assert size + 6 == len(buf), (path, size, len(buf))
    return _parse(buf, cid, 6, 6 + size, 0)


def save(root, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(root.to_bytes())


# ---------------------------------------------------------------- chaînes (u16 longueur + octets) dans un bloc brut

def strings(data, min_len=3):
    """(offset, texte) des chaînes plausibles d'un bloc brut."""
    out = []
    i = 0
    while i + 2 <= len(data):
        n = struct.unpack_from("<H", data, i)[0]
        if min_len <= n <= 200 and i + 2 + n <= len(data):
            s = data[i + 2:i + 2 + n]
            if all(32 <= c < 127 for c in s):
                out.append((i, s.decode("latin1")))
                i += 2 + n
                continue
        i += 1
    return out


def replace_string(chunk, old, new):
    """Remplace dans un bloc brut la chaîne préfixée `old` par `new` (la taille du bloc suit). Renvoie le nombre."""
    ob, nb = old.encode("latin1"), new.encode("latin1")
    pat = struct.pack("<H", len(ob)) + ob
    rep = struct.pack("<H", len(nb)) + nb
    n = chunk.data.count(pat)
    if n:
        chunk.data = chunk.data.replace(pat, rep)
    return n


def roundtrip(path):
    raw = open(path, "rb").read()
    return load(path).to_bytes() == raw


def main():
    ok = True
    for name in sorted(os.listdir(PRISTINE_LEVELS)):
        d = os.path.join(PRISTINE_LEVELS, name)
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.lower().endswith(".map"):
                p = os.path.join(d, f)
                r = roundtrip(p)
                ok &= r
                root = load(p)
                n = sum(1 for _ in root.walk())
                print("%-22s %-28s %s  %d blocs" % (name, f, "ok" if r else "DIFFERENT", n))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
