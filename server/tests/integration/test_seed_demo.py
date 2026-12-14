"""seed_demo.py sur la base de test : la base de démonstration du site (et des tests e2e de web/) se remplit."""
import sys

import psycopg

import seed_demo


def test_seed_demo_fills_database(fresh_db, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["seed_demo.py", "--db", fresh_db, "--matches", "60", "--players", "12",
                                      "--seed", "3"])
    seed_demo.main()
    assert "12 joueurs, 60 matchs" in capsys.readouterr().out
    # 12 joueurs : pas assez pour remplir un tournoi (16) ; ils restent en inscription
    with psycopg.connect(fresh_db) as conn:
        def one(sql):
            return conn.execute(sql).fetchone()
        assert one("SELECT count(*) FROM players") == (12,)
        assert one("SELECT count(*) FROM matches") == (60,)
        assert one("SELECT count(*) FROM match_players") == (120,)
        assert one("SELECT count(*) > 0 FROM matches WHERE has_stats") == (True,)
        assert one("SELECT count(*) > 0 FROM match_events WHERE kind = 'goal'") == (True,)
        assert one("SELECT count(*) FROM server_status") == (1,)
        assert one("SELECT count(*) FROM cups WHERE jsonb_typeof(data->'cup') = 'object'") == (0,)
        # Elo cohérent : avant + variation = après, pour chaque côté d'un match classé
        assert one("SELECT count(*) FROM match_players WHERE elo_before + delta <> elo_after") == (0,)
        # matchs étalés dans le passé, du plus ancien au plus récent
        assert one("SELECT bool_and(played_at <= now() AND started_at < played_at) FROM matches") == (True,)


def test_seed_demo_is_reproducible(fresh_db, monkeypatch):
    def run():
        monkeypatch.setattr(sys, "argv", ["seed_demo.py", "--db", fresh_db, "--matches", "20", "--players", "6"])
        seed_demo.main()
        with psycopg.connect(fresh_db) as conn:
            return conn.execute("SELECT name, elo, games FROM players ORDER BY id").fetchall()
    assert run() == run()


def test_seed_demo_cups(fresh_db, monkeypatch, capsys):
    """Avec assez de joueurs : un tournoi fini, un en cours dans le tableau, un en inscription (cups.py)."""
    monkeypatch.setattr(sys, "argv", ["seed_demo.py", "--db", fresh_db, "--matches", "40", "--players", "28",
                                      "--seed", "1"])
    seed_demo.main()
    assert "3 tournois" in capsys.readouterr().out
    with psycopg.connect(fresh_db) as conn:
        rows = conn.execute("SELECT closed, data->'cup' IS NOT NULL AND jsonb_typeof(data->'cup') = 'object',"
                            " (data->'cup'->>'over')::boolean FROM cups ORDER BY id").fetchall()
        assert rows == [(True, True, True), (False, True, False), (False, False, None)]
        assert conn.execute("SELECT count(*) > 0 FROM matches WHERE kind = 'cup' AND league_id IS NOT NULL").fetchone() == (True,)
