"""embeds.py : fonctions pures, données de data.py -> discord.Embed (sans connexion à Discord)."""
import copy

import pytest

import embeds
from samples import LEADERBOARD, LIVE, MATCH, META, PROFILE
from texts import LANGS, T

LOOK = embeds.Look("https://petsoccer.exemple/", {"team_7": "<:team_7:1>", "rank_or_3": "<:rank_or_3:2>"})
BARE = embeds.Look()


def text_of(e):
    """Tout le texte d'un embed (titre, description, champs, pied), pour y chercher des morceaux."""
    d = e.to_dict()
    parts = [d.get("title", ""), d.get("description", ""), d.get("footer", {}).get("text", ""),
             d.get("author", {}).get("name", "")]
    for f in d.get("fields", []):
        parts += [f["name"], f["value"]]
    return "\n".join(parts)


def test_look_urls_and_emojis():
    assert LOOK.url("fr", "/match/3") == "https://petsoccer.exemple/fr/match/3"
    assert LOOK.img("P_Logo.png") == "https://petsoccer.exemple/img/P_Logo.png"
    assert BARE.url("fr", "/x") is None and BARE.img("x.png") is None
    assert LOOK.team(7) == "<:team_7:1>" and LOOK.team(3) == "🦕" and LOOK.team(None) == "❔"
    from texts import Tier
    assert LOOK.rank(Tier(950)) == "<:rank_or_3:2>" and LOOK.rank(Tier(2000)) == "👑"
    assert LOOK.logo(12).endswith("/logos/T_Logo_Pandrid.png") and LOOK.logo(99) is None
    assert LOOK.badge(Tier(450)).endswith("/ranks/T_Rank_Bronze_2.png")


def test_helpers():
    assert embeds._bar(50, 0, 100) == "▰" * 5 + "▱" * 5
    assert embeds._bar(150, 0, 100) == "▰" * 10 and embeds._bar(5, 0, None) == "▱" * 10
    assert embeds._pct(1, 3) == 33 and embeds._pct(5, 0) == 0
    assert embeds._cut("abcdef", 4) == "abc…" and embeds._cut("abc", 4) == "abc"
    assert embeds._pseudo("yu#a3f9") == "yu" and embeds._pseudo("Invité") == "Invité"
    assert embeds._signed(0) == "±0" and embeds._signed(5) == "+5" and embeds._signed(-3) == "-3"
    assert embeds._fmt1(1.5, "fr") == "1,5" and embeds._fmt1(1.5, "pl") == "1,5" and embeds._fmt1(1.5, "en") == "1.5"
    assert embeds._fmt1(None, "en") == "0.0"


@pytest.mark.parametrize("lang", LANGS)
def test_profile(lang):
    e = embeds.profile(LOOK, lang, copy.deepcopy(PROFILE))
    d = e.to_dict()
    assert d["title"] == "yu#a3f9" and d["url"] == "https://petsoccer.exemple/%s/player/7" % lang
    text = text_of(e)
    assert T[lang]["rank_pos"].format(pos=3, total=40) in text
    assert "🟩" in text and "🟥" in text and "🟨" in text
    assert "Lyon Lions" in text and "Borussia Tigermund" in text
    assert "`+12`" in text and "/%s/match/100" % lang in text
    assert d["thumbnail"]["url"].endswith("T_Rank_Platine_3.png")


def test_profile_top_and_placement():
    p = dict(copy.deepcopy(PROFILE), elo=1900, games=4, recent=[], teams=[], scheme=None, averages=dict(n=0))
    text = text_of(embeds.profile(BARE, "fr", p))
    assert T["fr"]["top"] in text and T["fr"]["placement"].format(n=4) in text
    assert T["fr"]["last_matches"] not in text and T["fr"]["teams"] not in text


@pytest.mark.parametrize("lang", LANGS)
def test_leaderboard(lang):
    e = embeds.leaderboard(LOOK, lang, LEADERBOARD, 40)
    text = text_of(e)
    assert "🥇" in text and "🥈" in text and "`  4.`" not in text and "` 4.`" in text
    assert T[lang]["players_count"].format(n=40) in text
    assert "`40-2-8`" in text


def test_leaderboard_one_rank_and_empty():
    e = embeds.leaderboard(BARE, "en", [], 0, (900, 1200))
    assert "Gold" in e.title and e.description == T["en"]["leaderboard_empty"]


