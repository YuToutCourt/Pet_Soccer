"""Stats d'équipe imposées par le serveur (voir notes/online.md, « Stats imposées par le serveur »).

En ligne, l'hôte simule le match : avec ses propres stats, il pourrait les changer. Le serveur lit donc
rules/team_stats.scr (même format que Data\\team_stats.scr du jeu) et l'envoie aux jeux (PKT_RULES) ; un jeu en
ligne joue avec ces valeurs, pas avec son fichier. PKT_INFO porte la révision des stats du serveur : un jeu qui
n'a pas la même la demande (PKT_RULES_ASK), et l'hôte ne lance pas de match tant qu'il ne l'a pas.

Le fichier est relu tout seul quand il change (TeamRules.refresh) : l'équilibrage change sans relancer le serveur
ni mettre à jour les jeux. mods\\build.ps1 y recopie mods\\data\\Data\\team_stats.scr.
"""
import os
import re
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILE = os.path.join(HERE, "rules", "team_stats.scr")

# EAnimals.m_sNames : les équipes que le jeu connaît
ANIMALS = ["Bear", "Bull", "Chicken", "Dino", "Frog", "Giraffe", "Gorilla", "Lion", "Panther", "Shark", "Turtle",
           "Robo", "Panda", "Tiger", "Penguin", "Elephant"]
# valeurs du code du jeu quand le fichier ne dit rien (ETeams) : Effects(a, b, c), ForceEffects(a, c), gardiens
DEFAULTS = dict(effects=(1.0, 3.0, 0.5), force_effects=(0.0, 0.0), keeper_min_reach=0.0, keeper_min_width=0.0,
                feint_chance=60.0, keeper_notice=(0.0, 0.0),
                keeper_distance=(400.0, 400.0, 0.5), keeper_dive=0.0)
KEEPER_DEFAULT = 90  # réflexe du gardien d'une équipe sans ligne Keeper (3.0)
STAT_MIN, STAT_MAX = 1, 300  # bornes d'une stat (Force, Précision, Réflexe) ; au-delà : erreur dans le fichier

_CALL = re.compile(r'^\s*(\w+)\s*\((.*)\)\s*$')


class RulesError(ValueError):
    pass


def parse(text):
    """team_stats.scr -> dict(teams={nom: (force, précision, réflexe)}, effects, force_effects, keeper_min_reach,
    keeper_min_width). Lignes « // » et déclarations « !Mot(...) » ignorées, comme le parseur du jeu."""
    rules = dict(DEFAULTS, teams={}, keepers={})
    for number, line in enumerate(text.splitlines(), 1):
        line = line.split("//", 1)[0].strip()
        if not line or line.startswith("!"):
            continue
        m = _CALL.match(line)
        if not m:
            raise RulesError("ligne %d illisible : %s" % (number, line))
        key, args = m.group(1), [a.strip() for a in m.group(2).split(",")]
        try:
            if key == "Team":
                name = args[0].strip('"')
                animal = next((a for a in ANIMALS if a.lower() == name.lower()), None)
                if animal is None:
                    raise RulesError("ligne %d : équipe inconnue %s" % (number, name))
                values = tuple(int(a) for a in args[1:4])
                if len(values) != 3 or not all(STAT_MIN <= v <= STAT_MAX for v in values):
                    raise RulesError("ligne %d : trois stats entre %d et %d" % (number, STAT_MIN, STAT_MAX))
                rules["teams"][animal] = values
            elif key == "Effects":
                rules["effects"] = tuple(float(a) for a in args[:3])
            elif key == "ForceEffects":
                rules["force_effects"] = tuple(float(a) for a in args[:2])
            elif key == "KeeperMinReach":
                rules["keeper_min_reach"] = float(args[0])
            elif key == "KeeperMinWidth":
                rules["keeper_min_width"] = float(args[0])
            elif key == "Keeper":
                name = args[0].strip('"')
                animal = next((a for a in ANIMALS if a.lower() == name.lower()), None)
                if animal is None:
                    raise RulesError("ligne %d : équipe inconnue %s" % (number, name))
                value = int(args[1])
                if not STAT_MIN <= value <= STAT_MAX:
                    raise RulesError("ligne %d : Keeper entre %d et %d" % (number, STAT_MIN, STAT_MAX))
                rules["keepers"][animal] = value
            elif key == "KeeperNotice":
                rules["keeper_notice"] = tuple(float(a) for a in args[:2])
                if len(rules["keeper_notice"]) != 2 or not 0.0 <= rules["keeper_notice"][0] <= 1.0:
                    raise RulesError("ligne %d : KeeperNotice(t, k), t entre 0 et 1" % number)
            elif key == "KeeperDistance":
                rules["keeper_distance"] = tuple(float(a) for a in args[:3])
                near, far, factor = rules["keeper_distance"]  # ValueError si pas 3 valeurs
                if near < 0 or far < near or not 0.0 <= factor <= 1.0:
                    raise RulesError("ligne %d : KeeperDistance(proche, loin, f), 0 <= proche <= loin, f entre 0 et 1"
                                     % number)
            elif key == "KeeperDive":
                rules["keeper_dive"] = float(args[0])
                if not 0.0 <= rules["keeper_dive"] <= 5.0:
                    raise RulesError("ligne %d : KeeperDive(k), k entre 0 et 5" % number)
            elif key == "FeintChance":
                rules["feint_chance"] = float(args[0])
                if not 0.0 <= rules["feint_chance"] <= 100.0:
                    raise RulesError("ligne %d : FeintChance entre 0 et 100" % number)
        except (IndexError, ValueError) as e:
            if isinstance(e, RulesError):
                raise
            raise RulesError("ligne %d : %s" % (number, e))
    missing = [a for a in ANIMALS if a not in rules["teams"]]
    if missing:
        raise RulesError("équipes absentes : %s" % ", ".join(missing))
    if len(rules["effects"]) != 3 or len(rules["force_effects"]) != 2:
        raise RulesError("Effects(a, b, c) et ForceEffects(a, c) : nombre de valeurs")
    return rules


