"""protocol.py : écriture et lecture des paquets entre le jeu et le serveur, sans réseau."""
import struct

import pytest

import protocol as P
import store
from helpers import TACTIC_A, check, team_stats


def test_parse():
    """Lecture des paquets et des tactiques, sans serveur."""
    st = P.read_state(P.make_state(True, True, 13, 2, TACTIC_A, level=17, half=300, match_id=123456, teams=(13, 2, 4, 1)))
    check("PKT_STATE relu", st == dict(ready=True, host=True, animal=13, clothes=2, tactic=TACTIC_A, level=17, half=300,
                                        match_id=123456, teams=(13, 2, 4, 1)))
    try:
        P.read_state(P.make_state(tactic="ABC")[:-2])
        check("PKT_STATE tronqué refusé", False)
    except ValueError:
        check("PKT_STATE tronqué refusé", True)
    t = store.parse_tactic(TACTIC_A)
    check("tactique découpée", t["scheme"] == "BETON" and len(t["roles"]) == 6 and t["layouts"]["play"][2] == [0.2, 0.78]
          and t["layouts"]["throw"] is None)
    check("tactique d'origine : pas de rôles", store.parse_tactic("ORIGINE") == dict(
        scheme="ORIGINE", roles=None, layouts=dict(play=None, kickoff=None, throw=None, goalkick=None)))
    check("tactique vide : rien", store.parse_tactic("") is None)
    teams = [team_stats(5, 2), team_stats(1, 0)]
    body = P.make_match_stats(77, teams, True)
    data = P.make_lobby(P.PKT_MATCH_STATS, 1, 1, body)
    s = P.read_match_stats(data)
    check("PKT_MATCH_STATS relu (%d octets)" % len(data),
          s["match_id"] == 77 and s["golden_goal"] and s["teams"][0]["shots"] == 5 and len(s["teams"][0]["goals"]) == 2
          and s["teams"][1]["players"][6]["distance"] == 906 and s["teams"][1]["heatmap"] == teams[1]["heatmap"]
          and abs(s["teams"][0]["shot_events"][0]["depth"] - 0.8) < 0.01 and len(data) < 1400)
    check("PKT_MATCH_STATS : têtes relues (but, tir) sans changer l'issue",
          s["teams"][0]["goals"][0]["head"] and not s["teams"][0]["goals"][1]["head"]
          and s["teams"][0]["shot_events"][0]["head"] and s["teams"][0]["shot_events"][0]["result"] == "goal"
          and not s["teams"][0]["shot_events"][1]["head"] and s["teams"][0]["shot_events"][1]["result"] == "saved")
    try:
        P.read_match_stats(data[:-10])
        check("PKT_MATCH_STATS tronqué refusé", False)
    except (ValueError, struct.error):
        check("PKT_MATCH_STATS tronqué refusé", True)
    teams = [team_stats(5, 2, origin=True), team_stats(1, 0)]
    live = P.read_match_live(P.make_lobby(P.PKT_MATCH_LIVE, 1, 1, P.make_match_live(78, teams, 47, 1)))
    check("PKT_MATCH_LIVE relu : statistiques, minute, mi-temps, rôles du jeu d'origine",
          live["match_id"] == 78 and live["minute"] == 47 and live["half"] == 1
          and [p["slot"] for p in live["teams"][0]["players"]] == [-1, 0, 1, 2, 3, 4, 5]
          and [p["origin_role"] for p in live["teams"][0]["players"]][1:] == ["ORIGINE_DEF"] * 3 + ["ORIGINE_ATT"] * 3)


# ------------------------------------------------------------------ briques : chaînes, adresses, en-têtes

def test_string_round_trip_and_latin1():
    data = P.put_string("Chloé")
    assert data[0] == 5 and P.get_string(data, 0) == ("Chloé", 6)


def test_string_is_cut_at_255_bytes():
    data = P.put_string("x" * 400)
    assert data[0] == 255 and len(data) == 256


def test_string_outside_latin1_is_replaced():
    assert P.get_string(P.put_string("a😀b"), 0)[0] == "a?b"


@pytest.mark.parametrize("data", [b"", b"\x05abc", b"\x01"])
def test_truncated_string_is_refused(data):
    with pytest.raises(ValueError):
        P.get_string(data, 0)


def test_read_head():
    assert P.read_head(struct.pack(">IB", P.MAGIC, P.PKT_HELLO)) == P.PKT_HELLO
    assert P.read_head(struct.pack(">IB", 0x12345678, P.PKT_HELLO)) is None
    assert P.read_head(b"PSN") is None


