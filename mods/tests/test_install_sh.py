"""install.sh (patcheur Linux, 3.0) sur un faux dossier du jeu et un faux paquet du mod, sans réseau.

Le script est lancé tel quel (bash), avec --game et --zip : il ne télécharge rien. HOME et XDG_DATA_HOME pointent
vers un dossier temporaire, pour que le raccourci, l'icône et la copie du patcheur ne sortent pas du test. Il faut
bash, python3, zip et unzip (présents sur les machines de la CI).
"""
import io
import os
import shutil
import subprocess
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "mods", "installer", "install.sh")

pytestmark = pytest.mark.skipif(not all(shutil.which(t) for t in ("bash", "zip", "unzip", "python3")),
                                reason="bash, zip, unzip et python3 sont nécessaires")

ORIGINAL_TEXTS = b"MatchTitle = \"Match\"\r\n"
POLISH_TEXTS = b"MatchTitle = \"Mecz\"\r\n"


def make_pak(names):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in names:
            z.writestr(n, b"\xca\xfe\xba\xbe" + n.encode())
    return buf.getvalue()


@pytest.fixture
def env(tmp_path):
    """Faux jeu (avec un espace dans le chemin, comme une vraie installation) et HOME isolé."""
    game = tmp_path / "Jeux" / "Pet Soccer"
    (game / "Data").mkdir(parents=True)
    (game / "jre").mkdir()
    (game / "PetSoccer.exe").write_bytes(b"MZ")
    (game / "code.pak").write_bytes(make_pak(["Game.class", "Ball.class"]))
    (game / "code_inf.pak").write_bytes(b"Ball.class\r\nGame.class\r\n")
    (game / "Data" / "texts.scr").write_bytes(ORIGINAL_TEXTS)
    (game / "Data" / "stadium.scr").write_bytes(b"original")
    (game / "save.dat").write_bytes(b"partie")
    home = tmp_path / "home"
    home.mkdir()
    e = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / "share"), PET_SOCCER_PLAIN="1", NO_COLOR="1")
    e.pop("LANG", None)
    # pas de wine ni de Proton : le script prévient seulement qu'il n'y a rien pour lancer le jeu
    e["PATH"] = os.pathsep.join(p for p in e["PATH"].split(os.pathsep) if not os.path.exists(os.path.join(p, "wine")))
    return dict(game=game, home=home, env=e, tmp=tmp_path)


def make_mod(tmp, release="3.0", data=None, classes=("ModLeague.class", "ModCup.class")):
    """Paquet comme celui de mods/package.ps1 : chemins Windows (« \\ ») dans le zip."""
    data = data if data is not None else {"Data\\texts.scr": b"MatchTitle = \"Match (mod)\"\r\n",
                                          "Data\\team_stats.scr": b"Team(\"Penguin\", 86, 96, 98)\r\n",
                                          "dinput.dll": b"dll"}
    path = tmp / ("mod-%s.zip" % release)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("PetSoccerMod\\mod.txt", "name=Pet Soccer Online\r\nrelease=%s\r\n" % release)
        for c in classes:
            z.writestr("PetSoccerMod\\classes\\" + c, b"\xca\xfe\xba\xbe" + c.encode())
        for rel, body in data.items():
            z.writestr("PetSoccerMod\\data\\" + rel, body)
    return path


def run(env, *args, check=True):
    p = subprocess.run(["bash", SCRIPT, *args], env=env["env"], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=120)
    if check:
        assert p.returncode == 0, p.stdout + p.stderr
    return p


def pak_names(game):
    with zipfile.ZipFile(game / "code.pak") as z:
        return sorted(z.namelist())


def test_help_lists_options(env):
    out = run(env, "--help").stdout
    for opt in ("--game", "--zip", "--lang", "--uninstall", "--no-shortcut", "--plain"):
        assert opt in out
    bad = run(env, "--nimporte", check=False)
    assert bad.returncode == 1 and "option inconnue" in bad.stderr


def test_refuses_a_folder_that_is_not_the_game(env):
    p = run(env, "--game", str(env["tmp"]), "--zip", str(make_mod(env["tmp"])), check=False)
    assert p.returncode != 0 and "pas un dossier de jeu" in p.stdout + p.stderr
    p = run(env, "--game", str(env["game"]), "--zip", str(env["tmp"] / "absent.zip"), check=False)
    assert p.returncode != 0 and "zip introuvable" in p.stdout + p.stderr


def test_refuses_a_package_without_classes(env):
    bad = env["tmp"] / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("PetSoccerMod\\mod.txt", "release=3.0\r\n")
    p = run(env, "--game", str(env["game"]), "--zip", str(bad), "--no-shortcut", check=False)
    assert p.returncode != 0 and "pas de dossier classes" in p.stdout + p.stderr
    assert not (env["game"] / "mod_backup").exists()


