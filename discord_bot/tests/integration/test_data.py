"""data.py (lectures du bot) sur une base remplie par le serveur de jeu (store.Store)."""
import psycopg
import pytest

import embeds
import store
from data import Data, split_tag
from texts import LANGS

from conftest import run


def token(n):
    return "jeton%027d" % n


TACTIC = "BETON;LIBERO,STOPPEUR,DEFENSEUR,DEFENSEUR,MILIEU,PIVOT;-;-;-;-"


def team(goals, number=5):
    players = [dict(number=n, slot=n - 1 if n else -1, goals=goals if n == number else 0, shots=2, passes=4, passes_ok=3,
                    recoveries=1, distance=900, depth=0.5, lateral=0.5, origin_role=None) for n in range(7)]
    return dict(shots=5, possession=50, passes_ok=20, passes=28, recoveries=9, saves=2, supers=1, super_types=1,
                max_deficit=0, goals=[dict(minute=10 + i, number=number, own_goal=False) for i in range(goals)],
                super_events=[], shot_events=[], players=players, heatmap=[0] * 96, ball_heatmap=[0] * 96)


@pytest.fixture
def filled(fresh_db):
    """Trois comptes (dont deux « yu »), trois matchs, le statut du serveur et un direct."""
    st = store.Store(fresh_db)
    yu = st.login(token(1), "yu")
    yu2 = st.login(token(2), "Yu")
    bob = st.login(token(3), "Bob_%")
    st.login(token(4), "Jamais classé")
    ids = []
    for score in ((2, 1), (0, 0), (3, 0)):
        stats = dict(match_id=1, golden_goal=False, heat_size=(12, 8), teams=[team(score[0]), team(score[1], 2)])
        mid, _ = st.record_match([dict(player=yu, name="yu", animal=7, clothes=0, tactic=TACTIC),
                                  dict(player=bob, name="Bob_%", animal=3, clothes=0, tactic="ORIGINE")],
                                 score, score, stats=stats, half_seconds=240)
        ids.append(mid)
    mid, _ = st.record_match([dict(player=yu2, name="Yu", animal=12), dict(player=None, name="Copain", animal=1)],
                             (1, 0), (1, 0), kind="private")
    ids.append(mid)
    st.write_status(5, 1, 2, 1)
    st.write_live([dict(key="ABCD-9", kind="ranked", started=None, host_id=yu.id, host_name="yu", host_animal=7,
                        host_elo=yu.elo, guest_id=bob.id, guest_name="Bob_%", guest_animal=3, guest_elo=bob.elo,
                        score_host=1, score_guest=0, minute=20, half=0, half_seconds=240, stadium=1, spectators=0,
                        stats=None, ended=False, outcome=None, match_db=None)])
    tags = {p.id: p.tag for p in (yu, yu2, bob)}
    st.close()
    return dict(url=fresh_db, yu=yu.id, yu2=yu2.id, bob=bob.id, matches=ids, tags=tags)


async def with_data(url, fn):
    d = Data(url)
    await d.start()
    try:
        return await fn(d)
    finally:
        await d.close()


def query(filled, fn):
    return run(with_data(filled["url"], fn))


@pytest.mark.parametrize("text, expected", [("yu#a3F9", ("yu", "a3f9")), ("yu", ("yu", None)), ("a#b#c0", ("a#b", "c0")),
                                            ("x#zz", ("x#zz", None)), ("yu#", ("yu", ""))])
def test_split_tag(text, expected):
    assert split_tag(text) == expected


def test_search_players(filled):
    rows = query(filled, lambda d: d.search_players("yu"))
    assert [r["id"] for r in rows] == [filled["yu"]], "seuls les joueurs classés ; Yu n'a pas de match classé"
    assert rows[0]["name"] == "yu#" + filled["tags"][filled["yu"]]
    assert [r["id"] for r in query(filled, lambda d: d.search_players("%"))] == [filled["bob"]], \
        "le % de la saisie n'est pas un joker : seul « Bob_% » le contient"
    assert query(filled, lambda d: d.search_players("y_")) == [], "le _ non plus"
    assert [r["id"] for r in query(filled, lambda d: d.search_players("b_%"))] == [filled["bob"]]
    tag = filled["tags"][filled["yu"]]
    assert [r["id"] for r in query(filled, lambda d: d.search_players("YU#" + tag[:2]))] == [filled["yu"]]


def test_find_player(filled):
    yu, yu2 = filled["yu"], filled["yu2"]
    assert query(filled, lambda d: d.find_player(str(yu))) == yu
    assert query(filled, lambda d: d.find_player("Yu#" + filled["tags"][yu2])) == yu2
    assert query(filled, lambda d: d.find_player("YU")) == yu, "sans tag : le « yu » qui a le plus de matchs"
    assert query(filled, lambda d: d.find_player("personne")) is None
    assert query(filled, lambda d: d.find_player("99999")) is None


