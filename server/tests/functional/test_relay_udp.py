"""Relais d'appoint : relay.py lancé pour de vrai sur un port libre, avec deux fausses sockets de jeu."""
import os
import socket
import struct
import subprocess
import sys
import time

import protocol as P
import relay as R
from helpers import check

SERVER_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def hello(key, match, role, flags=0):
    return struct.pack(R.RELAY_FMT, P.MAGIC, P.PKT_RELAY, key, match, role, flags)


def packet(ptype, body=b"x" * 20):
    return struct.pack(">IB", P.MAGIC, ptype) + body


def peer_flag(data):
    return struct.unpack(R.RELAY_FMT, data)[5] & P.RELAY_PEER


def test_relay_udp():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    proc = subprocess.Popen([sys.executable, "-u", os.path.join(SERVER_DIR, "relay.py"), "--port", str(port)],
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