def test_install_then_uninstall(env):
    game = env["game"]
    before = {p.relative_to(game): p.read_bytes() for p in game.rglob("*") if p.is_file()}
    run(env, "--game", str(game), "--zip", str(make_mod(env["tmp"])), "--lang", "en", "--no-shortcut")

    # classes ajoutées à code.pak, code_inf.pak recalculé (CRLF, tri sans casse)
    assert pak_names(game) == ["Ball.class", "Game.class", "ModCup.class", "ModLeague.class"]
    assert (game / "code_inf.pak").read_bytes() == b"Ball.class\r\nGame.class\r\nModCup.class\r\nModLeague.class\r\n"
    # données posées à la racine du jeu, chemins Windows rétablis
    assert (game / "Data" / "texts.scr").read_bytes() == b"MatchTitle = \"Match (mod)\"\r\n"
    assert (game / "Data" / "team_stats.scr").exists() and (game / "dinput.dll").exists()
    # originaux gardés (code.pak, code_inf.pak, fichiers remplacés), pas les fichiers nouveaux
    backup = game / "mod_backup"
    assert (backup / "code.pak").read_bytes() == before[(game / "code.pak").relative_to(game)]
    assert (backup / "Data" / "texts.scr").read_bytes() == ORIGINAL_TEXTS
    assert not (backup / "Data" / "team_stats.scr").exists()
    assert (backup / "fichiers_du_mod.txt").read_text().split() == ["Data/team_stats.scr", "Data/texts.scr", "dinput.dll"]
    # langue, version et lanceur
    assert (game / "lang.dat").read_bytes() == b"en\r\n"
    assert (game / "mod_version.txt").read_text() == "3.0\n"
    assert os.access(game / "play.sh", os.X_OK)
    assert subprocess.run(["bash", "-n", str(game / "play.sh")]).returncode == 0
    # copie du patcheur pour les mises à jour de play.sh ; pas de raccourci demandé
    share = env["home"] / "share"
    assert (share / "pet-soccer" / "install.sh").read_bytes() == open(SCRIPT, "rb").read()
    assert not (share / "applications" / "pet-soccer.desktop").exists()

    out = run(env, "--game", str(game), "--uninstall", "--no-shortcut").stdout
    assert "mod retiré" in out
    after = {p.relative_to(game): p.read_bytes() for p in game.rglob("*") if p.is_file()}
    assert after == before  # jeu d'origine, sauvegarde comprise
    assert not (share / "pet-soccer" / "install.sh").exists()


def test_update_keeps_originals_and_removes_old_files(env):
    """Une mise à jour ne range pas les fichiers de l'ancienne version du mod parmi les originaux."""
    game = env["game"]
    before = {p.relative_to(game): p.read_bytes() for p in game.rglob("*") if p.is_file()}
    old = make_mod(env["tmp"], "2.10", data={"Data\\texts.scr": b"v2.10", "Data\\old.scr": b"ancien"},
                   classes=("ModLeague.class",))
    run(env, "--game", str(game), "--zip", str(old), "--no-shortcut")
    run(env, "--game", str(game), "--zip", str(make_mod(env["tmp"], "3.0")), "--no-shortcut")
    backup = game / "mod_backup"
    assert (backup / "Data" / "texts.scr").read_bytes() == ORIGINAL_TEXTS
    assert not (backup / "Data" / "old.scr").exists()
    assert (game / "mod_version.txt").read_text() == "3.0\n"
    # code.pak repart de l'original : pas de classe en double, la nouvelle version complète
    assert pak_names(game) == ["Ball.class", "Game.class", "ModCup.class", "ModLeague.class"]
    run(env, "--game", str(game), "--uninstall", "--no-shortcut")
    after = {p.relative_to(game): p.read_bytes() for p in game.rglob("*") if p.is_file()}
    assert after == before


@pytest.mark.parametrize("texts, lang_opt, expected", [
    (ORIGINAL_TEXTS, None, b"fr\r\n"),   # sans --lang ni question : fr
    (POLISH_TEXTS, None, b"pl\r\n"),     # édition polonaise (« mecz ») : pl
    (POLISH_TEXTS, "fr", b"fr\r\n"),     # --lang l'emporte
    (ORIGINAL_TEXTS, "xx", b"fr\r\n"),   # langue inconnue : repli
])
def test_language(env, texts, lang_opt, expected):
    game = env["game"]
    (game / "Data" / "texts.scr").write_bytes(texts)
    args = ["--game", str(game), "--zip", str(make_mod(env["tmp"], data={"dinput.dll": b"dll"})), "--no-shortcut"]
    if lang_opt:
        args += ["--lang", lang_opt]
    run(env, *args)
    assert (game / "lang.dat").read_bytes() == expected


def test_language_already_chosen_is_kept(env):
    game = env["game"]
    (game / "lang.dat").write_bytes(b"pl\r\n")
    run(env, "--game", str(game), "--zip", str(make_mod(env["tmp"])), "--lang", "en", "--no-shortcut")
    assert (game / "lang.dat").read_bytes() == b"pl\r\n"


def test_shortcut_written_and_removed(env):
    game = env["game"]
    run(env, "--game", str(game), "--zip", str(make_mod(env["tmp"])))
    desktop = env["home"] / "share" / "applications" / "pet-soccer.desktop"
    text = desktop.read_text()
    assert "Exec=\"%s/play.sh\"" % game in text or "Exec=%s/play.sh" % game in text
    run(env, "--game", str(game), "--uninstall")
    assert not desktop.exists()


def test_version_read_from_package(env):
    """La version installée est celle que déclare le zip (mod.txt), pas son nom de fichier."""
    mod = make_mod(env["tmp"], "3.0.1")
    renamed = env["tmp"] / "PetSoccerMod-update.zip"
    mod.rename(renamed)
    out = run(env, "--game", str(env["game"]), "--zip", str(renamed), "--no-shortcut").stdout
    assert "v3.0.1" in out
    assert (env["game"] / "mod_version.txt").read_text() == "3.0.1\n"
