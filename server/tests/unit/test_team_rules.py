"""team_rules.py : stats d'équipe imposées par le serveur, sans réseau."""
import os
import struct

import pytest

import game_files
import protocol as P
import team_rules
from helpers import check

SERVER = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(SERVER)


def served_text():
    with open(team_rules.DEFAULT_FILE, "rb") as f:
        return f.read().decode("cp1252")


def test_team_rules_file():
    """Le fichier de stats du serveur : 16 équipes, mêmes noms que le jeu, lu comme lui."""
    java = open(os.path.join(ROOT, "mods", "java", "EAnimals.java"), encoding="utf-8").read()
    start = java.index("m_sNames = new String[]{")
    names = java[start:java.index("};", start)].split('"')[1::2]
    check("team_rules.ANIMALS = EAnimals.m_sNames", names == team_rules.ANIMALS)
    with open(team_rules.DEFAULT_FILE, "rb") as f:
        served = f.read()
    with open(game_files.source("Data/team_stats.scr"), "rb") as f:
        check("server\\rules\\team_stats.scr = mods\\data (sinon : python server\\game_files.py)", f.read() == served)
    rules = team_rules.parse(served.decode("cp1252"))
    # le parseur du jeu abandonne le fichier au premier mot-clé sans déclaration « !Mot(...) » (2.9.2 : FeintChance)
    text = served.decode("cp1252")
    declared = {l[1:].split("(")[0].strip().lower() for l in text.splitlines() if l.startswith("!")}
    used = {l.split("(")[0].strip().lower() for l in (x.split("//", 1)[0].strip() for x in text.splitlines())
            if l and not l.startswith("!")}
    check("team_stats.scr : chaque mot-clé est déclaré par une ligne « ! » (sinon le jeu n'en lit pas la suite)",
          used <= declared)
    check("stats du mod lues : 16 équipes, Tigre 95/85/105, Effects(1.0, 2.6, 0.7), KeeperMinReach 0, FeintChance 60",
          len(rules["teams"]) == 16 and rules["teams"]["Tiger"] == (95, 85, 105) and rules["effects"] == (1.0, 2.6, 0.7)
          and rules["keeper_min_reach"] == 0.0 and rules["feint_chance"] == 60.0)
    check("gardiens (3.0) : KeeperNotice(0.1, 3), KeeperDistance(400, 1500, 0.5), KeeperDive(1), Robot 125, Girafe 70",
          rules["keeper_notice"] == (0.1, 3.0) and rules["keeper_distance"] == (400.0, 1500.0, 0.5)
          and rules["keeper_dive"] == 1.0
          and rules["keepers"]["Robo"] == 125 and rules["keepers"]["Giraffe"] == 70 and len(rules["keepers"]) == 16)
    no_dist = "\n".join(l for l in served.decode("cp1252").splitlines() if not l.startswith("KeeperDistance"))
    check("sans ligne KeeperDistance : 400, 400, 0,5 (jeu d'avant)",
          team_rules.parse(no_dist)["keeper_distance"] == (400.0, 400.0, 0.5))
    no_dive = "\n".join(l for l in served.decode("cp1252").splitlines() if not l.startswith("KeeperDive"))
    check("sans ligne KeeperDive : 0 (jeu d'avant)", team_rules.parse(no_dive)["keeper_dive"] == 0.0)
    no_feint = "\n".join(l for l in served.decode("cp1252").splitlines() if not l.startswith("FeintChance"))
    check("sans ligne FeintChance : 60 par défaut", team_rules.parse(no_feint)["feint_chance"] == 60.0)
    for bad, why in (('Team("Bear", 90, 90)', "deux stats"), ('Team("Ours", 90, 90, 90)', "équipe inconnue"),
                     ('Team("Bear", 900, 90, 90)', "stat hors bornes"), ("FeintChance(150)", "FeintChance au-delà de 100"),
                     ("KeeperDistance(1500, 400, 0.5)", "KeeperDistance loin < proche"),
                     ("KeeperDistance(400, 1500)", "KeeperDistance à deux valeurs"),
                     ("KeeperDive(9)", "KeeperDive au-delà de 5")):
        try:
            team_rules.parse(served.decode("cp1252") + "\n" + bad + "\n")
            ok = False
        except team_rules.RulesError:
            ok = True
        check("fichier refusé : %s" % why, ok)


def minimal(**extra):
    lines = ['Team("%s", 90, 90, 90)' % a for a in team_rules.ANIMALS]
    lines += ["%s(%s)" % (k, v) for k, v in extra.items()]
    return "\r\n".join(lines)


