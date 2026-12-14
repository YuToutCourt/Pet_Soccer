"""store.py sans base : Elo, dodges, pseudos, jetons, tactiques. La partie Postgres : tests/integration/test_store.py."""
import pytest

import store
from helpers import TACTIC_A


@pytest.mark.parametrize("streak, penalty", [(0, 5), (1, 5), (2, 10), (3, 15), (9, 45), (10, 50), (30, 50)])
def test_dodge_penalty(streak, penalty):
    assert store.dodge_penalty(streak) == penalty


def test_elo_equal_players():
    # 400 contre 400 : victoire d'un but +16, au placement (moins de 10 matchs) +24
    assert store.elo_delta(400, 20, 400, 2, 1) == 16
    assert store.elo_delta(400, 0, 400, 2, 1) == 24
    assert store.elo_delta(400, 0, 400, 1, 2) == -16, "le K du placement ne joue que sur les gains"
    assert store.elo_delta(400, 0, 400, 1, 1) == 0


@pytest.mark.parametrize("goals_for, goals_against, delta", [
    (1, 0, 16), (2, 0, 24), (3, 0, 28), (5, 0, 32), (0, 3, -28),
])
def test_elo_goal_margin(goals_for, goals_against, delta):
    # x1 jusqu'à 1 but, x1,5 à 2, puis (11 + écart) / 8
    assert store.elo_delta(1000, 50, 1000, goals_for, goals_against) == delta


def test_elo_expected_score():
    weak_wins = store.elo_delta(800, 50, 1200, 1, 0)
    strong_wins = store.elo_delta(1200, 50, 800, 1, 0)
    assert weak_wins > 16 > strong_wins > 0
    assert store.elo_delta(1200, 50, 800, 1, 1) < 0 < store.elo_delta(800, 50, 1200, 1, 1)
    # somme nulle entre deux joueurs hors placement
    assert store.elo_delta(1100, 50, 900, 2, 0) == -store.elo_delta(900, 50, 1100, 0, 2)


def test_clean_name():
    assert store.clean_name("  Alice  ") == "Alice"
    assert store.clean_name("A\x00l\x1fi\nce") == "Alice"
    assert store.clean_name("x" * 40) == "x" * store.NAME_MAX
    assert store.clean_name("") == "?" and store.clean_name("\x01\x02") == "?"


@pytest.mark.parametrize("token, ok", [
    ("a" * 16, True), ("a" * 64, True), ("a" * 15, False), ("a" * 65, False),
    ("abc-def-ghi-jkl-mno", False), ("é" * 20, False), ("Jeton0123456789AB", True),
])
def test_valid_token(token, ok):
    assert store.valid_token(token) is ok


def test_tagged_and_player_display():
    assert store.tagged("yu", "a3f9") == "yu#a3f9" and store.tagged("yu", None) == "yu"
    p = store.Player((7, "yu", 400, 0, 0, 0, 0, 400, "a3f9", 0))
    assert p.display == "yu#a3f9" and repr(p) == "yu#7 (400)"


def test_parse_tactic_full():
    t = store.parse_tactic(TACTIC_A)
    assert t["scheme"] == "BETON" and t["roles"][0] == "LIBERO" and t["roles"][5] == "PIVOT"
    assert t["layouts"]["play"][0] == [0.2, 0.23] and t["layouts"]["kickoff"] is None


def test_parse_tactic_partial_or_broken():
    assert store.parse_tactic(None) is None and store.parse_tactic("") is None
    assert store.parse_tactic("ORIGINE")["roles"] is None
    t = store.parse_tactic("BETON;LIBERO,STOPPEUR;1/2")
    assert t["roles"] is None and all(v is None for v in t["layouts"].values()), "rôles incomplets : pas de placement"
    roles = "LIBERO,STOPPEUR,DEFENSEUR,DEFENSEUR,MILIEU,PIVOT"
    t = store.parse_tactic("BETON;%s;a/b,1/2,1/2,1/2,1/2,1/2;1/2,1/2;" % roles)
    assert t["layouts"]["play"] is None, "placement illisible ignoré"
    assert t["layouts"]["kickoff"] is None, "placement de 2 joueurs au lieu de 6 ignoré"
    t = store.parse_tactic(";%s" % roles)
    assert t["scheme"] is None and len(t["roles"]) == 6