def test_player(filled):
    p = query(filled, lambda d: d.player(filled["yu"]))
    assert p["name"] == "yu#" + filled["tags"][filled["yu"]] and p["games"] == 3 and (p["wins"], p["draws"]) == (2, 1)
    assert (p["pos"], p["total"]) == (1, 2)
    assert p["teams"] == [dict(animal=7, n=3, w=2)]
    assert p["scheme"] == dict(scheme="BETON", n=3, w=2)
    assert p["averages"]["n"] == 3 and p["averages"]["goals"] == pytest.approx(5 / 3)
    assert len(p["recent"]) == 3 and p["recent"][0]["opp_name"].startswith("Bob_%#")
    assert query(filled, lambda d: d.player(424242)) is None
    for lang in LANGS:
        assert embeds.profile(embeds.Look(), lang, p).title == p["name"]


def test_leaderboard_and_counts(filled):
    rows = query(filled, lambda d: d.leaderboard())
    assert [r["id"] for r in rows] == [filled["yu"], filled["bob"]] and [r["pos"] for r in rows] == [1, 2]
    assert rows[0]["team"] == 7
    low = query(filled, lambda d: d.leaderboard(0, 400))
    assert [r["id"] for r in low] == [filled["bob"]] and low[0]["pos"] == 2, "place dans tout le classement"
    assert query(filled, lambda d: d.ranked_count()) == 2
    assert query(filled, lambda d: d.ranked_count(1800, None)) == 0
    embeds.leaderboard(embeds.Look(), "fr", rows, 2)


def test_match(filled):
    first = filled["matches"][0]
    m = query(filled, lambda d: d.match(first))
    assert (m["score_host"], m["score_guest"], m["kind"], m["has_stats"]) == (2, 1, "ranked", True)
    assert [s["side"] for s in m["sides"]] == [0, 1] and m["sides"][1]["name"].startswith("Bob_%#")
    assert [(e["side"], e["minute"]) for e in m["events"]] == [(0, 10), (1, 10), (0, 11)]
    priv = query(filled, lambda d: d.match(filled["matches"][3]))
    assert priv["sides"][1]["name"] == "Copain", "invité sans compte : le pseudo seul"
    assert query(filled, lambda d: d.match(424242)) is None
    for lang in LANGS:
        assert "2 – 1" in embeds.match(embeds.Look(), lang, m).description


def test_last_and_after(filled):
    ids = filled["matches"]
    assert query(filled, lambda d: d.last_match_id()) == ids[-1]
    assert query(filled, lambda d: d.matches_after(ids[0])) == ids[1:]
    assert query(filled, lambda d: d.matches_after(ids[0], limit=1)) == ids[1:2]


def test_status_totals_live_meta(filled):
    assert query(filled, lambda d: d.status()) == dict(online=5, queued=1, rooms=2, live_matches=1)
    assert query(filled, lambda d: d.totals()) == dict(players=2, matches=4, goals=7)
    live = query(filled, lambda d: d.live())
    assert [r["key"] for r in live] == ["ABCD-9"] and live[0]["host_name"].startswith("yu#")
    meta = {r["animal"]: r for r in query(filled, lambda d: d.meta("ranked"))}
    assert meta[7] == dict(animal=7, n=3, w=2, d=1) and 12 not in meta
    assert 12 in {r["animal"] for r in query(filled, lambda d: d.meta(None))}


def test_status_and_live_too_old(filled):
    with psycopg.connect(filled["url"], autocommit=True) as conn:
        conn.execute("UPDATE server_status SET updated = now() - interval '2 minutes'")
        conn.execute("UPDATE live_matches SET updated = now() - interval '1 minute'")
    assert query(filled, lambda d: d.status()) is None, "serveur de jeu arrêté"
    assert query(filled, lambda d: d.live()) == []


def test_empty_database(fresh_db):
    store.Store(fresh_db).close()
    assert run(with_data(fresh_db, lambda d: d.last_match_id())) == 0
    assert run(with_data(fresh_db, lambda d: d.status())) is None
    assert run(with_data(fresh_db, lambda d: d.totals())) == dict(players=0, matches=0, goals=0)


def test_missing_tables_do_not_break_status_and_live(fresh_db):
    """Base vide (serveur de jeu jamais lancé) : /serveur et /direct répondent quand même."""
    assert run(with_data(fresh_db, lambda d: d.status())) is None
    assert run(with_data(fresh_db, lambda d: d.live())) == []
