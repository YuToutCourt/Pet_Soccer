"""Relais d'appoint du multijoueur en ligne de Pet Soccer, à poser près des joueurs qui en ont besoin.

    python3 relay.py [--port 7777] [-v]

Quand la liaison directe entre deux jeux ne se fait pas (CGNAT, 4G/5G), le match passe par un relais. Celui du
serveur de salons peut être loin des deux joueurs : deux Polonais relayés par la France font l'aller-retour
Pologne -> France -> Pologne. Ce relais-ci ne connaît ni salon, ni compte, ni base : chaque jeu d'un match s'y
présente (PKT_RELAY : clé du salon et numéro du match, donnés par le serveur de salons aux deux joueurs seulement),
puis le relais recopie les paquets du match de l'un vers l'autre. L'invité mesure le ping de chaque chemin et
prend le plus rapide (ModNet) : un relais trop loin ne sert simplement pas.

Sécurité : le relais ne renvoie un paquet qu'à un jeu qui s'est présenté avec la clé et le numéro du match, sa
réponse à une présentation n'est jamais plus grosse qu'elle, et chaque adresse a un débit borné.

Une seule dépendance : protocol.py, à copier à côté. Détails dans notes/online.md (« Relais d'appoint »).
"""
import argparse
import socket
import struct
import sys
import time

import protocol as P

RELAY_FMT = ">IBiiBB"  # magie, type, clé, match, rôle, drapeaux : P.RELAY_SIZE octets
IDLE = 20.0  # secondes sans paquet après lesquelles un jeu est oublié
PEER_FRESH = 5.0  # l'autre jeu compte comme présent s'il a parlé depuis ce temps
MAX_PACKET = 1400
MAX_PAIRS = 4000
MAX_PER_IP = 16  # jeux présentés depuis une même adresse IP (une box, un CGNAT)
# paquets du match qu'un rôle peut envoyer : l'hôte ses états et ses PONG, l'invité ses touches et ses PING
SENDS = {
    P.RELAY_HOST: (P.PKT_SNAP, P.PKT_BYE, P.PKT_PONG),
    P.RELAY_GUEST: (P.PKT_INPUT, P.PKT_BYE, P.PKT_PING),
}


class Bucket:
    """Seau à jetons d'une adresse : `rate` paquets par seconde, `burst` d'un coup."""

    def __init__(self, rate, burst, now):
        self.rate = rate
        self.burst = burst
        self.tokens = float(burst)
        self.stamp = now

    def take(self, now):
        self.tokens = min(self.burst, self.tokens + (now - self.stamp) * self.rate)
        self.stamp = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


class Pair:
    """Les deux jeux d'un match : adresse et dernier paquet de chaque rôle."""

    def __init__(self, key, now):
        self.key = key
        self.addr = {}
        self.seen = {}
        self.bucket = {}
        self.forwarded = 0
        self.dropped = 0
        self.created = now
        self.linked = False  # les deux jeux se sont présentés : écrit une fois au journal


