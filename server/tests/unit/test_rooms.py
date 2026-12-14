"""rooms.py : salons, file d'attente, liaison directe, spectateurs et matchs suivis, sans réseau ni base.

Le Lobby est piloté avec une horloge à la main ; la base est remplacée par FakeStore (ce qu'il enregistre est
vérifié). Le même code est essayé par le réseau dans tests/functional/test_server.py.
"""
import random
import types

import pytest

import protocol as P
import rooms
from helpers import MOD_VERSION, TACTIC_A, check, fake_session, quiet_lobby, team_stats


class FakeStore:
    """Ce que rooms.py demande à store.Store, enregistré en mémoire."""

    def __init__(self):
        self.matches = []
        self.dodges = []
        self.stats = []

    def record_match(self, sides, score, goals, **kw):
        self.matches.append(dict(sides=sides, score=score, goals=goals, **kw))
        rated = kw.get("rated")
        return len(self.matches), ((10, -10) if rated and goals[0] > goals[1] else (-10, 10) if rated else (0, 0))

    def record_dodge(self, player, opponent, room_code=None):
        self.dodges.append((player.id, opponent.id if opponent else None, room_code))
        return -5, len(self.dodges)

    def attach_stats(self, match_id, stats):
        self.stats.append((match_id, stats))


def ranked_pair(lobby, elo_a=1000, elo_b=1000):
    """Deux joueurs réunis par la file d'attente. Renvoie (hôte, invité, salon)."""
    a, b = fake_session(lobby, 1, elo_a, ("82.1.1.1", 4000)), fake_session(lobby, 2, elo_b, ("91.2.2.2", 5000))
    lobby.enqueue(a, 0.0)
    lobby.enqueue(b, 0.0)
    room = a.room
    assert room is not None and room.ranked
    return room.host, room.guest, room


def start_match(lobby, host, guest, match_id, now=1.0):
    lobby.report(host, match_id, P.MATCH_PLAYING, 0, 0, 0, now)
    lobby.report(guest, match_id, P.MATCH_PLAYING, 0, 0, 0, now)
    lobby.match_packet(host, now)
    lobby.match_packet(guest, now)


def test_queue_elo():
    """Lobby seul, avec une horloge à la main : écart accepté 100 Elo, + 10 par seconde d'attente."""
    lobby = quiet_lobby(queue_range=100.0, queue_grow=10.0)
    low, high, far = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1250), fake_session(lobby, 3, 2600)
    lobby.enqueue(low, 0.0)
    lobby.enqueue(high, 0.0)
    check("250 Elo d'écart : pas de partie tout de suite", low.room is None and high.room is None)
    check("l'écart accepté part de 100", lobby.accepted_gap(low, 0.0) == 100)
    lobby.enqueue(low, 14.0)
    check("... ni après 14 s (écart accepté 240)", low.room is None and lobby.accepted_gap(low, 14.0) == 240)
    lobby.enqueue(far, 14.5)
    lobby.enqueue(low, 15.0)
    check("après 15 s l'écart accepté atteint 250 : la partie est créée",
          low.room is not None and low.room is high.room and low.room.ranked and far.room is None)
    near = fake_session(lobby, 4, 2650)
    lobby.enqueue(near, 20.0)
    check("un joueur d'Elo proche est pris tout de suite", near.room is not None and near.room is far.room)

    lobby = quiet_lobby(queue_range=100.0, queue_grow=10.0)
    first, a, b = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1090), fake_session(lobby, 3, 1010)
    lobby.queue = [first, a, b]  # tous dans la file au même instant, avant que le serveur ne cherche
    lobby.pair(0.0)
    check("entre plusieurs adversaires possibles, le plus proche en Elo", first.room is b.room is not None and a.room is None)

    lobby = quiet_lobby(queue_range=100.0, queue_grow=10.0)
    weak, strong = fake_session(lobby, 1, 600), fake_session(lobby, 2, 3000)
    lobby.enqueue(weak, 0.0)
    lobby.enqueue(strong, 229.0)
    check("2400 Elo d'écart : toujours rien après 229 s", weak.room is None)
    lobby.enqueue(strong, 230.0)
    check("... mais l'écart accepté n'a pas de limite : partie créée à 230 s, même si l'autre vient d'arriver",
          weak.room is not None and weak.room is strong.room)

    lobby = quiet_lobby()
    old = fake_session(lobby, 1, 1000, version=MOD_VERSION - 1)
    new = fake_session(lobby, 2, 1000)
    lobby.enqueue(old, 0.0)
    lobby.enqueue(new, 0.0)
    check("deux versions du mod ne sont pas réunies, même à Elo égal", old.room is None and new.room is None)
    lobby.leave(old)
    lobby.enqueue(old, 50.0)
    check("sortir de la file puis y revenir remet l'attente à zéro", lobby.accepted_gap(old, 50.0) == 100)