def test_lobby_head_and_secret():
    data = P.make_lobby(P.PKT_CREATE, 42, 7, b"", secret=0xDEADBEEF)
    assert len(data) == P.LOBBY_MIN_SIZE
    assert P.read_lobby_head(data) == (42, 7)
    assert P.read_secret(data) == 0xDEADBEEF
    with pytest.raises(ValueError):
        P.read_lobby_head(data[:8])
    with pytest.raises(ValueError):
        P.read_secret(data[:P.LOBBY_HEAD_SIZE - 1])


def test_pad_never_shortens():
    assert len(P.pad(b"abc")) == P.LOBBY_MIN_SIZE
    long = bytes(P.LOBBY_MIN_SIZE + 10)
    assert P.pad(long) == long


def test_addr_round_trip():
    data = P.put_addr(("192.168.1.20", 4321))
    assert len(data) == 6 and P.get_addr(data, 0) == (("192.168.1.20", 4321), 6)


@pytest.mark.parametrize("addr", [("pas une adresse", 1), ("1.2.3.4", 70000), None])
def test_unreadable_addr_is_zero(addr):
    assert P.put_addr(addr) == bytes(6)


def test_truncated_addr_is_refused():
    with pytest.raises(ValueError):
        P.get_addr(bytes(5), 0)


# ------------------------------------------------------------------ bonjour, Elo solo, refus

def test_hello_round_trip():
    data = P.make_hello(5, 9, "Alice", 13, "jeton" * 4, local=("10.0.0.2", 5000), secret=77, crcs=[1, 2, 0xFFFFFFFF])
    assert P.read_lobby_head(data) == (5, 9)
    assert P.read_hello(data) == (P.LOBBY_PROTO, 77, 13, "Alice", "jeton" * 4, ("10.0.0.2", 5000), [1, 2, 0xFFFFFFFF])


def test_hello_of_other_version_is_read_up_to_its_version():
    data = P.make_hello(5, 9, "Alice", 13, proto=P.LOBBY_PROTO - 1)
    assert P.read_hello(data) == (P.LOBBY_PROTO - 1, 0, 0, "", "", P.NO_ADDR, [])


def test_hello_with_truncated_crcs_is_refused():
    data = P.make_hello(5, 9, "Alice", 13, crcs=[1, 2, 3, 4])
    # coupe la liste d'empreintes (le bourrage ne la complète pas : on retire le bourrage)
    end = len(data.rstrip(b"\0"))
    with pytest.raises(ValueError):
        P.read_hello(data[:end - 4])


def test_solo_round_trip():
    data = P.make_solo("t" * 20, (1032, 25, 14, 3, 8, 1100))
    assert len(data) >= P.SOLO_MIN_SIZE
    assert P.read_solo(data) == (P.SOLO_VERSION, "t" * 20, (1032, 25, 14, 3, 8, 1100))
    with pytest.raises((ValueError, struct.error)):
        P.read_solo(data[:30])


def test_modified_refusal_is_small():
    data = P.make_modified(12, 0b101)
    assert P.read_head(data) == P.PKT_INFO
    assert struct.unpack_from(">iBI", data, P.HEAD_SIZE) == (12, P.STATUS_MODIFIED, 0b101)
    assert len(data) < P.LOBBY_MIN_SIZE


# ------------------------------------------------------------------ salon : état, match, spectateurs

def test_join_and_spectate_bodies():
    assert P.read_join(P.make_lobby(P.PKT_JOIN, 1, 1, P.put_string("ABCD"))) == "ABCD"
    assert P.read_spectate(P.make_lobby(P.PKT_SPECTATE, 1, 1, P.make_spectate("WXYZ", 17))) == ("WXYZ", 17)


def test_match_body():
    data = P.make_lobby(P.PKT_MATCH, 1, 1, P.make_match(501, P.MATCH_FINISHED, 2, 1, P.MATCH_LINKED))
    assert P.read_match(data) == (501, P.MATCH_FINISHED, 2, 1, P.MATCH_LINKED)


def test_state_defaults():
    st = P.read_state(P.make_state())
    assert st == dict(ready=False, host=False, animal=0, clothes=0, tactic="", level=0, half=0, match_id=0,
                      teams=(0, 0, 0, 0))


def test_state_too_short():
    with pytest.raises(ValueError):
        P.read_state(b"\x01\x02")