class Relay:
    def __init__(self, send, log, rate=300.0, burst=600.0):
        self.send = send  # send(data, addr)
        self.log = log
        self.rate = rate
        self.burst = burst
        self.pairs = {}  # (clé, match) -> Pair
        self.by_addr = {}  # adresse -> (Pair, rôle)
        self.per_ip = {}  # IP -> nombre de jeux présentés
        self.stats = dict(recv=0, forwarded=0, refused=0)

    def handle(self, data, addr, now):
        self.stats["recv"] += 1
        if len(data) < 5 or len(data) > MAX_PACKET:
            return
        magic, ptype = struct.unpack_from(">IB", data)
        if magic != P.MAGIC:
            return
        if ptype == P.PKT_RELAY:
            self.hello(data, addr, now)
            return
        found = self.by_addr.get(addr)
        if found is None:
            return
        pair, role = found
        other = P.RELAY_GUEST if role == P.RELAY_HOST else P.RELAY_HOST
        if ptype not in SENDS[role] or not pair.bucket[role].take(now):
            pair.dropped += 1
            self.stats["refused"] += 1
            return
        pair.seen[role] = now
        to = pair.addr.get(other)
        if to is None or now - pair.seen[other] > IDLE:
            return
        pair.forwarded += 1
        self.stats["forwarded"] += 1
        self.send(data, to)

    def hello(self, data, addr, now):
        if len(data) < P.RELAY_SIZE:
            return
        _, _, key, match, role, _ = struct.unpack_from(RELAY_FMT, data)
        if key == 0 or match == 0 or role not in SENDS:
            return
        pk = (key, match)
        found = self.by_addr.get(addr)
        if found is not None and (found[0].key != pk or found[1] != role):
            self.forget(addr, now)  # ce jeu est passé à un autre match (ou a changé de rôle)
            found = None
        pair = self.pairs.get(pk)
        if found is None:
            if self.per_ip.get(addr[0], 0) >= MAX_PER_IP:
                self.stats["refused"] += 1
                return
            if pair is None:
                if len(self.pairs) >= MAX_PAIRS:
                    self.stats["refused"] += 1
                    return
                pair = self.pairs[pk] = Pair(pk, now)
            old = pair.addr.get(role)
            if old is not None:
                self.forget(old, now)  # jeu relancé, ou sa box a changé de port : la dernière adresse gagne
                pair = self.pairs.setdefault(pk, pair)
            pair.addr[role] = addr
            pair.bucket[role] = Bucket(self.rate, self.burst, now)
            self.by_addr[addr] = (pair, role)
            self.per_ip[addr[0]] = self.per_ip.get(addr[0], 0) + 1
        elif not pair.bucket[role].take(now):
            self.stats["refused"] += 1
            return
        pair.seen[role] = now
        other = P.RELAY_GUEST if role == P.RELAY_HOST else P.RELAY_HOST
        peer = other in pair.addr and now - pair.seen[other] <= PEER_FRESH
        if peer and not pair.linked:
            pair.linked = True
            self.log("match %d : hôte %s, invité %s" % (match, fmt(pair.addr[P.RELAY_HOST]), fmt(pair.addr[P.RELAY_GUEST])))
        # même taille que la présentation : une adresse usurpée ne fait pas du relais un amplificateur
        self.send(struct.pack(RELAY_FMT, P.MAGIC, P.PKT_RELAY, key, match, role, P.RELAY_PEER if peer else 0), addr)

    def forget(self, addr, now):
        found = self.by_addr.pop(addr, None)
        if found is None:
            return
        pair, role = found
        if pair.addr.get(role) == addr:
            del pair.addr[role]
            pair.seen.pop(role, None)
            pair.bucket.pop(role, None)
        n = self.per_ip.get(addr[0], 1) - 1
        if n > 0:
            self.per_ip[addr[0]] = n
        else:
            self.per_ip.pop(addr[0], None)
        if not pair.addr and self.pairs.get(pair.key) is pair:
            del self.pairs[pair.key]
            if pair.linked or pair.forwarded:
                self.log("match %d fini : %d paquets relayés en %d s%s" % (
                    pair.key[1], pair.forwarded, now - pair.created,
                    ", %d refusés" % pair.dropped if pair.dropped else ""))

    def expire(self, now):
        for addr, (pair, role) in list(self.by_addr.items()):
            if now - pair.seen.get(role, 0.0) > IDLE:
                self.forget(addr, now)


def fmt(addr):
    return "%s:%d" % addr


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Relais d'appoint du multijoueur en ligne de Pet Soccer.")
    ap.add_argument("--port", type=int, default=7777, help="port UDP (7777 par défaut)")
    ap.add_argument("-v", "--verbose", action="store_true", help="bilan toutes les 60 s même sans match")
    args = ap.parse_args()

    def log(text):
        print(time.strftime("%H:%M:%S ") + text, flush=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", args.port))
    sock.settimeout(1.0)

    def send(data, addr):
        try:
            sock.sendto(data, addr)
        except OSError:
            pass

    relay = Relay(send, log)
    log("relais Pet Soccer sur le port UDP %d" % args.port)
    next_expire = next_stats = time.monotonic() + 1.0
    while True:
        try:
            data, addr = sock.recvfrom(2048)
        except socket.timeout:
            data = None
        except OSError:
            continue
        now = time.monotonic()
        if data is not None:
            relay.handle(data, addr, now)
        if now >= next_expire:
            relay.expire(now)
            next_expire = now + 1.0
        if now >= next_stats:
            if relay.pairs or args.verbose:
                log("60 s : %d paquets reçus, %d relayés, %d refusés, %d matchs" % (
                    relay.stats["recv"], relay.stats["forwarded"], relay.stats["refused"], len(relay.pairs)))
            relay.stats = dict(recv=0, forwarded=0, refused=0)
            next_stats = now + 60.0


if __name__ == "__main__":
    main()
