"""check_texts.py (textes du jeu dans les trois langues) lancé par pytest.

Les texts.scr sont versionnés avec des fins de ligne LF : c'est l'extraction Windows (core.autocrlf) qui les remet en
CRLF, ce que le jeu attend et ce que check_texts.py vérifie. Ici, on refait cette extraction dans un dossier temporaire
(textes en CRLF, polices et menus repris tels quels), puis on lance toutes les vérifications du script."""
import os

import pytest

import check_texts

# Clés lues par les menus du jeu mais absentes des textes, connues et sans effet visible (signalées dans la PR) :
# Championships*.scr affiche &&MenuChampionshipsInfoTitle&& dans un cadre dont MenuChampionships.java remplace
# le texte (MenuChampionshipsInfoTitle1 + n + MenuChampionshipsInfoTitle2) dès qu'un match est en cours.
KNOWN = {"clé MenuChampionshipsInfoTitle utilisée par le code mais absente des textes"}


@pytest.fixture
def windows_checkout(tmp_path, monkeypatch):
    data = tmp_path / "Data"
    data.mkdir()
    for name in os.listdir(check_texts.DATA):
        if name != "lang":
            os.symlink(os.path.join(check_texts.DATA, name), data / name)
    for lang in check_texts.LANGS:
        raw = open(os.path.join(check_texts.DATA, "lang", lang, "texts.scr"), "rb").read()
        (data / "lang" / lang).mkdir(parents=True)
        (data / "lang" / lang / "texts.scr").write_bytes(raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    monkeypatch.setattr(check_texts, "DATA", str(data))
    monkeypatch.setattr(check_texts, "errors", [])
    return data


def test_game_texts(windows_checkout, capsys):
    check_texts.main()
    unexpected = [e for e in check_texts.errors if e not in KNOWN]
    assert unexpected == [], capsys.readouterr().out


def test_detects_broken_texts(windows_checkout):
    """Le contrôle sait encore trouver les pièges qu'il vise : fichier en UTF-8, LF seul, clé manquante."""
    pl = windows_checkout / "lang" / "pl" / "texts.scr"
    text = pl.read_bytes().decode("cp1250")
    pl.write_bytes(text.replace('String("GameName"', 'String("GameNameX"').encode("utf-8").replace(b"\r\n", b"\n"))
    check_texts.main()
    found = "\n".join(check_texts.errors)
    assert "pl : le fichier est en UTF-8" in found
    assert "pl : fin de ligne sans \\r" in found
    assert "pl : clé GameNameX en trop" in found


def test_texts_are_known_encodings():
    """Les fichiers versionnés eux-mêmes : décodables dans l'encodage du jeu et sans U+FFFD."""
    for lang, (enc, _) in check_texts.LANGS.items():
        raw = open(os.path.join(check_texts.DATA, "lang", lang, "texts.scr"), "rb").read()
        assert b"\xef\xbf\xbd" not in raw
        raw.decode(enc)


def test_same_keys_everywhere():
    keys = {lang: set(check_texts.load(lang)) for lang in check_texts.LANGS}
    assert keys["fr"] == keys["en"] == keys["pl"]