def test_link_scope():
    """Liaison directe : l'adresse de l'autre n'est donnée que si elle mène quelque part."""
    def linked(addr_a, addr_b, **options):
        lobby = quiet_lobby(**options)
        a, b = fake_session(lobby, 1, 1000, addr_a), fake_session(lobby, 2, 1000, addr_b)
        lobby.create(a)
        lobby.join(b, a.room.code, 0.0)
        return lobby.link(a), lobby.link(b), a, b

    la, lb, a, b = linked(("82.10.20.30", 4000), ("91.5.6.7", 5000))
    check("deux joueurs par Internet : chacun reçoit l'adresse publique de l'autre, pas son adresse locale",
          la == (a.room.key, b.addr, P.NO_ADDR) and lb == (a.room.key, a.addr, P.NO_ADDR) and a.room.key != 0)
    la, lb, a, b = linked(("82.10.20.30", 4000), ("82.10.20.30", 5000))
    check("deux joueurs derrière la même box : l'adresse locale en plus", la == (a.room.key, b.addr, b.local_addr))
    la, lb, a, b = linked(("127.0.0.1", 4000), ("91.5.6.7", 5000))
    check("un joueur sur le PC du serveur, l'autre par Internet : relais seul",
          la == lb == (0, P.NO_ADDR, P.NO_ADDR))
    la, lb, a, b = linked(("192.168.1.10", 4000), ("91.5.6.7", 5000))
    check("un joueur sur le réseau du serveur, l'autre par Internet : relais seul", la == (0, P.NO_ADDR, P.NO_ADDR))
    la, lb, a, b = linked(("192.168.1.10", 4000), ("192.168.1.11", 5000))
    check("deux joueurs sur le réseau du serveur : liaison directe", la == (a.room.key, b.addr, P.NO_ADDR))
    la, lb, a, b = linked(("82.10.20.30", 4000), ("91.5.6.7", 5000), direct=False)
    check("--no-direct : aucune adresse donnée", la == lb == (0, P.NO_ADDR, P.NO_ADDR))


def test_spectator_silence():
    """Lobby seul : un spectateur oublié après un silence libère sa place."""
    lobby = quiet_lobby()
    host, guest, spec = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1000), fake_session(lobby, 3, 1000)
    lobby.enqueue(host, 0.0)
    lobby.enqueue(guest, 0.0)
    room = host.room
    check("salon classé créé par la file", room is not None and room.ranked and guest.room is room)
    check("spectateur entré", lobby.spectate(spec, room.code) == P.JOIN_OK and room.spectators == [spec])
    lobby.drop(spec, "silence")
    check("spectateur oublié : sa place est libre", room.spectators == [] and spec.watching is None)
    spec2 = fake_session(lobby, 4, 1000)
    lobby.spectate(spec2, room.code)
    lobby.leave(host, "quitte")
    check("salon fermé par l'hôte : spectateur libéré", spec2.watching is None and room.code not in lobby.rooms)


# ------------------------------------------------------------------ portée des adresses, codes

@pytest.mark.parametrize("ip, expected", [
    ("127.0.0.1", rooms.SCOPE_LOOPBACK), ("::1", rooms.SCOPE_LOOPBACK),
    ("192.168.1.10", rooms.SCOPE_PRIVATE), ("10.0.0.3", rooms.SCOPE_PRIVATE), ("169.254.3.4", rooms.SCOPE_PRIVATE),
    ("82.10.20.30", rooms.SCOPE_PUBLIC), ("pas une adresse", rooms.SCOPE_PUBLIC),
])
def test_scope(ip, expected):
    assert rooms.scope(ip) == expected


