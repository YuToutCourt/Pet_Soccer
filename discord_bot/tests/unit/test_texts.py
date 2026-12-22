"""texts.py : langues, équipes, rangs et textes du bot ; accord avec web/lib/game.ts (le README le demande)."""
import json
import os
import re
import string

import pytest

import texts
from texts import LANGS, T, Tier

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
GAME_TS = os.path.join(ROOT, "web", "lib", "game.ts")


@pytest.mark.parametrize("locale, lang", [("fr", "fr"), ("fr-CA", "fr"), ("pl", "pl"), ("en-US", "en"), ("de", "en"),
                                          (None, "en"), ("", "en")])
def test_lang_of(locale, lang):
    assert texts.lang_of(locale) == lang


def test_lang_of_discord_locale():
    import discord
    assert texts.lang_of(discord.Locale.french) == "fr" and texts.lang_of(discord.Locale.polish) == "pl"
    assert texts.lang_of(discord.Locale.american_english) == "en"


def test_teams_and_footballers():
    assert sorted(texts.TEAMS) == list(range(16))  # Pingouin et Éléphant depuis la 3.0
    assert texts.team_name(12) == "Real Pandrid" and texts.team_name(99) == "?"
    assert texts.team_color(7) == 0xE74C3C and texts.team_color(None) == 0x5865F2
    assert texts.footballer(7, 0) == "Pupet" and texts.footballer(7, 9) == "?" and texts.footballer(None, 1) == "?"
    assert all(len(v) == 7 for v in texts.FOOTBALLERS.values())


@pytest.mark.parametrize("elo, rank, division, low, high", [
    (0, "Bois", 3, 0, 100), (99, "Bois", 3, 0, 100), (100, "Bois", 2, 100, 200), (299, "Bois", 1, 200, 300),
    (300, "Bronze", 3, 300, 400), (899, "Argent", 1, 800, 900), (1799, "Diamant", 1, 1700, 1800),
    (1800, "Challenger", 0, 1800, None), (5000, "Challenger", 0, 1800, None), (-20, "Bois", 3, 0, 100),
])
def test_tier(elo, rank, division, low, high):
    t = Tier(elo)
    assert (t.rank, t.division, t.low, t.high) == (rank, division, low, high)


def test_tier_labels_and_badges():
    assert Tier(450).label("en") == "Bronze 2" and Tier(450).badge == "T_Rank_Bronze_2.png"
    assert Tier(2000).label("pl") == "Challenger" and Tier(2000).badge == "T_Rank_Challenger.png"
    assert Tier(950).key() == ("Or", 3) and Tier(1000).key() == ("Or", 2)


@pytest.mark.parametrize("seconds, fr, en, pl", [
    (5, "il y a 5 s", "5 s ago", "5 s temu"), (125, "il y a 2 min", "2 min ago", "2 min temu"),
    (7300, "il y a 2 h", "2 h ago", "2 godz. temu"), (86400, "il y a 1 j", "1 d ago", "1 dzień temu"),
    (3 * 86400, "il y a 3 j", "3 d ago", "3 dni temu"), (-4, "il y a 0 s", "0 s ago", "0 s temu"),
])
def test_ago(seconds, fr, en, pl):
    assert (texts.ago(seconds, "fr"), texts.ago(seconds, "en"), texts.ago(seconds, "pl")) == (fr, en, pl)


def test_number():
    assert texts.number(1234567, "fr") == "1 234 567" and texts.number(1234567, "en") == "1,234,567"
    assert texts.number(999, "pl") == "999"


def fields(text):
    return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)


def test_texts_same_keys_and_placeholders_in_all_languages():
    for lang in LANGS:
        assert set(T[lang]) == set(T["fr"]), lang
        for key, value in T["fr"].items():
            assert fields(T[lang][key]) == fields(value), "%s.%s : mêmes {champs} que le français" % (lang, key)
    for table in (texts.RANK_NAMES, texts.SCHEMES, texts.KINDS):
        assert all(set(table[lang]) == set(table["fr"]) for lang in LANGS)
    assert all(len(texts.SUPERS[lang]) == 8 for lang in LANGS)


def test_command_texts_translated():
    for english, tr in texts.COMMAND_TEXTS.items():
        assert set(tr) == {"fr", "pl"} and all(tr.values()), english
    # noms de commandes Discord : minuscules, sans espace ni accent, 32 caractères au plus
    for english in ("profile", "player", "leaderboard", "rank", "match", "id", "live", "status", "meta", "mode"):
        for name in texts.COMMAND_TEXTS[english].values():
            assert re.fullmatch(r"[a-z0-9_-]{1,32}", name), name


# --- accord avec le site (web/lib/game.ts) ---

def ts_object(name):
    """Le littéral d'objet ou de tableau qui suit « export const NAME… = » dans game.ts, converti en JSON."""
    src = open(GAME_TS, encoding="utf-8").read()
    start = src.index("export const %s" % name)
    start = src.index("=", start) + 1
    open_char = src[start:].lstrip()[0]
    close_char = "}" if open_char == "{" else "]"
    i = src.index(open_char, start)
    depth = 0
    for j in range(i, len(src)):
        depth += {open_char: 1, close_char: -1}.get(src[j], 0)
        if depth == 0:
            break
    body = src[i:j + 1]
    body = re.sub(r"//[^\n]*", "", body)
    body = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*|\d+)\s*:", r'\1"\2":', body)
    body = re.sub(r",(\s*[}\]])", r"\1", body)
    return json.loads(body)


def test_same_teams_as_site():
    web = ts_object("TEAMS")
    for animal, (name, emoji, color, logo) in texts.TEAMS.items():
        w = web[str(animal)]
        assert (w["name"], w["emoji"], int(w["color"][1:], 16), w["logo"]) == (name, emoji, color, logo)


def test_same_footballers_as_site():
    web = ts_object("FOOTBALLERS")
    assert {int(k): v for k, v in web.items()} == texts.FOOTBALLERS


def test_same_ranks_as_site():
    web = ts_object("RANKS")
    assert [(r["min"], r["name"], int(r["color"][1:], 16)) for r in web] == [(m, n, c) for m, n, c, _ in texts.RANKS]
    assert ts_object("RANK_NAMES") == texts.RANK_NAMES


def test_same_vocabulary_as_site():
    assert ts_object("SCHEMES") == texts.SCHEMES
    assert ts_object("KINDS") == texts.KINDS
    supers = ts_object("SUPERS")
    assert {lang: [supers[lang][str(i)] for i in range(8)] for lang in LANGS} == texts.SUPERS
