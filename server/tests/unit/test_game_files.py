"""game_files.py : empreintes des fichiers de règles (anti-triche), sans réseau."""
import json
import os

import pytest

import game_files
from helpers import CRCS, check

SERVER = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(SERVER)


def test_rule_files_same_as_game():
    """La liste des fichiers de règles est la même dans le jeu (ModLobby._RULE_FILES) et le serveur."""
    java = open(os.path.join(ROOT, "mods", "java", "ModLobby.java"), encoding="utf-8").read()
    start = java.index("_RULE_FILES = new String[]{")
    listed = [x.replace("\\\\", "/") for x in java[start:java.index("};", start)].split('"')[1::2]]
    check("ModLobby._RULE_FILES et game_files.FILES : mêmes fichiers, même ordre",
          [x.lower() for x in listed] == [x.lower() for x in game_files.FILES])


def test_game_files_json_up_to_date():
    """game_files.json est à jour avec mods/data. Les fichiers repris tels quels du jeu d'origine (game_pristine,
    jamais versionné) ne se vérifient que sur un PC qui a le jeu."""
    compared = 0
    for name, expected in zip(game_files.FILES, CRCS):
        try:
            path = game_files.source(name)
        except FileNotFoundError:
            continue
        with open(path, "rb") as f:
            check("game_files.json à jour pour %s (sinon : python server/game_files.py)" % name,
                  game_files.crc(f.read()) == expected)
        compared += 1
    assert compared >= 1, "aucun fichier de règles trouvé dans mods/data"


def test_crc_ignores_carriage_returns():
    check("CRC sans les \\r : fins de ligne Windows ou Unix, même empreinte",
          game_files.crc(b"Team(1)\r\nX(2)\r\n") == game_files.crc(b"Team(1)\nX(2)\n"))
    assert game_files.crc(b"") == 0 and game_files.crc(b"a") != game_files.crc(b"b")


def test_source_prefers_mod_files():
    path = game_files.source("Data/supers.scr")
    assert os.path.join("mods", "data") in path
    with pytest.raises(FileNotFoundError):
        game_files.source("Data/n_existe_pas.scr")


def test_checker():
    checker = game_files.Checker({name: [i + 1, 100 + i] for i, name in enumerate(game_files.FILES)})
    honest = [i + 1 for i in range(len(game_files.FILES))]
    assert checker.check(honest) == 0
    assert checker.check([100 + i for i in range(len(game_files.FILES))]) == 0, "empreintes « extra » acceptées"
    bad = list(honest)
    bad[1] = 999
    bad[3] = 999
    assert checker.check(bad) == (1 << 1) | (1 << 3)
    everything = (1 << len(game_files.FILES)) - 1
    assert checker.check(None) == everything and checker.check(honest[:-1]) == everything
    assert game_files.Checker.names((1 << 1) | (1 << 3)) == ["roles.scr", "ai_params.scr"]


def test_checker_load(tmp_path):
    assert game_files.Checker.load(str(tmp_path / "absent.json")) is None
    checker = game_files.Checker.load()
    assert checker.check(CRCS) == 0
    with open(game_files.JSON_FILE, encoding="utf-8") as f:
        data = json.load(f)
    for name, extra in data.get("extra", {}).items():
        crcs = list(CRCS)
        crcs[game_files.FILES.index(name)] = int(extra[0], 16)
        assert checker.check(crcs) == 0, "empreinte « extra » de %s acceptée" % name
    data["files"] = data["files"][:-1]
    bad = tmp_path / "autre.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        game_files.Checker.load(str(bad))


def test_write_keeps_extra(tmp_path, monkeypatch):
    fake = {name: i + 1 for i, name in enumerate(game_files.FILES)}
    monkeypatch.setattr(game_files, "compute", lambda: fake)
    path = tmp_path / "game_files.json"
    path.write_text(json.dumps({"extra": {game_files.FILES[0]: ["0000abcd"], "inconnu.scr": ["1"]}}), encoding="utf-8")
    assert game_files.write(str(path)) is True
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["files"] == game_files.FILES
    assert data["current"][game_files.FILES[2]] == "00000003"
    assert data["extra"] == {game_files.FILES[0]: ["0000abcd"]}, "« extra » d'un fichier inconnu retirée"
    assert game_files.write(str(path)) is False, "déjà à jour"
