"""seed_demo.py sans base : les faux matchs ont le format réel (ils passent par protocol.py comme ceux du jeu)."""
import random

import pytest

import protocol as P
import seed_demo as S
import store


def test_clamp():
    assert S.clamp(-1) == 0.0 and S.clamp(2) == 1.0 and S.clamp(0.3) == 0.3 and S.clamp(5, 0, 3) == 3


def test_poisson_mean():
    rng = random.Random(1)
    values = [S.poisson(rng, 2.0) for _ in range(4000)]
    assert all(v >= 0 for v in values)
    assert 1.8 < sum(values) / len(values) < 2.2


@pytest.mark.parametrize("total, weights", [(0, [1, 2]), (10, [1, 1, 1]), (7, [0, 5]), (5, [0, 0])])
def test_split_exact_sum(total, weights):
    out = S.split(random.Random(2), total, weights)
    assert len(out) == len(weights)
    assert sum(out) == (total if sum(weights) > 0 else 0)
    assert all(o == 0 for o, w in zip(out, weights) if w == 0)


def test_make_tactic_is_read_by_store():
    rng = random.Random(3)
    for i in range(200):
        fp = S.FakePlayer(rng, "J%d" % i, i)
        line, layout, roles = S.make_tactic(rng, fp)
        parsed = store.parse_tactic(line)
        assert len(layout) == 6
        if line == "ORIGINE":
            assert roles is None and parsed["roles"] is None
        else:
            assert parsed["roles"] == list(roles) and parsed["scheme"] in S.SCHEMES
            if fp.custom:
                assert parsed["layouts"]["play"] is not None and parsed["layouts"]["kickoff"] is not None


def test_blob_heat_range():
    heat = S.blob_heat([(0.5, 0.5, 1.0), (0.1, 0.9, 0.5)])
    assert len(heat) == S.HEAT_D * S.HEAT_L and max(heat) == 255 and min(heat) >= 0


def test_fake_match_round_trips_through_protocol():
    rng = random.Random(4)
    players = [S.FakePlayer(rng, "J%d" % i, i) for i in range(6)]
    for fp in players:
        fp.account = store.Player((players.index(fp) + 1, fp.name, 400, 0, 0, 0, 0, 400, "abcd", 0))
    for i in range(150):
        home, away = rng.sample(players, 2)
        if i % 5 == 0:
            away = None
        kind = rng.choice(["ranked", "private", "league"])
        sides, score, stats = S.fake_match(rng, home, away, "Invité", kind, 240)
        assert len(sides) == 2 and (sides[1]["player"] is None) == (away is None)
        for side, t in enumerate(stats["teams"]):
            scored = len(t["goals"])
            assert scored == score[side], "les buts du fil du match font le score"
            assert sum(p["goals"] for p in t["players"]) + sum(g["own_goal"] for g in t["goals"]) == scored
            assert len(t["players"]) == 7 and t["players"][0]["number"] == 0
        data = P.make_lobby(P.PKT_MATCH_STATS, 1, 1, P.make_match_stats(stats["match_id"], stats["teams"],
                                                                         stats["golden_goal"], stats["heat_size"]))
        back = P.read_match_stats(data)
        assert back["match_id"] == stats["match_id"] and back["golden_goal"] == stats["golden_goal"]
        assert [len(t["goals"]) for t in back["teams"]] == list(score)


@pytest.mark.parametrize("url", ["postgresql://u:p@127.0.0.1:5432/pet-soccer", "postgresql://u:p@127.0.0.1/prod"])
def test_demo_url_refuses_real_database(url):
    with pytest.raises(SystemExit):
        S.demo_url(url)


def test_demo_url_force_only_local():
    with pytest.raises(SystemExit):
        S.demo_url("postgresql://u:p@vps.exemple.fr:5432/pet-soccer", force=True)