def test_info_round_trip_full():
    data = P.make_info(33, P.STATUS_OK, "ABCD", P.ROLE_HOST, 2, "Bob#a1b2", P.JOIN_OK, P.INFO_RANKED | P.INFO_LEAGUE,
                       elo=1234, games=56, peer_elo=987, online=12, result=(501, P.RESULT_RATED, P.HOW_PLAYED, -16),
                       key=99, peer_addr=("82.1.2.3", 4000), peer_local=("192.168.0.2", 5000), queue_range=250,
                       secret=0xCAFEBABE, spectators=3, spectator_joins=260, peer2_name="", rules_rev=4321,
                       my_name="Alice#ffff", countdown=42, notice=(7, P.NOTICE_DODGED, -10, 2))
    info = P.read_info(data)
    assert info["seq"] == 33 and info["status"] == P.STATUS_OK and info["code"] == "ABCD"
    assert info["role"] == P.ROLE_HOST and info["members"] == 2 and info["peer_name"] == "Bob#a1b2"
    assert info["ranked"] and info["league"] and not info["queued"]
    assert (info["elo"], info["games"], info["peer_elo"], info["online"]) == (1234, 56, 987, 12)
    assert info["result"] == dict(match=501, outcome=P.RESULT_RATED, how=P.HOW_PLAYED, delta=-16)
    assert info["key"] == 99 and info["peer_addr"] == ("82.1.2.3", 4000) and info["peer_local"] == ("192.168.0.2", 5000)
    assert info["queue_range"] == 250 and info["secret"] == 0xCAFEBABE
    assert info["spectators"] == 3 and info["spectator_joins"] == 260 & 0xFF
    assert info["rules_rev"] == 4321 and info["my_name"] == "Alice#ffff"
    assert info["countdown"] == 42 and info["notice"] == (7, P.NOTICE_DODGED, -10, 2)


def test_info_clamps_out_of_range_values():
    info = P.read_info(P.make_info(1, P.STATUS_OK, queue_range=10 ** 6, spectators=999, countdown=10 ** 6,
                                   notice=(2 ** 33 + 5, P.NOTICE_PEER_DODGED, -10 ** 6, 999)))
    assert info["queue_range"] == 32767 and info["spectators"] == 255 and info["countdown"] == 32767
    assert info["notice"] == (5, P.NOTICE_PEER_DODGED, -32768, 255)
    assert P.read_info(P.make_info(1, P.STATUS_OK, queue_range=-5, countdown=-9))["countdown"] == -1


@pytest.mark.parametrize("status", [P.STATUS_BAD_PROTO, P.STATUS_UNKNOWN, P.STATUS_BUSY])
def test_refusal_stops_at_status(status):
    data = P.make_info(8, status, "ABCD", peer_name="x" * 100)
    assert len(data) == P.HEAD_SIZE + 5
    assert struct.unpack_from(">iB", data, P.HEAD_SIZE) == (8, status)


def test_ranks_round_trip():
    rows = [(1, "Alice#aaaa", 1500, 10, 2, 1), (2, "Bob#bbbb", 1400, 5, 0, 5)]
    ranks = P.read_ranks(P.make_ranks(2, 40, rows))
    assert ranks["my_rank"] == 2 and ranks["total"] == 40
    assert [tuple(r.values()) for r in ranks["rows"]] == rows


def test_live_list_round_trip_and_limit():
    row = dict(code="ABCD", host="Alice", guest="Bob", host_elo=500, guest_elo=480, host_animal=3, guest_animal=13,
               score_host=300, score_guest=1, spectators=999, league=True)
    rows = P.read_live_list(P.make_live_list([row] * (P.LIVE_ROWS + 3)))
    assert len(rows) == P.LIVE_ROWS
    assert rows[0] == dict(row, score_host=255, spectators=255)


def test_peer_and_rules_packets():
    assert P.make_peer(b"etat") == struct.pack(">IB", P.MAGIC, P.PKT_PEER) + b"etat"
    data = P.make_rules(321, b"corps")
    assert P.read_head(data) == P.PKT_RULES and struct.unpack_from(">H", data, P.HEAD_SIZE)[0] == 321
    assert data.endswith(b"corps")


# ------------------------------------------------------------------ statistiques de match

def test_match_stats_bad_heatmap_grid():
    teams = [team_stats(1, 0), team_stats(1, 0)]
    for size in ((0, 8), (12, 33)):
        body = P.make_match_stats(1, teams, heat_size=size)
        with pytest.raises(ValueError):
            P.read_match_stats(P.make_lobby(P.PKT_MATCH_STATS, 1, 1, body))


def test_match_stats_unknown_shot_result_is_missed():
    teams = [team_stats(1, 0), team_stats(1, 0)]
    body = bytearray(P.make_match_stats(1, teams))
    data = P.make_lobby(P.PKT_MATCH_STATS, 1, 1, bytes(body))
    stats = P.read_match_stats(data)
    assert [s["result"] for s in stats["teams"][0]["shot_events"]] == ["goal", "saved"]
    # issue SHOT_* inconnue (jeu plus récent) : lue comme un tir manqué ; le 1er tir est de la tête (bit SHOT_HEAD, 3.1)
    off = bytes(data).index(bytes([10, 5, round(0.8 * 255), round(0.4 * 255), P.SHOT_GOAL | P.SHOT_HEAD]))
    patched = bytearray(data)
    patched[off + 4] = 9
    assert P.read_match_stats(bytes(patched))["teams"][0]["shot_events"][0]["result"] == "missed"