def test_room_codes_avoid_i_and_o():
    lobby = quiet_lobby()
    codes = set()
    for n in range(200):
        room = lobby.create(fake_session(lobby, n + 1, 1000))
        codes.add(room.code)
        assert len(room.code) == rooms.CODE_LENGTH and set(room.code) <= set(rooms.CODE_LETTERS)
    assert not any(c in code for code in codes for c in "IO")
    assert len(codes) == 200


def test_fixed_code_and_max_rooms():
    lobby = quiet_lobby(fixed_code="TEST")
    a, b = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1000)
    assert lobby.create(a).code == "TEST"
    assert lobby.create(b) is None, "un seul salon avec un code imposé"
    lobby = quiet_lobby(max_rooms=1)
    lobby.create(fake_session(lobby, 1, 1000))
    assert lobby.create(fake_session(lobby, 2, 1000)) is None


def test_create_twice_returns_same_room():
    lobby = quiet_lobby()
    a = fake_session(lobby, 1, 1000)
    assert lobby.create(a) is lobby.create(a)


def test_join_rules():
    lobby = quiet_lobby(stale=5.0)
    host, guest, third = (fake_session(lobby, n, 1000) for n in (1, 2, 3))
    old = fake_session(lobby, 4, 1000, version=MOD_VERSION - 1)
    code = lobby.create(host).code
    assert lobby.join(guest, "ZZZZ" if code != "ZZZZ" else "YYYY", 0.0) == P.JOIN_UNKNOWN
    assert lobby.join(old, code, 0.0) == P.JOIN_VERSION
    assert lobby.join(guest, code.lower(), 0.0) == P.JOIN_OK
    assert lobby.join(guest, code, 0.0) == P.JOIN_OK, "demande répétée"
    guest.last_seen = 0.0
    assert lobby.join(third, code, 1.0) == P.JOIN_FULL
    assert lobby.join(third, code, 6.0) == P.JOIN_OK, "invité muet depuis 5 s : remplacé"
    assert guest.room is None and lobby.rooms[code].guest is third


def test_cannot_join_ranked_room_with_its_code():
    lobby = quiet_lobby()
    _, _, room = ranked_pair(lobby)
    assert lobby.join(fake_session(lobby, 9, 1000), room.code, 0.0) == P.JOIN_UNKNOWN


def test_leave_closes_room_for_both():
    lobby = quiet_lobby()
    host, guest = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1000)
    code = lobby.create(host).code
    lobby.join(guest, code, 0.0)
    lobby.leave(guest)
    assert host.room is None and guest.room is None and code not in lobby.rooms


def test_status_counts():
    lobby = quiet_lobby()
    host, guest, room = ranked_pair(lobby)
    fake_session(lobby, 3, 1000)
    assert lobby.status() == (3, 0, 1, 0)
    start_match(lobby, host, guest, 7)
    assert lobby.status() == (3, 0, 1, 1)


# ------------------------------------------------------------------ connexions : secret, adresse, silence, limites

def test_hello_gives_secret_and_counts_ip():
    lobby = quiet_lobby()
    a = fake_session(lobby, 1, 1000, ("82.1.1.1", 4000))
    b = fake_session(lobby, 2, 1000, ("82.1.1.1", 4001))
    assert a.secret != 0 and b.secret != 0 and a.secret != b.secret
    assert lobby.per_ip == {"82.1.1.1": 2}
    secret = a.secret
    lobby.hello(1, ("82.1.1.1", 4000), "j1", MOD_VERSION, 1.0, a.player)
    assert a.secret == secret, "même adresse : même secret"
    lobby.hello(1, ("90.9.9.9", 4000), "j1", MOD_VERSION, 2.0, a.player)
    assert a.secret != secret and lobby.per_ip == {"82.1.1.1": 1, "90.9.9.9": 1}


