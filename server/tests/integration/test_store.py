"""store.py sur une vraie base Postgres (base de test vidée avant chaque test, schéma de schema.sql)."""
import hashlib
import json
import random

import psycopg
import pytest

import leagues as LS
import protocol as P
import store
import testdb
from helpers import TACTIC_A, team_stats


@pytest.fixture
def st(fresh_db):
    s = store.Store(fresh_db)
    yield s
    s.close()


def token(n):
    return "jeton%027d" % n


def one(st, sql, params=()):
    return st.db.one(sql, params)


def test_testdb_refuses_a_real_database():
    with pytest.raises(SystemExit):
        testdb.fresh_test_db("postgresql://u:p@127.0.0.1:5432/pet-soccer")


def test_schema_can_be_replayed(st, fresh_db):
    # schema.sql est rejoué à chaque démarrage du serveur : rien ne casse, les données restent
    st.login(token(1), "Alice")
    again = store.Store(fresh_db)
    again.close()
    assert one(st, "SELECT count(*) FROM players")[0] == 1


def test_schema_tags_old_accounts(fresh_db):
    """Les comptes d'avant le tag reçoivent le leur au démarrage, sans doublon pour un même pseudo."""
    with psycopg.connect(fresh_db, autocommit=True) as conn:
        conn.execute("CREATE TABLE players (id serial PRIMARY KEY, token text NOT NULL UNIQUE, name text NOT NULL,"
                     " elo integer NOT NULL DEFAULT 400, games integer NOT NULL DEFAULT 0, wins integer NOT NULL DEFAULT 0,"
                     " draws integer NOT NULL DEFAULT 0, losses integer NOT NULL DEFAULT 0, peak integer NOT NULL DEFAULT 400,"
                     " mod_version integer NOT NULL DEFAULT 0, created timestamptz NOT NULL DEFAULT now(),"
                     " last_seen timestamptz NOT NULL DEFAULT now())")
        conn.execute("INSERT INTO players (token, name) VALUES ('abcd1111', 'yu'), ('abcd2222', 'YU'), ('ffff0000', 'bob')")
    s = store.Store(fresh_db)
    rows = s.db.all("SELECT name, tag FROM players ORDER BY id")
    s.close()
    assert rows == [("yu", "abcd"), ("YU", "abcd2"), ("bob", "ffff")]


def test_migrate_elo_v2_runs_once(st, fresh_db):
    a = st.login(token(1), "Alice")
    st.db.execute("UPDATE players SET elo = 1000, peak = 1200 WHERE id = %s", (a.id,))
    with open(store.SCHEMA_FILE.replace("schema.sql", "migrate_elo_v2.sql"), encoding="utf-8") as f:
        sql = f.read()
    with psycopg.connect(fresh_db, autocommit=True) as conn:
        conn.execute(sql)
        conn.execute(sql)  # une deuxième fois : rien ne change
    assert one(st, "SELECT elo, peak FROM players WHERE id = %s", (a.id,)) == (400, 600)


def test_login_creates_then_finds_account(st):
    assert st.login("court", "Alice") is None, "jeton refusé : pas de compte"
    a = st.login(token(1), "  Alice\x01 ", mod_version=13)
    digest = hashlib.sha256(token(1).encode()).hexdigest()
    assert (a.name, a.elo, a.games, a.peak, a.tag) == ("Alice", store.ELO_START, 0, store.ELO_START, digest[:4])
    assert one(st, "SELECT token, mod_version FROM players WHERE id = %s", (a.id,)) == (digest, 13)
    again = st.login(token(1), "Alice")
    assert again is a, "un seul objet par compte"
    st.login(token(1), "Alicia")
    assert a.name == "Alicia"
    assert sorted(r[0] for r in st.db.all("SELECT name FROM player_names WHERE player_id = %s", (a.id,))) == ["Alice", "Alicia"]


def test_tag_changes_only_with_name(st):
    a = st.login(token(1), "yu")
    tag = a.tag
    st.login(token(1), "YU")
    assert a.tag == tag, "même pseudo à la casse près : même tag"