def test_match_live_without_minute_is_refused():
    teams = [team_stats(1, 0), team_stats(1, 0)]
    body = P.make_match_stats(5, teams)
    data = P.make_lobby(P.PKT_MATCH_LIVE, 1, 1, body)
    # le bourrage de make_lobby fournit des zéros : sans bourrage, la minute manque
    with pytest.raises(ValueError):
        P.read_match_live(data[:P.LOBBY_HEAD_SIZE + len(body)])


# ------------------------------------------------------------------ ligue en ligne

@pytest.mark.parametrize("n", [0, 1, -1, 63, -64, 64, -65, 8191, -8192, 2 ** 31 - 1, -2 ** 31])
def test_zigzag_round_trip(n):
    out = bytearray()
    P.put_zigzag(out, n)
    assert P.get_zigzag(bytes(out), 0) == (n, len(out))


def test_zigzag_sizes():
    for n, size in ((0, 1), (63, 1), (-64, 1), (64, 2), (8191, 2), (8192, 3)):
        out = bytearray()
        P.put_zigzag(out, n)
        assert len(out) == size, n


def test_zigzag_truncated():
    with pytest.raises(ValueError):
        P.get_zigzag(b"\x80\x80", 0)
    with pytest.raises(ValueError):
        P.get_zigzag(b"\xff" * 6, 0)


SETTINGS = dict(qualifiers=8, reset=True, points_win=3, points_draw=1, form=2.5, goals_per_minute=0.2, home_bonus=0.1,
                strength_effect=0.08, delay=1440, half=5)


def test_league_create_round_trip():
    data = P.make_league(3, 4, P.LG_CREATE, known=17, settings=SETTINGS, animal=12, clothes=1, ratings=[91.5, 88.25])
    cmd, known, args = P.read_league(data)
    assert (cmd, known) == (P.LG_CREATE, 17)
    assert args["settings"] == SETTINGS and args["animal"] == 12 and args["clothes"] == 1
    assert args["ratings"] == [91.5, 88.25]


@pytest.mark.parametrize("cmd, kw, expected", [
    (P.LG_JOIN, dict(code="liga", animal=5, clothes=2), dict(code="liga", animal=5, clothes=2)),
    (P.LG_TEAM, dict(animal=7, clothes=1), dict(animal=7, clothes=1)),
    (P.LG_RESULT, dict(key=10003, goals_host=2, goals_guest=1), dict(key=10003, goals_host=2, goals_guest=1)),
    (P.LG_PLAY, dict(key=12), dict(key=12)),
    (P.LG_FORFEIT, dict(animal=4), dict(animal=4)),
    (P.LG_SYNC, {}, {}),
    (P.LG_START, {}, {}),
    (P.LG_LEAVE, {}, {}),
    (P.LG_SKIP, {}, {}),
])
def test_league_commands_round_trip(cmd, kw, expected):
    assert P.read_league(P.make_league(1, 1, cmd, known=3, **kw)) == (cmd, 3, expected)


def test_league_info_without_league():
    info = P.read_league_info(P.make_league_info(9, P.LGE_UNKNOWN))
    assert info == dict(seq=9, error=P.LGE_UNKNOWN, league=None)


def test_league_info_round_trip():
    view = dict(code="LIGA", flags=P.LGF_OWNER | P.LGF_STARTED, version=12, settings=SETTINGS, deadline=3600,
                my_team=3, my_key=10002,
                members=[dict(name="Alice", animal=3, clothes=0, flags=P.LGM_ME | P.LGM_OWNER),
                         dict(name="Bob", animal=5, clothes=1, flags=P.LGM_ONLINE)],
                state=[1, -2, 300, 0, -70000])
    info = P.read_league_info(P.make_league_info(4, P.LGE_NONE, view))
    lg = info["league"]
    assert info["seq"] == 4 and info["error"] == P.LGE_NONE
    assert lg["code"] == "LIGA" and lg["flags"] == P.LGF_OWNER | P.LGF_STARTED and lg["version"] == 12
    assert (lg["qualifiers"], lg["delay"], lg["half"]) == (8, 1440, 5)
    assert (lg["deadline"], lg["my_team"], lg["my_key"]) == (3600, 3, 10002)
    assert lg["members"] == view["members"] and lg["state"] == view["state"]


def test_league_info_state_not_sent_again():
    view = dict(code="LIGA", flags=0, version=1, settings=SETTINGS, deadline=-1, my_team=-1, my_key=-1, members=[],
                state=None)
    assert P.read_league_info(P.make_league_info(1, P.LGE_NONE, view))["league"]["state"] is None