def test_refuse_busy_and_same_port():
    lobby = quiet_lobby(ip_sessions=2, takeover_after=3.0)
    fake_session(lobby, 1, 1000, ("82.1.1.1", 4000))
    assert lobby.refuse(("82.1.1.1", 4000), 1.0) is True, "un autre jeu parle encore depuis ce port"
    assert lobby.refuse(("82.1.1.1", 4000), 10.0) is None
    fake_session(lobby, 2, 1000, ("82.1.1.1", 4001))
    assert lobby.refuse(("82.1.1.1", 4002), 10.0) == P.STATUS_BUSY
    assert lobby.refuse(("83.1.1.1", 4002), 10.0) is None
    lobby = quiet_lobby(max_sessions=1)
    fake_session(lobby, 1, 1000)
    assert lobby.refuse(("83.1.1.1", 1), 0.0) == P.STATUS_BUSY


def test_expire_forgets_silent_games_and_stale_queue():
    lobby = rooms.Lobby(timeout=30.0, queue_stale=3.0, rng=random.Random(1))
    a, b = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 3000)
    lobby.enqueue(a, 0.0)
    lobby.enqueue(b, 0.0)
    a.last_seen = b.last_seen = 0.0
    lobby.expire(4.0)
    assert lobby.queue == [], "plus de demande depuis 3 s : sorti de la file"
    lobby.expire(31.0)
    assert lobby.sessions == {} and lobby.per_ip == {} and lobby.by_player == {}


def test_takeover_moves_room_to_relaunched_game():
    lobby = quiet_lobby(takeover_after=3.0)
    host, guest, room = ranked_pair(lobby)
    player = guest.player
    guest.last_seen = 0.0
    new = lobby.hello(50, ("91.2.2.2", 6000), "j2", MOD_VERSION, 10.0, player)
    assert room.guest is new and new.room is room and 2 not in lobby.sessions


# ------------------------------------------------------------------ parties classées

def test_ranked_finished_same_score_is_settled():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, room = ranked_pair(lobby)
    host.state = guest.state = None
    lobby.set_state(host, P.read_state(P.make_state(True, True, 7, 0, TACTIC_A, level=3, half=120, match_id=11,
                                                    teams=(7, 0, 12, 1))))
    start_match(lobby, host, guest, 11)
    lobby.report(host, 11, P.MATCH_FINISHED, 2, 1, 0, 2.0)
    assert store.matches == [], "un seul jeu annonce la fin"
    lobby.report(guest, 11, P.MATCH_FINISHED, 2, 1, 0, 2.0)
    m = store.matches[0]
    assert m["kind"] == "ranked" and m["rated"] and m["score"] == (2, 1) and m["goals"] == (2, 1)
    assert m["stadium"] == 3 and m["half_seconds"] == 120 and m["forfeit_side"] is None
    assert [s["animal"] for s in m["sides"]] == [7, 12] and m["sides"][0]["tactic"] == TACTIC_A
    assert host.result == (11, P.RESULT_RATED, P.HOW_PLAYED, 10) and guest.result[3] == -10
    lobby.report(guest, 11, P.MATCH_FINISHED, 2, 1, 0, 3.0)
    assert len(store.matches) == 1, "le même match n'est pas recompté"


def test_ranked_different_scores_is_void():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, _ = ranked_pair(lobby)
    start_match(lobby, host, guest, 12)
    lobby.report(host, 12, P.MATCH_FINISHED, 3, 0, 0, 2.0)
    lobby.report(guest, 12, P.MATCH_FINISHED, 0, 3, 0, 2.0)
    assert store.matches == [] and host.result == (12, P.RESULT_VOID, 0, 0)


def test_forfeit_keeps_at_least_the_deficit():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, _ = ranked_pair(lobby)
    start_match(lobby, host, guest, 13)
    lobby.report(guest, 13, P.MATCH_PLAYING, 3, 0, 0, 2.0)
    lobby.report(guest, 13, P.MATCH_ABANDON, 3, 0, 0, 2.0)
    m = store.matches[0]
    assert m["forfeit_side"] == 1 and m["goals"] == (3, 0), "l'invité forfait mené 3-0 perd de 3 buts"
    assert guest.result[2] == P.HOW_MY_FORFEIT and host.result[2] == P.HOW_PEER_FORFEIT


