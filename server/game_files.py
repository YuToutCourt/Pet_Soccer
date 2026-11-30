"""Anti-triche : empreinte des fichiers de règles du jeu (voir notes/online.md, « Anti-triche »).

L'hôte simule le match avec ses propres fichiers : en changeant un fichier de règles (supers, rôles, IA...), il
changerait le match. Le jeu envoie donc dans PKT_HELLO le CRC32 de chacun de ces fichiers (ModLobby.RuleCrcs), et le
serveur refuse un jeu dont un fichier n'est pas celui du mod (STATUS_MODIFIED).
team_stats.scr n'en fait pas partie : en ligne, ses valeurs viennent du serveur (team_rules.py).

    python server\\game_files.py          # recalcule game_files.json depuis mods\\data et game_pristine,
                                         # et recopie team_stats.scr dans server\\rules

À relancer après chaque changement d'un de ces fichiers (mods\\build.ps1 le fait), puis redéployer le serveur en
même temps que la nouvelle version du mod : un serveur pas à jour refuse les joueurs à jour, et inversement.

Limite : un tricheur qui recompile le jeu peut envoyer les bonnes empreintes. Ceci arrête la modification des
fichiers de données, pas celle du code.
"""
import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JSON_FILE = os.path.join(HERE, "game_files.json")

# Même liste, dans le même ordre, que ModLobby._RULE_FILES (chemins depuis le dossier du jeu)
FILES = [
    "Data/supers.scr",
    "Data/roles.scr",
    "Data/difficulty.scr",
    "Data/ai_params.scr",
    "Data/Animals_scr/AIFootballer.scr",
    "Data/Animals_scr/AIGoalkeeper.scr",
]


def crc(data):
    """CRC32 sans les \\r, comme ModLobby.RuleCrcs (fins de ligne Windows ou Unix : même empreinte)."""
    return zlib.crc32(data.replace(b"\r", b"")) & 0xFFFFFFFF


def source(name):
    """Le fichier tel que l'installe le mod : mods\\data s'il y est, sinon celui du jeu d'origine."""
    for base in (os.path.join(ROOT, "mods", "data"), os.path.join(ROOT, "game_pristine")):
        path = os.path.join(base, *name.split("/"))
        if os.path.isfile(path):
            return path
    raise FileNotFoundError(name)


def compute():
    """{fichier: CRC} des fichiers du mod."""
    out = {}
    for name in FILES:
        with open(source(name), "rb") as f:
            out[name] = crc(f.read())
    return out


class Checker:
    """Empreintes acceptées : pour chaque fichier, celle du mod (« current ») et celles ajoutées à la main
    (« extra », par exemple le fichier d'origine d'une autre édition du jeu)."""

    def __init__(self, accepted):
        self.accepted = [set(accepted.get(name, ())) for name in FILES]

    @classmethod
    def load(cls, path=JSON_FILE):
        """None si le fichier manque (pas de contrôle)."""
        if not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("files") != FILES:
            raise ValueError("%s : la liste des fichiers n'est pas celle de game_files.py (relancer game_files.py)" % path)
        accepted = {}
        for name in FILES:
            accepted[name] = [int(v, 16) for v in [data["current"][name]] + data.get("extra", {}).get(name, [])]
        return cls(accepted)

    def check(self, crcs):
        """Masque des fichiers refusés (bit n = FILES[n]) ; 0 : tout va bien. Une liste de la mauvaise longueur
        (autre jeu) est refusée en entier."""
        if crcs is None or len(crcs) != len(FILES):
            return (1 << len(FILES)) - 1
        mask = 0
        for i, value in enumerate(crcs):
            if value not in self.accepted[i]:
                mask |= 1 << i
        return mask

    @staticmethod
    def names(mask):
        return [name.rsplit("/", 1)[-1] for i, name in enumerate(FILES) if mask & (1 << i)]


def write(path=JSON_FILE):
    """Récrit game_files.json avec les empreintes du mod ; les « extra » ajoutées à la main sont gardées.
    Renvoie vrai si le fichier a changé."""
    old = None
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    extra = json.loads(old).get("extra", {}) if old else {}
    data = {
        "_": "écrit par server/game_files.py : empreintes CRC32 (sans les \\r) des fichiers de règles du mod",
        "files": FILES,
        "current": {name: "%08x" % value for name, value in compute().items()},
        "extra": {name: values for name, values in extra.items() if name in FILES and values},
    }
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if text == old:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def copy_team_stats():
    """Recopie mods\\data\\Data\\team_stats.scr dans server\\rules (stats imposées en ligne, team_rules.py).
    Renvoie vrai si le fichier a changé."""
    src = source("Data/team_stats.scr")
    dst = os.path.join(HERE, "rules", "team_stats.scr")
    with open(src, "rb") as f:
        data = f.read()
    if os.path.isfile(dst):
        with open(dst, "rb") as f:
            if f.read() == data:
                return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as f:
        f.write(data)
    return True


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    changed = write()
    print("game_files.json %s" % ("mis à jour" if changed else "déjà à jour"))
    print("rules\\team_stats.scr %s" % ("mis à jour" if copy_team_stats() else "déjà à jour"))
