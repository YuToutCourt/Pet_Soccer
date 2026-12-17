"""server.py sans réseau : limite de débit par adresse IP, adresse de la base dans le journal, et la boucle du
serveur (Server.handle) pilotée avec une fausse socket, sans base (Lobby sans store)."""
import random
import struct

import pytest

import game_files
import protocol as P
import rooms
import server
from helpers import CRCS, MOD_VERSION


def test_rate_limit_burst_then_rate():
    rl = server.RateLimit(rate=2.0, burst=4)
    assert [rl.allow("1.2.3.4", 0.0) for _ in range(6)] == [True] * 4 + [False] * 2
    assert rl.allow("1.2.3.4", 0.5) is True, "un jeton de plus en 0,5 s à 2 par seconde"
    assert rl.allow("1.2.3.4", 0.5) is False
    assert rl.allow("5.6.7.8", 0.5) is True, "une autre adresse a son propre seau"


def test_rate_limit_disabled():
    rl = server.RateLimit(rate=0, burst=0)
    assert all(rl.allow("1.2.3.4", 0.0) for _ in range(1000))


@pytest.mark.parametrize("url, shown", [
    ("postgresql://pet-soccer:secret@127.0.0.1:5432/base", "postgresql://pet-soccer:***@127.0.0.1:5432/base"),
    ("postgresql://pet-soccer@postgres:5432/base", "postgresql://pet-soccer@postgres:5432/base"),
    ("postgresql://u:p@ss@h/b", "postgresql://u:***@h/b"),
    ("dbname=test", "dbname=test"),
])
def test_hide_password(url, shown):
    assert server.hide_password(url) == shown


class FakeSocket:
    def __init__(self):
        self.sent = []

    def sendto(self, data, addr):
        self.sent.append((data, addr))


def make_server(**options):
    sock = FakeSocket()
    lobby = rooms.Lobby(rng=random.Random(1))
    srv = server.Server(sock, lobby, ip_rate=0, ip_hello=0, files=game_files.Checker.load(), **options)
    return srv, sock


def replies(sock, ptype):
    return [d for d, _ in sock.sent if P.read_head(d) == ptype]


def hello(srv, sock, client_id, addr, name="Alice", proto=P.LOBBY_PROTO, crcs=CRCS, now=0.0):
    data = P.make_hello(client_id, 1, name, MOD_VERSION, "", proto=proto, crcs=crcs)
    srv.handle(data, addr, now)
    srv.flush(now)
    return [P.read_info(d) if d[P.HEAD_SIZE + 4] == P.STATUS_OK else d for d in replies(sock, P.PKT_INFO)][-1]


def test_hello_without_account_then_room():
    srv, sock = make_server()
    info = hello(srv, sock, 1, ("82.1.1.1", 4000))
    assert info["status"] == P.STATUS_OK and info["secret"] != 0 and info["my_name"] == ""
    secret = info["secret"]
    srv.handle(P.make_lobby(P.PKT_CREATE, 1, 2, secret=secret), ("82.1.1.1", 4000), 0.1)
    srv.flush(0.1)
    info = P.read_info(replies(sock, P.PKT_INFO)[-1])
    assert len(info["code"]) == 4 and info["role"] == P.ROLE_HOST


def test_bad_version_and_modified_files():
    srv, sock = make_server()
    data = hello(srv, sock, 1, ("82.1.1.1", 4000), proto=P.LOBBY_PROTO + 1)
    assert data[P.HEAD_SIZE + 4] == P.STATUS_BAD_PROTO
    crcs = list(CRCS)
    crcs[0] ^= 1
    data = hello(srv, sock, 2, ("82.1.1.1", 4001), crcs=crcs)
    assert data[P.HEAD_SIZE + 4] == P.STATUS_MODIFIED and struct.unpack_from(">I", data, P.HEAD_SIZE + 5)[0] == 1


def test_short_or_foreign_packets_are_ignored():
    srv, sock = make_server()
    for junk in (b"", b"PSN1", b"x" * 300, P.make_hello(1, 1, "A", MOD_VERSION, crcs=CRCS)[:40],
                 struct.pack(">IB", P.MAGIC, 99) + bytes(200)):
        try:
            srv.handle(junk, ("82.1.1.1", 4000), 0.0)
        except (ValueError, IndexError, struct.error):
            pass  # paquet illisible : Server.run l'écarte de la même façon
    srv.flush(0.0)
    assert sock.sent == []


def test_unknown_game_must_say_hello():
    srv, sock = make_server()
    srv.handle(P.make_lobby(P.PKT_CREATE, 5, 1, secret=1234), ("82.1.1.1", 4000), 0.0)
    srv.flush(0.0)
    data = replies(sock, P.PKT_INFO)[-1]
    assert data[P.HEAD_SIZE + 4] == P.STATUS_UNKNOWN and len(data) <= P.LOBBY_MIN_SIZE


def test_relay_between_room_members():
    srv, sock = make_server()
    a, b = ("82.1.1.1", 4000), ("91.2.2.2", 5000)
    sa = hello(srv, sock, 1, a)["secret"]
    sb = hello(srv, sock, 2, b, name="Bob")["secret"]
    srv.handle(P.make_lobby(P.PKT_CREATE, 1, 2, secret=sa), a, 0.1)
    srv.flush(0.1)
    code = P.read_info(replies(sock, P.PKT_INFO)[-1])["code"]
    srv.handle(P.make_lobby(P.PKT_JOIN, 2, 2, P.put_string(code), secret=sb), b, 0.2)
    sock.sent.clear()
    snap = struct.pack(">IB", P.MAGIC, P.PKT_SNAP) + b"etat"
    srv.handle(snap, a, 0.3)
    srv.flush(0.3)
    assert (snap, b) in sock.sent