def test_record_ranked_match(st):
    a, b = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    sides = [dict(player=a, name="Alice", animal=7, clothes=0, tactic=TACTIC_A),
             dict(player=b, name="Bob", animal=12, clothes=1, tactic="ORIGINE")]
    stats = dict(match_id=9, golden_goal=True, heat_size=(12, 8), teams=[team_stats(5, 2), team_stats(3, 1, origin=True)])
    match_id, deltas = st.record_match(sides, (2, 1), (2, 1), room_code="ABCD", started=None, stadium=3,
                                       half_seconds=120, mod_version=13, stats=stats)
    assert deltas == (24, -16)
    assert (a.elo, a.games, a.wins, a.peak) == (424, 1, 1, 424) and (b.elo, b.losses) == (384, 1)
    assert one(st, "SELECT elo, games, wins FROM players WHERE id = %s", (a.id,)) == (424, 1, 1)
    m = one(st, "SELECT kind, rated, outcome, score_host, score_guest, stadium, half_seconds, golden_goal, has_stats,"
                " room_code, mod_version FROM matches WHERE id = %s", (match_id,))
    assert m == ("ranked", True, "played", 2, 1, 3, 120, True, True, "ABCD", 13)
    rows = st.db.all("SELECT side, result, elo_before, elo_after, delta, scheme, roles, layouts, shots, heat_depth"
                     " FROM match_players WHERE match_id = %s ORDER BY side", (match_id,))
    assert rows[0][:5] == (0, "W", 400, 424, 24) and rows[1][:5] == (1, "L", 400, 384, -16)
    assert rows[0][5] == "BETON" and rows[0][6][0] == "LIBERO" and rows[0][7]["play"][0] == [0.2, 0.23]
    assert rows[1][5] == "ORIGINE" and rows[1][6] is None
    assert (rows[0][8], rows[1][8], rows[0][9]) == (5, 3, 12)
    assert one(st, "SELECT count(*) FROM match_footballers WHERE match_id = %s", (match_id,))[0] == 14
    roles = st.db.all("SELECT side, number, role FROM match_footballers WHERE match_id = %s AND number IN (0, 1, 6)"
                      " ORDER BY side, number", (match_id,))
    assert roles == [(0, 0, None), (0, 1, "LIBERO"), (0, 6, "PIVOT"), (1, 0, None), (1, 1, "ORIGINE_DEF"), (1, 6, "ORIGINE_ATT")]
    kinds = [r[0] for r in st.db.all("SELECT kind FROM match_events WHERE match_id = %s ORDER BY seq", (match_id,))]
    assert kinds.count("goal") == 3 and kinds.count("super") == 2 and kinds.count("shot") == 4


def test_forfeit_and_floor_at_zero(st):
    a, b = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    st.db.execute("UPDATE players SET elo = 5 WHERE id = %s", (a.id,))
    a.elo = 5
    sides = [dict(player=a, name="Alice"), dict(player=b, name="Bob")]
    match_id, deltas = st.record_match(sides, (0, 0), (0, 3), forfeit_side=0)
    assert deltas[0] == -5 and a.elo == 0, "l'Elo ne descend pas sous 0"
    assert one(st, "SELECT outcome, forfeit_side FROM matches WHERE id = %s", (match_id,)) == ("forfeit", 0)
    assert one(st, "SELECT result FROM match_players WHERE match_id = %s AND side = 0", (match_id,)) == ("L",)


def test_private_match_without_account(st):
    a = st.login(token(1), "Alice")
    sides = [dict(player=a, name="Alice", animal=1), dict(player=None, name="Copain", animal=2)]
    match_id, deltas = st.record_match(sides, (1, 1), (1, 1), kind="private", rated=True)
    assert deltas == (0, 0) and a.games == 0, "il faut deux comptes pour l'Elo"
    assert one(st, "SELECT rated FROM matches WHERE id = %s", (match_id,)) == (False,)
    assert one(st, "SELECT player_id, name, result, elo_before FROM match_players WHERE match_id = %s AND side = 1",
               (match_id,)) == (None, "Copain", "D", None)


