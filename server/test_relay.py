"""Test du relais d'appoint (relay.py), sans le jeu ni la base.

    python server\\test_relay.py

D'abord la logique seule (Relay, horloge simulée), puis relay.py lancé pour de vrai sur un port libre, avec deux
fausses sockets de jeu. Affiche « OK » pour chaque point vérifié et sort avec le code 1 au premier échec.
"""
import os
import socket
import struct
import subprocess
import sys
import time

import protocol as P
import relay as R

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = ("1.1.1.1", 1000)
GUEST = ("2.2.2.2", 2000)
STRANGER = ("3.3.3.3", 3000)


def check(what, ok):
    if not ok:
        print("ECHEC :", what)
        sys.exit(1)
    print("OK", what)


def hello(key, match, role, flags=0):
    return struct.pack(R.RELAY_FMT, P.MAGIC, P.PKT_RELAY, key, match, role, flags)


def packet(ptype, body=b"x" * 20):
    return struct.pack(">IB", P.MAGIC, ptype) + body


class Wire:
    def __init__(self):
        self.out = []
        self.lines = []

    def send(self, data, addr):
        self.out.append((data, addr))

    def log(self, text):
        self.lines.append(text)

    def take(self):
        out, self.out = self.out, []
        return out


def peer_flag(data):
    return struct.unpack(R.RELAY_FMT, data)[5] & P.RELAY_PEER


def test_logic():
    w = Wire()
    r = R.Relay(w.send, w.log)
    now = 100.0

    r.handle(hello(7, 42, P.RELAY_HOST), HOST, now)
    out = w.take()
    check("réponse à la présentation, même taille", len(out) == 1 and out[0][1] == HOST and len(out[0][0]) == P.RELAY_SIZE)
    check("pas encore d'invité", peer_flag(out[0][0]) == 0)

    r.handle(packet(P.PKT_SNAP), HOST, now)
    check("rien à relayer sans invité", w.take() == [])

    r.handle(hello(7, 42, P.RELAY_GUEST), GUEST, now)
    out = w.take()
    check("l'invité voit l'hôte", len(out) == 1 and peer_flag(out[0][0]) == P.RELAY_PEER)
    check("journal : les deux jeux sont là", any("match 42" in line for line in w.lines))

    r.handle(packet(P.PKT_SNAP), HOST, now)
    out = w.take()
    check("état de l'hôte -> invité", out == [(packet(P.PKT_SNAP), GUEST)])
    r.handle(packet(P.PKT_INPUT), GUEST, now)
    check("touches de l'invité -> hôte", w.take() == [(packet(P.PKT_INPUT), HOST)])
    r.handle(packet(P.PKT_PING), GUEST, now)
    r.handle(packet(P.PKT_PONG), HOST, now)
    check("PING et PONG relayés", [a for _, a in w.take()] == [HOST, GUEST])

    r.handle(packet(P.PKT_INPUT), HOST, now)
    r.handle(packet(P.PKT_SNAP), GUEST, now)
    r.handle(packet(P.PKT_SPEC_SNAP), HOST, now)
    r.handle(packet(P.PKT_HELLO), GUEST, now)
    check("un rôle n'envoie que ses propres paquets", w.take() == [])

    r.handle(packet(P.PKT_SNAP), STRANGER, now)
    check("un inconnu n'est pas relayé", w.take() == [])
    r.handle(hello(7, 43, P.RELAY_HOST), STRANGER, now)
    r.handle(packet(P.PKT_SNAP), STRANGER, now)
    out = w.take()
    check("un autre match ne voit pas celui-ci", len(out) == 1 and out[0][1] == STRANGER)

    r.handle(hello(0, 42, P.RELAY_HOST), STRANGER, now)
    r.handle(hello(7, 42, 3), STRANGER, now)
    r.handle(hello(7, 42, P.RELAY_HOST)[:-1], STRANGER, now)
    check("présentations invalides ignorées", w.take() == [])

    # l'invité relance son jeu : nouvelle adresse, la dernière gagne
    moved = ("2.2.2.2", 2001)
    r.handle(hello(7, 42, P.RELAY_GUEST), moved, now)
    w.take()
    r.handle(packet(P.PKT_SNAP), HOST, now)
    check("après relance, l'état va à la nouvelle adresse", [a for _, a in w.take()] == [moved])
    r.handle(packet(P.PKT_INPUT), GUEST, now)
    check("l'ancienne adresse n'est plus relayée", w.take() == [])

    # débit borné
    sent = 0
    for _ in range(2000):
        r.handle(packet(P.PKT_SNAP), HOST, now)
    sent = len(w.take())
    check("débit borné par adresse (%d relayés sur 2000)" % sent, sent <= r.burst + 1)
    later = now + 1.0
    r.handle(packet(P.PKT_SNAP), HOST, later)
    check("le débit revient ensuite", len(w.take()) == 1)

    # oubli après IDLE
    r.expire(later + R.IDLE + 1)
    check("jeux muets oubliés", not r.pairs and not r.by_addr and not r.per_ip)
    check("journal : bilan du match", any("42 fini" in line for line in w.lines))

    # trop de jeux derrière une IP
    r = R.Relay(w.send, w.log)
    for i in range(R.MAX_PER_IP + 5):
        r.handle(hello(100 + i, 1, P.RELAY_HOST), ("9.9.9.9", 5000 + i), now)
    check("jeux par IP bornés", r.per_ip["9.9.9.9"] == R.MAX_PER_IP)


def test_udp():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    proc = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "relay.py"), "--port", str(port)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        time.sleep(0.5)
        relay = ("127.0.0.1", port)
        host = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        guest = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for s in (host, guest):
            s.bind(("127.0.0.1", 0))
            s.settimeout(2.0)
        host.sendto(hello(5, 9, P.RELAY_HOST), relay)
        host.recvfrom(64)
        guest.sendto(hello(5, 9, P.RELAY_GUEST), relay)
        data, _ = guest.recvfrom(64)
        check("UDP : l'invité voit l'hôte", peer_flag(data) == P.RELAY_PEER)
        guest.sendto(packet(P.PKT_INPUT, b"touches"), relay)
        data, frm = host.recvfrom(2048)
        check("UDP : touches reçues par l'hôte, venant du relais", data == packet(P.PKT_INPUT, b"touches") and frm == relay)
        host.sendto(packet(P.PKT_SNAP, b"etat"), relay)
        data, _ = guest.recvfrom(2048)
        check("UDP : état reçu par l'invité", data == packet(P.PKT_SNAP, b"etat"))
    finally:
        proc.terminate()
        proc.wait(5)


if __name__ == "__main__":
    os.chdir(HERE)
    test_logic()
    test_udp()
    print("tout est OK")