@pytest.mark.parametrize("lang", LANGS)
def test_match_sheet(lang):
    e = embeds.match(LOOK, lang, copy.deepcopy(MATCH))
    d = e.to_dict()
    assert d["title"] == "⚽ " + T[lang]["match_title"].format(id=501)
    assert d["color"] == 0xE74C3C, "couleur de l'équipe gagnante (Lyon Lions)"
    text = text_of(e)
    assert "2 – 1" in text and T[lang]["golden"] in text and T[lang]["duration"].format(m=9) in text
    assert "`+22`" in text and "`-15`" in text
    assert T[lang]["promoted"].format(name="Alice#aaaa", tier="%s 3" % {"fr": "Or", "en": "Gold", "pl": "Złoto"}[lang]) in text
    assert T[lang]["demoted"].format(name="Bob#bbbb", tier="%s 1" % {"fr": "Argent", "en": "Silver", "pl": "Srebro"}[lang]) in text
    assert "Clawinho" in text, "buteur n°5 des Lions"
    assert "Shevchoktyl" in text, "c.s.c. du n°4 du Dynamo, compté pour les Lions"
    assert "```" in text and "Alice" in text


def test_match_draw_forfeit_without_stats():
    m = copy.deepcopy(MATCH)
    m.update(score_host=1, score_guest=1, outcome="forfeit", forfeit_side=1, has_stats=False, golden_goal=False,
             duration_s=None, events=[])
    for s in m["sides"]:
        s.update(elo_before=None, elo_after=None)
    e = embeds.match(BARE, "fr", m)
    assert e.color.value == embeds.GREY
    text = text_of(e)
    assert T["fr"]["forfeit"].format(name="Bob#bbbb") in text and "```" not in text and e.fields == []


@pytest.mark.parametrize("lang", LANGS)
def test_live(lang):
    e = embeds.live(LOOK, lang, LIVE)
    text = text_of(e)
    assert "🔴 37'" in text and "🏁 " + T[lang]["ended"] in text
    assert T[lang]["spectators"].format(n=2) in text
    assert "/%s/direct/ABCD-1" % lang in text and "/%s/match/77" % lang in text
    assert e.description is None


def test_live_empty_or_all_ended():
    assert embeds.live(BARE, "en", []).description == T["en"]["live_empty"]
    ended = [dict(LIVE[1])]
    assert embeds.live(BARE, "en", ended).description == T["en"]["live_empty"]
    golden = [dict(LIVE[0], half=2)]
    assert T["fr"]["golden_time"] in text_of(embeds.live(BARE, "fr", golden))


def test_status():
    on = embeds.status(LOOK, "fr", dict(online=12, queued=1, rooms=3, live_matches=2),
                       dict(players=1234, matches=5000, goals=17000))
    text = text_of(on)
    assert "**12**" in text and "**2**" in text and "1 234 joueurs" in text
    off = embeds.status(BARE, "en", None, None)
    assert off.description == T["en"]["status_off"] and off.fields == []


@pytest.mark.parametrize("lang", LANGS)
def test_meta(lang):
    e = embeds.meta(LOOK, lang, META, "ranked")
    names = [f.name for f in e.fields]
    assert names == ["🟥 S", "🟧 A", "🟨 B", "🟩 C", "🟦 D"]
    assert "Lyon Lions" in e.fields[0].value and "Shalke" not in text_of(e), "moins de 5 matchs : écartée"
    assert e.thumbnail.url.endswith("T_Logo_Lions.png")
    assert T[lang]["meta_desc"].format(kind=embeds.KINDS[lang]["ranked"].lower(), n=100) in e.description


def test_meta_empty_all_kinds():
    e = embeds.meta(BARE, "fr", [dict(animal=1, n=2, w=1, d=0)], None)
    assert e.description == T["fr"]["meta_empty"]


def test_cup_match_named_in_every_language():
    """Match de tournoi (3.0) : le type est traduit, pas affiché tel quel (« cup »)."""
    for lang, word in (("fr", "Tournoi"), ("en", "Tournament"), ("pl", "Turniej")):
        m = dict(copy.deepcopy(MATCH), kind="cup")
        text = text_of(embeds.match(LOOK, lang, m))
        assert word in text and "cup" not in text.split()
    assert embeds.meta(BARE, "en", META, "cup").description.startswith("Team score in tournament")