def test_attach_stats_only_once(st):
    a, b = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    match_id, _ = st.record_match([dict(player=a), dict(player=b)], (0, 0), (0, 0))
    first = dict(match_id=1, golden_goal=False, heat_size=(12, 8), teams=[team_stats(2, 0), team_stats(3, 0)])
    st.attach_stats(match_id, first)
    st.attach_stats(match_id, dict(first, teams=[team_stats(50, 0), team_stats(50, 0)]))
    assert one(st, "SELECT shots FROM match_players WHERE match_id = %s AND side = 1", (match_id,)) == (3,)


def test_own_goals_counted_for_scorer(st):
    a, b = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    t0, t1 = team_stats(3, 1), team_stats(1, 0)
    t0["goals"].append(dict(minute=80, number=4, own_goal=True))  # le n° 4 de l'autre équipe marque contre son camp
    stats = dict(match_id=1, golden_goal=False, heat_size=(12, 8), teams=[t0, t1])
    match_id, _ = st.record_match([dict(player=a), dict(player=b)], (2, 0), (2, 0), stats=stats)
    assert one(st, "SELECT own_goals FROM match_footballers WHERE match_id = %s AND side = 1 AND number = 4",
               (match_id,)) == (1,)
    assert one(st, "SELECT count(*) FROM match_events WHERE match_id = %s AND kind = 'own_goal'", (match_id,)) == (1,)


def test_record_dodge_streak(st):
    a, b = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    assert st.record_dodge(a, b, "ABCD") == (-5, 1)
    assert st.record_dodge(a, None) == (-10, 2)
    assert (a.elo, a.dodge_streak) == (385, 2)
    st.record_match([dict(player=a), dict(player=b)], (1, 1), (1, 1))
    assert a.dodge_streak == 0 and one(st, "SELECT dodge_streak FROM players WHERE id = %s", (a.id,)) == (0,)
    assert one(st, "SELECT count(*), sum(delta) FROM dodges WHERE player_id = %s", (a.id,)) == (2, -15)


def test_possession(st):
    a, b = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    match_id, _ = st.record_match([dict(player=a), dict(player=b)], (0, 0), (0, 0))
    t = dict(hold=10.0, loose=2.0, gk_hold=1.0, super=0.5, spells=4, spells_dead=1, play=60.0, longest=5.0,
             game_counter=11.0)
    st.record_possession(match_id, [t, t])
    st.record_possession(match_id, [t, t])  # déjà là : ignoré
    assert one(st, "SELECT count(*) FROM match_possession WHERE match_id = %s", (match_id,)) == (2,)


def test_status_and_live(st):
    st.write_status(3, 1, 2, 1)
    st.write_status(5, 0, 2, 1)
    assert one(st, "SELECT online, queued, rooms, live_matches FROM server_status") == (5, 0, 2, 1)
    row = dict(key="ABCD-1", kind="ranked", started=1_700_000_000.0, host_id=None, host_name="Alice", host_animal=3,
               host_elo=400, guest_id=None, guest_name="Bob", guest_animal=5, guest_elo=380, score_host=1,
               score_guest=0, minute=12, half=0, half_seconds=240, stadium=2, spectators=1,
               stats=dict(golden_goal=False, teams=[]), ended=False, outcome=None, match_db=None)
    st.write_live([row, dict(row, key="WXYZ-2", stats=None)])
    assert one(st, "SELECT count(*) FROM live_matches")[0] == 2
    st.write_live([dict(row, score_host=2, ended=True, outcome="played")])
    assert st.db.all("SELECT key, score_host, ended, outcome, stats->>'golden_goal' FROM live_matches") == [
        ("ABCD-1", 2, True, "played", "false")]
    st.write_live([])
    assert one(st, "SELECT count(*) FROM live_matches")[0] == 0