def test_abandon_before_kickoff_is_void():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, _ = ranked_pair(lobby)
    lobby.report(host, 14, P.MATCH_PLAYING, 0, 0, 0, 1.0)
    lobby.report(guest, 14, P.MATCH_PLAYING, 0, 0, 0, 1.0)
    lobby.report(host, 14, P.MATCH_ABANDON, 0, 0, 0, 1.0)
    assert store.matches == [] and host.result[1] == P.RESULT_VOID


def test_peer_lost_claim_then_void_or_forfeit():
    store = FakeStore()
    lobby = quiet_lobby(store=store, lost_after=4.0, claim_wait=6.0)
    host, guest, _ = ranked_pair(lobby)
    start_match(lobby, host, guest, 15, now=1.0)
    lobby.match_packet(guest, 2.0)
    lobby.report(host, 15, P.MATCH_PEER_LOST, 0, 0, 0, 3.0)
    assert host.result[0] != 15, "l'autre joue encore : rien n'est décidé"
    lobby.match_packet(guest, 9.0)
    lobby.report(host, 15, P.MATCH_PEER_LOST, 0, 0, 0, 9.5)
    assert host.result == (15, P.RESULT_VOID, 0, 0), "pas confirmé dans le délai : annulé"
    start_match(lobby, host, guest, 16, now=20.0)
    lobby.report(host, 16, P.MATCH_PEER_LOST, 1, 0, 0, 25.0)
    assert store.matches[-1]["forfeit_side"] == 1, "muet depuis 5 s : forfait"


def test_dodge_before_first_match():
    store = FakeStore()
    lobby = quiet_lobby(store=store, ranked_wait=90.0)
    host, guest, room = ranked_pair(lobby)
    assert lobby.countdown(room) == 90
    lobby.now = 30.4
    assert lobby.countdown(room) == 60
    lobby.leave(guest)
    assert store.dodges == [(guest.player.id, host.player.id, room.code)]
    assert guest.notice[1:] == (P.NOTICE_DODGED, -5, 1) and host.notice[1] == P.NOTICE_PEER_DODGED
    assert lobby.countdown(None) == P.NO_COUNTDOWN


def test_stalled_room_punishes_who_was_not_ready():
    store = FakeStore()
    lobby = quiet_lobby(store=store, ranked_wait=3.0, ranked_grace=1.5)
    host, guest, room = ranked_pair(lobby)
    lobby.set_state(host, P.read_state(P.make_state(ready=True)))
    lobby.set_state(guest, P.read_state(P.make_state(ready=False)))
    lobby.expire(4.0)
    assert room.code in lobby.rooms, "délai de grâce pas encore passé"
    lobby.expire(5.0)
    assert room.code not in lobby.rooms and [d[0] for d in store.dodges] == [guest.player.id]


def test_private_room_is_recorded_without_elo():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1000)
    lobby.join(guest, lobby.create(host).code, 0.0)
    start_match(lobby, host, guest, 21)
    lobby.report(host, 21, P.MATCH_FINISHED, 1, 1, 0, 2.0)
    lobby.report(guest, 21, P.MATCH_FINISHED, 1, 1, 0, 2.0)
    assert store.matches[0]["kind"] == "private" and not store.matches[0]["rated"]
    assert host.result == (21, P.RESULT_VOID, P.HOW_PLAYED, 0)


# ------------------------------------------------------------------ statistiques et direct

def test_stats_before_end_are_kept_for_the_match():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, _ = ranked_pair(lobby)
    start_match(lobby, host, guest, 31)
    stats = dict(match_id=31, golden_goal=False, heat_size=(12, 8), teams=[team_stats(3, 1), team_stats(2, 0)])
    lobby.match_stats(guest, dict(stats))  # l'invité ne simule pas : ignoré
    lobby.match_stats(host, stats)
    lobby.report(host, 31, P.MATCH_FINISHED, 1, 0, 0, 2.0)
    lobby.report(guest, 31, P.MATCH_FINISHED, 1, 0, 0, 2.0)
    assert store.matches[0]["stats"] is stats


