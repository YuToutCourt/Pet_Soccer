"""leagues.py : ligues en ligne (création, entrée, équipes, départ, délai, vue du joueur), sans réseau ni base.

Le forfait (journées manquées, déclaré par le créateur) est essayé dans test_league.py::test_forfeit, un scénario
complet par le réseau dans tests/functional/test_server.py::test_league.
"""
import random
import types

import pytest

import league as L
import leagues as LS
import protocol as P

RATINGS = [91.5, 88.0, 93.25, 86.0, 90.0, 89.5, 92.0, 87.25, 90.75, 88.5, 94.0, 85.5, 91.0, 89.0, 90.5, 87.75]  # 16 équipes (3.0)
SETTINGS = dict(qualifiers=4, reset=False, points_win=3, points_draw=1, form=2.0, goals_per_minute=0.2,
                home_bonus=0.1, strength_effect=0.08, delay=10, half=4)


def player(pid):
    return types.SimpleNamespace(id=pid)


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def lgs():
    clock = Clock()
    out = LS.Leagues(None, rng=random.Random(3), fixed_code="TEST", delay_scale=1.0, clock=clock, grace=30.0)
    out.test_clock = clock
    return out


def cmd(lgs, p, name, c, **args):
    return lgs.command(p, name, c, args, lgs.test_clock.t)


def create(lgs, owner=1, animal=0, **settings):
    s = dict(SETTINGS, **settings)
    return cmd(lgs, player(owner), "Créateur", P.LG_CREATE, settings=s, ratings=RATINGS, animal=animal, clothes=9)


def test_no_account():
    lgs = LS.Leagues(None)
    assert lgs.command(None, "x", P.LG_SYNC, {}, 0.0) == P.LGE_NO_ACCOUNT


def test_create_and_view(lgs):
    assert create(lgs) == P.LGE_NONE
    lg = lgs.by_code["TEST"]
    assert lg.owner == 1 and lg.members[0].clothes == 7, "tenue bornée à 7"
    view = lgs.view(player(1), 0, lgs.test_clock.t, lambda pid: P.LGM_ONLINE)
    assert view["code"] == "TEST" and view["flags"] == P.LGF_OWNER and view["state"] is None
    assert view["members"][0]["flags"] == P.LGM_ONLINE | P.LGM_ME | P.LGM_OWNER
    assert view["my_team"] == -1 and view["my_key"] == -1 and view["deadline"] == -1
    assert lgs.view(player(99), 0, 0.0, lambda pid: 0) is None and lgs.view(None, 0, 0.0, lambda pid: 0) is None
    assert create(lgs) == P.LGE_NONE and len(lgs.by_code) == 1, "demande répétée"


@pytest.mark.parametrize("bad", [
    dict(delay=-1), dict(delay=24 * 60 * 30 + 1), dict(half=0), dict(half=11), dict(form=21), dict(goals_per_minute=3),
    dict(home_bonus=2), dict(strength_effect=-1), dict(points_win=21), dict(points_draw=21),
])
def test_create_refuses_bad_settings(lgs, bad):
    assert create(lgs, **bad) == P.LGE_BAD


def test_create_refuses_bad_ratings_and_animal(lgs):
    p = player(1)
    assert cmd(lgs, p, "A", P.LG_CREATE, settings=SETTINGS, ratings=RATINGS[:5], animal=0, clothes=0) == P.LGE_BAD
    assert cmd(lgs, p, "A", P.LG_CREATE, settings=SETTINGS, ratings=[10.0] * 16, animal=0, clothes=0) == P.LGE_BAD
    assert cmd(lgs, p, "A", P.LG_CREATE, settings=SETTINGS, ratings=RATINGS, animal=16, clothes=0) == P.LGE_BAD


def test_limit_and_fixed_code(lgs):
    create(lgs, owner=1)
    assert create(lgs, owner=2) == P.LGE_LIMIT, "le code imposé est pris"
    full = LS.Leagues(None, max_leagues=0)
    assert full.command(player(1), "A", P.LG_CREATE, dict(settings=SETTINGS, ratings=RATINGS, animal=0, clothes=0),
                        0.0) == P.LGE_LIMIT