def test_set_solo(st):
    a = st.login(token(1), "Alice")
    assert st.set_solo(token(1), (1032, 25, 14, 3, 8, 1100)) is True
    assert one(st, "SELECT solo_elo, solo_games, solo_peak FROM players WHERE id = %s", (a.id,)) == (1032, 25, 1100)
    assert st.set_solo(token(2), (1, 1, 1, 0, 0, 1)) is False, "jeton inconnu : pas de compte créé"
    assert st.set_solo("court", (1, 1, 1, 0, 0, 1)) is False
    assert one(st, "SELECT count(*) FROM players")[0] == 1


def test_top_total_rank(st):
    players = [st.login(token(n), "J%d" % n) for n in range(1, 5)]
    assert st.total() == 0 and st.rank(players[0]) == 0 and st.top(8) == []
    a, b, c, d = players
    st.record_match([dict(player=a), dict(player=b)], (3, 0), (3, 0))
    st.record_match([dict(player=c), dict(player=d)], (1, 0), (1, 0))
    assert st.total() == 4
    top = st.top(8)
    assert [p.id for p in top] == [a.id, c.id, d.id, b.id]
    assert [st.rank(p) for p in (a, c, d, b)] == [1, 2, 3, 4]
    assert [p.id for p in st.top(2)] == [a.id, c.id]


def test_database_reconnects(st):
    st.db.conn.close()
    assert st.db.one("SELECT 1") == (1,), "connexion rouverte d'elle-même"


def test_transaction_is_all_or_nothing(st):
    def body(c):
        c.execute("INSERT INTO server_status (id, updated, online, queued, rooms, live_matches) VALUES (1, now(), 1, 0, 0, 0)")
        c.execute("SELECT * FROM n_existe_pas")
    with pytest.raises(store.DatabaseError):
        st.db.transaction(body)
    assert one(st, "SELECT count(*) FROM server_status")[0] == 0


def test_leagues_survive_restart(st):
    """leagues.py garde ses ligues dans la table leagues : un serveur relancé les retrouve."""
    settings = dict(qualifiers=4, reset=False, points_win=3, points_draw=1, form=2.0, goals_per_minute=0.2,
                    home_bonus=0.1, strength_effect=0.08, delay=10, half=4)
    ratings = [90.0] * 16
    lgs = LS.Leagues(st.db, rng=random.Random(1), fixed_code="LIGA", delay_scale=1.0, clock=lambda: 100.0)
    alice, bob = st.login(token(1), "Alice"), st.login(token(2), "Bob")
    assert lgs.command(alice, "Alice", P.LG_CREATE, dict(settings=settings, ratings=ratings, animal=3, clothes=0),
                       100.0) == P.LGE_NONE
    lgs.command(bob, "Bob", P.LG_JOIN, dict(code="LIGA", animal=5, clothes=0), 100.0)
    lgs.command(alice, "Alice", P.LG_START, {}, 100.0)
    lgs.command(alice, "Alice", P.LG_SKIP, {}, 101.0)
    lg = lgs.by_code["LIGA"]
    data = one(st, "SELECT code, closed, data FROM leagues WHERE id = %s", (lg.id,))
    assert data[:2] == ("LIGA", False) and data[2]["code"] == "LIGA"

    again = LS.Leagues(st.db, clock=lambda: 200.0)
    back = again.by_code["LIGA"]
    assert again.by_player[bob.id] is back and back.version == lg.version
    assert back.league.save(0) == lg.league.save(0)
    assert again.next_id == lg.id + 1

    lgs.command(bob, "Bob", P.LG_LEAVE, {}, 300.0)
    lgs.command(alice, "Alice", P.LG_LEAVE, {}, 300.0)
    assert one(st, "SELECT closed FROM leagues WHERE id = %s", (lg.id,)) == (True,)
    assert LS.Leagues(st.db).by_code == {}, "ligue fermée : pas rechargée"


def test_unreadable_league_is_skipped(st, capsys):
    st.db.execute("INSERT INTO leagues (id, code, closed, created, updated, data) VALUES (7, 'ZZZZ', false, 0, 0, %s)",
                  (json.dumps({"pas": "une ligue"}),))
    lgs = LS.Leagues(st.db)
    assert lgs.by_code == {} and lgs.next_id == 8
    assert "illisible" in capsys.readouterr().out