def test_stats_after_end_are_attached():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, _ = ranked_pair(lobby)
    start_match(lobby, host, guest, 32)
    lobby.report(host, 32, P.MATCH_FINISHED, 0, 0, 0, 2.0)
    lobby.report(guest, 32, P.MATCH_FINISHED, 0, 0, 0, 2.0)
    stats = dict(match_id=32, golden_goal=False, heat_size=(12, 8), teams=[team_stats(1, 0), team_stats(1, 0)])
    lobby.match_stats(host, stats)
    assert store.stats == [(1, stats)]


def test_live_stats_replace_missing_stats_after_wait():
    store = FakeStore()
    lobby = quiet_lobby(store=store)
    host, guest, _ = ranked_pair(lobby)
    start_match(lobby, host, guest, 33)
    live = dict(match_id=33, golden_goal=False, heat_size=(12, 8), teams=[team_stats(6, 2), team_stats(1, 0)],
                minute=47, half=1)
    lobby.match_live(guest, live)
    assert lobby.rooms[host.room.code].live_stats is None, "le direct ne vient que de l'hôte"
    lobby.match_live(host, live)
    lobby.report(host, 33, P.MATCH_PLAYING, 2, 0, 0, 3.0)
    lobby.now = 3.0
    lobby.leave(guest)
    assert store.matches[0]["forfeit_side"] == 1 and store.stats == []
    lobby.expire(3.0 + rooms.STATS_WAIT + 0.1)
    assert store.stats == [(1, live)]


def test_live_rows_and_watchable_list():
    lobby = quiet_lobby()
    lobby.clock = lambda: 1000.0
    host, guest, room = ranked_pair(lobby, 1200, 1100)
    assert lobby.live_matches() == [] and lobby.live_rows() == []
    lobby.set_state(host, P.read_state(P.make_state(host=True, animal=7, level=2, half=90, match_id=41,
                                                    teams=(7, 0, 12, 1))))
    start_match(lobby, host, guest, 41)
    lobby.report(host, 41, P.MATCH_PLAYING, 1, 0, 0, 2.0)
    rows = lobby.live_matches()
    assert len(rows) == 1 and rows[0]["code"] == room.code and (rows[0]["host_animal"], rows[0]["guest_animal"]) == (7, 12)
    assert (rows[0]["score_host"], rows[0]["score_guest"]) == (1, 0) and not rows[0]["league"]
    live = lobby.live_rows()
    assert live[0]["key"] == "%s-41" % room.code and live[0]["kind"] == "ranked" and not live[0]["ended"]
    assert live[0]["stadium"] == 2 and live[0]["half_seconds"] == 90
    lobby.report(host, 41, P.MATCH_FINISHED, 1, 0, 0, 3.0)
    lobby.report(guest, 41, P.MATCH_FINISHED, 1, 0, 0, 3.0)
    ended = lobby.live_rows()
    assert len(ended) == 1 and ended[0]["ended"] and ended[0]["outcome"] == "played"
    lobby.clock = lambda: 1000.0 + rooms.ENDED_KEEP + 1
    assert lobby.live_rows() == [], "le direct d'un match fini disparaît après ENDED_KEEP s"


def test_private_rooms_are_not_watchable():
    lobby = quiet_lobby()
    host, guest = fake_session(lobby, 1, 1000), fake_session(lobby, 2, 1000)
    code = lobby.create(host).code
    lobby.join(guest, code, 0.0)
    start_match(lobby, host, guest, 1)
    assert lobby.live_matches() == []
    assert lobby.spectate(fake_session(lobby, 3, 1000), code) == P.JOIN_UNKNOWN


def test_session_shown_name():
    lobby = quiet_lobby()
    s = lobby.hello(1, ("1.2.3.4", 5), "Sans compte", MOD_VERSION, 0.0)
    assert s.shown_name == "Sans compte"
    s.player = types.SimpleNamespace(display="yu#abcd")
    assert s.shown_name == "yu#abcd"