def encode(rules):
    """Corps de PKT_RULES après la révision : 7 floats (Effects a b c, ForceEffects a c, KeeperMinReach,
    KeeperMinWidth), le nombre d'équipes, puis pour chacune son nom (chaîne) et ses trois stats (short) ; enfin
    FeintChance (float, depuis la 2.9.2 : à la fin, pour que les jeux plus anciens l'ignorent) ; depuis la 3.0,
    KeeperNotice t et k (2 floats) puis le réflexe du gardien (short) de chaque équipe, dans le même ordre, puis
    KeeperDistance proche, loin, facteur (3 floats), puis KeeperDive k (1 float)."""
    out = struct.pack(">7f", *(rules["effects"] + rules["force_effects"]
                               + (rules["keeper_min_reach"], rules["keeper_min_width"])))
    out += bytes([len(rules["teams"])])
    for name in ANIMALS:
        if name in rules["teams"]:
            out += bytes([len(name)]) + name.encode("latin-1") + struct.pack(">3h", *rules["teams"][name])
    out += struct.pack(">f", rules["feint_chance"])
    out += struct.pack(">2f", *rules["keeper_notice"])
    for name in ANIMALS:
        if name in rules["teams"]:
            out += struct.pack(">h", rules["keepers"].get(name, KEEPER_DEFAULT))
    out += struct.pack(">3f", *rules["keeper_distance"])
    out += struct.pack(">f", rules["keeper_dive"])
    return out


def revision(body):
    """Révision sur 2 octets (place comptée dans PKT_INFO) : jamais 0, qui veut dire « pas de stats »."""
    return (zlib.crc32(body) & 0xFFFF) or 1


class TeamRules:
    """Le fichier de stats du serveur, relu quand il change. Un fichier abîmé garde les stats d'avant (journal)."""

    def __init__(self, path=DEFAULT_FILE, log=print, check_every=2.0):
        self.path = path
        self.log = log
        self.check_every = check_every
        self.stamp = None
        self.next_check = 0.0
        self.rules = None
        self.body = b""
        self.rev = 0  # 0 : pas de stats (fichier absent) ; les jeux gardent alors les leurs
        self.load()

    def load(self):
        try:
            st = os.stat(self.path)
        except OSError:
            if self.stamp != ():
                self.log("stats d'équipe : %s absent, %s" % (self.path, "les précédentes restent" if self.rules else
                         "chaque jeu garde les siennes (pas d'anti-triche des stats)"))
            self.stamp = ()
            return
        stamp = (st.st_mtime_ns, st.st_size)
        if stamp == self.stamp:
            return
        self.stamp = stamp
        try:
            with open(self.path, "rb") as f:
                rules = parse(f.read().decode("cp1252"))
        except (OSError, RulesError, UnicodeDecodeError) as e:
            self.log("stats d'équipe : %s refusé (%s), %s" % (self.path, e,
                     "les précédentes restent" if self.rules else "chaque jeu garde les siennes"))
            return
        body = encode(rules)
        if body == self.body:
            return
        old = self.rev
        self.rules, self.body, self.rev = rules, body, revision(body)
        self.log("stats d'équipe %s : révision %d%s" % ("chargées" if not old else "changées", self.rev,
                                                         "" if not old else " (avant %d)" % old))

    def refresh(self, now):
        if now >= self.next_check:
            self.next_check = now + self.check_every
            self.load()