def test_parse_defaults_and_comments():
    rules = team_rules.parse("// commentaire\r\n!Team(s, i, i, i)\r\n" + minimal())
    assert rules["effects"] == team_rules.DEFAULTS["effects"] and rules["keeper_min_width"] == 0.0
    assert len(rules["teams"]) == 16 and rules["teams"]["Bear"] == (90, 90, 90)
    assert rules["keepers"] == {} and rules["keeper_dive"] == 0.0 and rules["keeper_distance"] == (400.0, 400.0, 0.5)


def test_parse_team_name_ignores_case():
    text = minimal().replace('Team("Tiger"', 'Team("TIGER"')
    assert team_rules.parse(text)["teams"]["Tiger"] == (90, 90, 90)


@pytest.mark.parametrize("text, why", [
    ("Team(\"Bear\", 90, 90, 90)", "équipes absentes"),
    (minimal() + "\r\nn'importe quoi", "illisible"),
    (minimal(Effects="1.0, 2.0"), "nombre de valeurs"),
    (minimal(KeeperMinReach="beaucoup"), "valeur illisible"),
    (minimal(FeintChance="-1"), "FeintChance"),
    (minimal().replace('"Bear", 90', '"Bear", 0'), "stat sous 1"),
])
def test_parse_refuses(text, why):
    with pytest.raises(team_rules.RulesError):
        team_rules.parse(text)


def test_encode_layout():
    rules = team_rules.parse(minimal(Effects="1.0, 2.5, 0.75", ForceEffects="0.5, 1.5", KeeperMinReach="95",
                                     KeeperMinWidth="90", FeintChance="45"))
    body = team_rules.encode(rules)
    assert struct.unpack_from(">7f", body, 0) == (1.0, 2.5, 0.75, 0.5, 1.5, 95.0, 90.0)
    assert body[28] == 16
    name, off = P.get_string(body, 29)
    assert name == "Bear" and struct.unpack_from(">3h", body, off) == (90, 90, 90)
    # après les équipes : FeintChance (2.9.2), puis KeeperNotice, le gardien de chaque équipe (défaut 90),
    # KeeperDistance et KeeperDive (3.0), pour que les jeux plus anciens ignorent la fin
    tail = 4 + 8 + 2 * 16 + 12 + 4
    assert struct.unpack_from(">f", body, len(body) - tail)[0] == 45.0
    assert struct.unpack_from(">16h", body, len(body) - tail + 12) == (team_rules.KEEPER_DEFAULT,) * 16
    assert struct.unpack_from(">3f", body, len(body) - 16) == (400.0, 400.0, 0.5)
    assert struct.unpack_from(">f", body, len(body) - 4)[0] == 0.0


def test_revision_never_zero():
    assert 1 <= team_rules.revision(b"abc") <= 0xFFFF
    assert team_rules.revision(b"abc") == team_rules.revision(b"abc") != team_rules.revision(b"abd")
    # un corps dont le CRC finit par 0000 : révision 1 (0 veut dire « pas de stats »)
    body = next(bytes([i, j]) for i in range(256) for j in range(256)
                if __import__("zlib").crc32(bytes([i, j])) & 0xFFFF == 0)
    assert team_rules.revision(body) == 1


def test_team_rules_reload(tmp_path):
    path = tmp_path / "team_stats.scr"
    logs = []
    rules = team_rules.TeamRules(str(path), log=logs.append, check_every=1.0)
    assert rules.rev == 0 and rules.rules is None and "absent" in logs[-1]
    path.write_bytes(minimal().encode("cp1252"))
    rules.refresh(0.0)
    first = rules.rev
    assert first != 0 and rules.rules["teams"]["Lion"] == (90, 90, 90)
    path.write_bytes(minimal().replace('"Lion", 90', '"Lion", 99').encode("cp1252"))
    rules.refresh(0.5)
    assert rules.rev == first, "pas encore relu (check_every)"
    rules.refresh(1.0)
    assert rules.rev not in (0, first) and rules.rules["teams"]["Lion"] == (99, 90, 90)
    second = rules.rev
    path.write_bytes(b'Team("Lion", 999, 1, 1)')
    rules.refresh(2.0)
    assert rules.rev == second and "refusé" in logs[-1], "fichier abîmé : les stats d'avant restent"
    os.remove(path)
    rules.refresh(3.0)
    assert rules.rev == second and "précédentes restent" in logs[-1]

