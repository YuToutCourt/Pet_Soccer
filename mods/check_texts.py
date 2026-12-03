# Contrôle des textes du jeu dans les trois langues (voir notes/i18n.md) :
#  - mods/data/Data/lang/{fr,en,pl}/texts.scr : mêmes clés, encodage (cp1252, cp1250 pour le polonais), fins de ligne
#    CRLF, pas de texte réenregistré en UTF-8 (piège déjà vu : accents devenus U+FFFD) ;
#  - listes découpées par le code : même nombre de lignes ou de mots dans chaque langue ;
#  - clés utilisées par le Java (Text.Get("&Clé&"), T("Clé"), ModLang.Plural(n, "Clé")) et par les menus (&&Clé&&) ;
#  - chaque caractère a une lettre dans les polices de sa langue (Data/Panel/fr ou pl).
# Usage : python mods/check_texts.py   (code de sortie 1 en cas d'erreur)
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "Data")
JAVA = os.path.join(HERE, "java")
LANGS = {"fr": ("cp1252", "fr"), "en": ("cp1252", "fr"), "pl": ("cp1250", "pl")}  # encodage, polices
STRING = re.compile(r'^\s*String\(\s*"([^"]+)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\)', re.M)
# listes découpées par le code : clé -> séparateur
LISTS = {"SurvivalLabels": r"\n", "ProfileSummaryLabels": r"\n", "InGameInfo": r"\n", "AchMonths": " ",
         "MenuMultiplayerColors": r"\n"}
PLURALS = ("", "N", "Few")

errors = []


def err(msg):
    errors.append(msg)


def load(lang):
    enc = LANGS[lang][0]
    path = os.path.join(DATA, "lang", lang, "texts.scr")
    raw = open(path, "rb").read()
    if b"\xef\xbf\xbd" in raw:
        err("%s : caractère U+FFFD (fichier réenregistré en UTF-8 ?)" % lang)
    if any(b >= 0x80 for b in raw):
        try:
            raw.decode("utf-8")
            err("%s : le fichier est en UTF-8, il doit être en %s" % (lang, enc))
        except UnicodeDecodeError:
            pass
    if re.search(rb"(?<!\r)\n", raw):
        err("%s : fin de ligne sans \\r (CRLF attendu)" % lang)
    try:
        text = raw.decode(enc)
    except UnicodeDecodeError as e:
        err("%s : pas en %s (%s)" % (lang, enc, e))
        text = raw.decode(enc, "replace")
    pairs = STRING.findall(text)
    seen = {}
    for k, v in pairs:
        if k in seen and seen[k] != v:
            err("%s : clé %s en double avec deux textes" % (lang, k))
        seen[k] = v
    return seen


def font_glyphs(folder):
    """codes (octets) présents dans toutes les polices du dossier"""
    common = None
    for p in glob.glob(os.path.join(DATA, "Panel", folder, "*.dat")):
        d = open(p, "rb").read()
        w, h = struct.unpack_from("<II", d, 0x40)
        have = set()
        for c in range(256):
            adv, u0, v0, u1, v1 = struct.unpack_from("<Iffff", d, 0x4C + c * 20)
            if u1 > u0 and v1 > v0:
                have.add(c)
        common = have if common is None else common & have
    return common or set()


def used_keys():
    keys, plurals = set(), set()
    for p in glob.glob(os.path.join(JAVA, "*.java")):
        src = open(p, encoding="utf-8", errors="replace").read()
        keys.update(re.findall(r'"&([A-Za-z0-9_]+)&"', src))
        keys.update(re.findall(r'\bT\("([A-Za-z0-9_]+)"\)', src))
        plurals.update(re.findall(r'ModLang\.Plural\([^,]+,\s*"([A-Za-z0-9_]+)"\)', src))
    for p in glob.glob(os.path.join(DATA, "Menu", "scr", "*.scr")):
        keys.update(re.findall(r"&&([A-Za-z0-9_]+)&&", open(p, encoding="cp1252", errors="replace").read()))
    for base in plurals:
        keys.update(base + s for s in PLURALS)
    return keys


def main():
    texts = {lang: load(lang) for lang in LANGS}
    ref = texts["fr"]
    for lang, t in texts.items():
        for k in sorted(set(ref) - set(t)):
            err("%s : clé %s absente (présente en fr)" % (lang, k))
        for k in sorted(set(t) - set(ref)):
            err("%s : clé %s en trop (absente en fr)" % (lang, k))
        for k, sep in LISTS.items():
            if k in t and k in ref and len(t[k].split(sep)) != len(ref[k].split(sep)):
                err("%s : %s a %d éléments, %d en fr" % (lang, k, len(t[k].split(sep)), len(ref[k].split(sep))))
        for k in t:
            if k.startswith("Team") and k.endswith("Players") and len(t[k].split(r"\n")) != 7:
                err("%s : %s n'a pas 7 joueurs" % (lang, k))
    for k in sorted(used_keys() - set(ref)):
        err("clé %s utilisée par le code mais absente des textes" % k)
    for lang, (enc, folder) in LANGS.items():
        have = font_glyphs(folder)
        bad = {}
        for k, v in texts[lang].items():
            for ch in v.replace(r"\n", ""):
                b = ch.encode(enc, "replace")[0]
                if b >= 0x20 and b not in have:
                    bad.setdefault(ch, k)
        for ch, k in sorted(bad.items()):
            err("%s : « %s » (dans %s) n'existe pas dans les polices Data/Panel/%s" % (lang, ch, k, folder))
    for e in errors:
        print("ERREUR", e)
    print("%d erreur(s) ; %s" % (len(errors), ", ".join("%s %d textes" % (l, len(t)) for l, t in texts.items())))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