def test_join_by_code_and_without_code(lgs):
    create(lgs)
    assert cmd(lgs, player(2), "B", P.LG_JOIN, code="zzzz", animal=1, clothes=0) == P.LGE_UNKNOWN
    assert cmd(lgs, player(2), "B", P.LG_JOIN, code="test", animal=0, clothes=3) == P.LGE_TEAM_TAKEN
    lg = lgs.by_code["TEST"]
    assert [m.animal for m in lg.members] == [0, 1] and lg.members[1].clothes == 0
    assert cmd(lgs, player(2), "B", P.LG_JOIN, code="TEST", animal=5, clothes=0) == P.LGE_NONE, "demande répétée"
    assert cmd(lgs, player(3), "C", P.LG_JOIN, code="", animal=4, clothes=1) == P.LGE_NONE
    assert lgs.by_player[3] is lg and lg.members[2].animal == 4
    assert cmd(lgs, player(1), "A", P.LG_JOIN, code="", animal=4, clothes=1) == P.LGE_NONE, "déjà dans une ligue qui attend"


def test_join_full_league(lgs):
    create(lgs)
    for pid in range(2, 17):  # 16 équipes depuis la 3.0
        cmd(lgs, player(pid), "J%d" % pid, P.LG_JOIN, code="TEST", animal=pid - 1, clothes=0)
    assert cmd(lgs, player(50), "Z", P.LG_JOIN, code="TEST", animal=3, clothes=0) == P.LGE_FULL
    assert cmd(lgs, player(50), "Z", P.LG_JOIN, code="", animal=3, clothes=0) == P.LGE_UNKNOWN


def test_set_team(lgs):
    create(lgs)
    cmd(lgs, player(2), "B", P.LG_JOIN, code="TEST", animal=5, clothes=0)
    assert cmd(lgs, player(2), "B", P.LG_TEAM, animal=0, clothes=0) == P.LGE_TEAM_TAKEN
    assert cmd(lgs, player(2), "B", P.LG_TEAM, animal=20, clothes=0) == P.LGE_BAD
    assert cmd(lgs, player(2), "B", P.LG_TEAM, animal=6, clothes=12) == P.LGE_NONE
    assert (lgs.by_code["TEST"].members[1].animal, lgs.by_code["TEST"].members[1].clothes) == (6, 7)


def test_name_change_is_kept(lgs):
    create(lgs)
    cmd(lgs, player(1), "Nouveau nom", P.LG_SYNC)
    assert lgs.by_code["TEST"].members[0].name == "Nouveau nom"


def test_owner_leaving_before_start_closes(lgs):
    create(lgs)
    cmd(lgs, player(2), "B", P.LG_JOIN, code="TEST", animal=5, clothes=0)
    cmd(lgs, player(2), "B", P.LG_LEAVE)
    assert len(lgs.by_code["TEST"].members) == 1 and 2 not in lgs.by_player
    cmd(lgs, player(1), "A", P.LG_LEAVE)
    assert lgs.by_code == {} and lgs.by_player == {}


def test_start_only_by_owner(lgs):
    create(lgs)
    cmd(lgs, player(2), "B", P.LG_JOIN, code="TEST", animal=5, clothes=0)
    assert cmd(lgs, player(2), "B", P.LG_START) == P.LGE_NOT_OWNER
    assert cmd(lgs, player(1), "A", P.LG_START) == P.LGE_NONE
    lg = lgs.by_code["TEST"]
    assert lg.league.n_teams == 16 and lg.league.rounds == 15 and set(lg.league.humans) == {0, 5}
    assert lg.deadline == lgs.test_clock.t + 10, "délai de 10 « minutes » d'une seconde"
    assert cmd(lgs, player(1), "A", P.LG_START) == P.LGE_NONE, "demande répétée"
    assert cmd(lgs, player(3), "C", P.LG_JOIN, code="TEST", animal=7, clothes=0) == P.LGE_STARTED
    assert cmd(lgs, player(2), "B", P.LG_TEAM, animal=7, clothes=0) == P.LGE_STARTED
    view = lgs.view(player(2), 0, lgs.test_clock.t, lambda pid: 0)
    assert view["flags"] == P.LGF_STARTED and view["my_team"] == 5 and view["state"] is not None
    assert lgs.view(player(2), view["version"], lgs.test_clock.t, lambda pid: 0)["state"] is None, "état déjà connu"


def started(lgs):
    create(lgs)
    cmd(lgs, player(2), "B", P.LG_JOIN, code="TEST", animal=5, clothes=0)
    cmd(lgs, player(1), "A", P.LG_START)
    return lgs.by_code["TEST"]


def test_result_against_ai(lgs):
    lg = started(lgs)
    key = lg.league.next_key(0)
    sides = lg.league.sides(key)
    if 5 in sides:  # premier match entre les deux joueurs : il passe par un salon
        assert cmd(lgs, player(1), "A", P.LG_RESULT, key=key, goals_host=1, goals_guest=0) == P.LGE_REFUSED
        return
    version = lg.version
    assert cmd(lgs, player(1), "A", P.LG_RESULT, key=key, goals_host=40, goals_guest=0) == P.LGE_NONE
    f = lg.league
    assert f.f_played[key] and f.f_gh[key] == 30, "score borné à 30"
    assert lg.version > version
    assert cmd(lgs, player(1), "A", P.LG_RESULT, key=key, goals_host=1, goals_guest=0) == P.LGE_NONE, "redit : sans erreur"
    assert cmd(lgs, player(1), "A", P.LG_RESULT, key=9999, goals_host=1, goals_guest=0) == P.LGE_REFUSED


def test_play_against_ai_is_spared_by_deadline(lgs):
    lg = started(lgs)
    key = lg.league.next_key(0)
    if 5 in lg.league.sides(key):
        pytest.skip("tirage : le premier match d'Alice est contre Bob")
    step = lg.step
    assert cmd(lgs, player(1), "A", P.LG_PLAY, key=key) == P.LGE_NONE and key in lg.playing
    lgs.test_clock.t += 11
    lgs.tick(lgs.test_clock.t)
    assert not lg.league.f_played[key], "match d'Alice épargné tant qu'elle joue (grace)"
    lgs.test_clock.t += 20
    lgs.tick(lgs.test_clock.t)
    assert lg.league.f_played[key] and lg.step != step, "au-delà de grace : simulé"


def test_pairing_between_two_players(lgs):
    lg = started(lgs)
    for _ in range(40):
        key_a, key_b = lg.league.next_key(0), lg.league.next_key(5)
        if key_a is not None and key_a == key_b:
            break
        cmd(lgs, player(1), "A", P.LG_SKIP)
    else:
        pytest.skip("Alice et Bob ne se rencontrent pas avant la fin")
    now = lgs.test_clock.t
    cmd(lgs, player(1), "A", P.LG_PLAY, key=key_a)
    assert lgs.pairing(1, now) is None, "Bob n'attend pas encore"
    view = lgs.view(player(2), 0, now, lambda pid: 0)
    assert view["members"][0]["flags"] & P.LGM_WAITING, "Bob voit qu'Alice l'attend"
    cmd(lgs, player(2), "B", P.LG_PLAY, key=key_a)
    pair = lgs.pairing(2, now)
    assert pair is not None and pair[0] is lg and pair[1] == key_a
    assert {pair[2], pair[3]} == {1, 2}
    assert lgs.pairing(2, now + LS.WANT_FRESH + 1) is None, "demande trop vieille"
    assert lgs.match_result(lg.id, key_a, 2, 1) is True
    assert lgs.match_result(lg.id, key_a, 2, 1) is False, "déjà joué"
    assert lgs.match_result(999, key_a, 2, 1) is False


def test_skip_only_by_owner(lgs):
    lg = started(lgs)
    step = lg.step
    assert cmd(lgs, player(2), "B", P.LG_SKIP) == P.LGE_NOT_OWNER and lg.step == step
    assert cmd(lgs, player(1), "A", P.LG_SKIP) == P.LGE_NONE and lg.step != step


def test_leave_started_league_gives_team_to_ai(lgs):
    lg = started(lgs)
    cmd(lgs, player(2), "B", P.LG_LEAVE)
    assert lg.members[1].left and 5 not in lg.league.humans and 2 not in lgs.by_player
    cmd(lgs, player(1), "A", P.LG_LEAVE)
    assert lgs.by_code == {}, "plus personne : la ligue ferme"


def test_finished_league_kept_then_closed(lgs):
    lg = started(lgs)
    while lg.league.phase != L.PHASE_OVER:
        cmd(lgs, player(1), "A", P.LG_SKIP)
    view = lgs.view(player(1), 0, lgs.test_clock.t, lambda pid: 0)
    assert view["flags"] & P.LGF_OVER and view["deadline"] == -1
    lgs.tick(lgs.test_clock.t + lgs.keep_over - 1)
    assert "TEST" in lgs.by_code
    lgs.tick(lgs.test_clock.t + lgs.keep_over + 1)
    assert lgs.by_code == {}


def test_save_round_trip(lgs):
    import json
    lg = started(lgs)
    cmd(lgs, player(1), "A", P.LG_SKIP)
    back = LS.OnlineLeague.from_dict(json.loads(json.dumps(lg.to_dict())))
    assert back.code == lg.code and back.owner == lg.owner and back.version == lg.version
    assert [(m.player_id, m.animal) for m in back.members] == [(m.player_id, m.animal) for m in lg.members]
    assert back.league.save(0) == lg.league.save(0)


def test_key_name(lgs):
    lg = started(lgs)
    key = lg.league.next_key(0)
    assert LS.Leagues.key_name(lg, key).startswith("journée 1 :")
