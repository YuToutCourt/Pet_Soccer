"""Test du serveur sans le jeu : lance server.py sur un port libre et joue le rôle de plusieurs jeux.

    python server\\test_server.py

Il faut le Postgres de docker-compose.yml (docker compose up -d postgres) : les tests vident et remplissent la base
pet_soccer_test (testdb.py, ou la variable TEST_DATABASE_URL), jamais celle des vrais joueurs.

Affiche « OK » pour chaque point vérifié et sort avec le code 1 au premier échec.
"""
import hashlib
import json
import os
import random
import socket
import struct
import subprocess
import sys
import time
import types

import psycopg

import game_files
import protocol as P
import team_rules
import rooms
import store
import testdb

HERE = os.path.dirname(os.path.abspath(__file__))
MOD_VERSION = 4
# empreintes des fichiers de règles d'un jeu honnête : celles que le serveur accepte (game_files.json)
with open(game_files.JSON_FILE, encoding="utf-8") as f:
    _current = json.load(f)["current"]
CRCS = [int(_current[name], 16) for name in game_files.FILES]


class Game:
    """Un faux jeu : une socket UDP et un identifiant."""

    def __init__(self, port, client_id, name, mod_version=MOD_VERSION, token=None, local=P.NO_ADDR, crcs=None):
        self.server = ("127.0.0.1", port)
        self.crcs = list(CRCS if crcs is None else crcs)  # empreintes des fichiers de règles (anti-triche)
        self.local = local  # adresse que le jeu annonce pour son réseau local
        self.client_id = client_id
        self.name = name
        self.mod_version = mod_version
        self.token = token or "jeton%027d" % client_id  # le compte du joueur
        self.seq = 0
        self.secret = 0  # secret de session, donné par le serveur
        self.new_socket()

    @property
    def shown(self):
        """Nom montré aux autres : « pseudo#tag », tag = début de l'empreinte du jeton (store.Store._free_tag)."""
        return "%s#%s" % (self.name, hashlib.sha256(self.token.encode("ascii")).hexdigest()[:store.TAG_MIN])

    def new_socket(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(1.0)

    def recv(self, wanted):
        """Prochain paquet du type demandé (les autres sont ignorés), ou None après 1 s."""
        end = time.time() + 1.0
        while time.time() < end:
            try:
                data, _ = self.sock.recvfrom(4096)
            except (socket.timeout, ConnectionResetError):
                return None
            if P.read_head(data) == wanted:
                return data
        return None

    def info(self, data):
        """PKT_INFO décodé (le secret de session qu'il porte est gardé). Un refus (autre version, jeu inconnu) n'a
        que son état."""
        status = data[P.HEAD_SIZE + 4]
        if status != P.STATUS_OK:
            return dict(seq=struct.unpack_from(">i", data, P.HEAD_SIZE)[0], status=status, size=len(data))
        info = P.read_info(data)
        self.secret = info["secret"]
        return info

    def ask(self, ptype, body=b""):
        """Envoie un paquet de salon et renvoie la réponse du serveur (PKT_INFO décodé)."""
        self.seq += 1
        self.sock.sendto(P.make_lobby(ptype, self.client_id, self.seq, body, self.secret), self.server)
        while True:
            data = self.recv(P.PKT_INFO)
            if data is None:
                return None
            info = self.info(data)
            if info["seq"] == self.seq:
                return info

    def hello(self, proto=P.LOBBY_PROTO):
        self.seq += 1
        self.sock.sendto(P.make_hello(self.client_id, self.seq, self.name, self.mod_version, self.token, proto, self.local,
                                      self.secret, self.crcs), self.server)
        data = self.recv(P.PKT_INFO)
        return self.info(data) if data else None

    def report(self, match_id, phase, score_host=0, score_guest=0, flags=0):
        """Annonce où en est le match (PKT_MATCH) et renvoie la réponse du serveur."""
        return self.ask(P.PKT_MATCH, P.make_match(match_id, phase, score_host, score_guest, flags))

    def top(self):
        self.seq += 1
        self.sock.sendto(P.make_lobby(P.PKT_TOP, self.client_id, self.seq, secret=self.secret), self.server)
        data = self.recv(P.PKT_RANKS)
        return P.read_ranks(data) if data else None

    def match(self, ptype, body):
        self.sock.sendto(struct.pack(">IB", P.MAGIC, ptype) + body, self.server)

    def league(self, cmd, known=0, **kw):
        """Commande de ligue (PKT_LEAGUE) ; renvoie la réponse décodée (PKT_LEAGUE_INFO)."""
        self.seq += 1
        self.sock.sendto(P.make_league(self.client_id, self.seq, cmd, known, secret=self.secret, **kw), self.server)
        while True:
            data = self.recv(P.PKT_LEAGUE_INFO)
            if data is None:
                return None
            info = P.read_league_info(data)
            if info["seq"] == self.seq:
                return info

    def cup(self, cmd, **kw):
        """Commande de tournoi (PKT_CUP) ; renvoie la réponse décodée (PKT_CUP_INFO)."""
        self.seq += 1
        self.sock.sendto(P.make_cup(self.client_id, self.seq, cmd, secret=self.secret, **kw), self.server)
        while True:
            data = self.recv(P.PKT_CUP_INFO)
            if data is None:
                return None
            info = P.read_cup_info(data)
            if info["seq"] == self.seq:
                return info


checks = 0


def check(what, ok):
    global checks
    checks += 1
    print(("OK    " if ok else "ECHEC ") + what)
    if not ok:
        raise SystemExit(1)


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start_server(port, *args):
    # tous les faux jeux viennent de 127.0.0.1 : sans limites par adresse IP, sauf pour les tests qui les essaient
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "server.py"), "--host", "127.0.0.1", "--port", str(port),
                             "--db", DB_URL, "--ip-rate", "0", "--ip-hello", "0", "--ip-sessions", "1000"]
                            + list(args), stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    probe = Game(port, 999, "sonde", token="x")  # jeton refusé : la sonde n'a pas de compte
    for _ in range(30):
        if probe.hello() is not None:
            return proc
        time.sleep(0.1)
    proc.kill()
    raise SystemExit("le serveur ne répond pas")


def test_rooms(port):
    a, b, c = Game(port, 1, "Alice"), Game(port, 2, "Bob", local=("192.168.1.20", 4321)), Game(port, 3, "Chloé")
    old = Game(port, 4, "Vieux", mod_version=MOD_VERSION - 1)

    info = a.ask(P.PKT_CREATE)
    check("un jeu inconnu doit d'abord se présenter", info and info["status"] == P.STATUS_UNKNOWN)
    info = a.hello(proto=P.LOBBY_PROTO + 1)
    check("version du dialogue différente : refusé", info and info["status"] == P.STATUS_BAD_PROTO)
    old5 = Game(port, 5, "Ancien")
    hello5 = (struct.pack(">IBiihi", P.MAGIC, P.PKT_HELLO, 5, 1, 5, 8) + P.put_string("Ancien") + P.put_string(old5.token)
              + bytes(6))  # bonjour d'un jeu du dialogue 5 : sans secret, pas complété
    old5.sock.sendto(hello5, old5.server)
    data = old5.recv(P.PKT_INFO)
    check("un jeu d'avant le secret de session (dialogue 5) : « pas la même version », réponse pas plus grosse",
          data is not None and old5.info(data)["status"] == P.STATUS_BAD_PROTO and len(data) <= len(hello5))
    info = a.hello()
    check("bonjour accepté, pas encore de salon", info and info["status"] == P.STATUS_OK and info["code"] == "")
    for g in (b, c, old):
        g.hello()

    info = a.ask(P.PKT_CREATE)
    code = info["code"]
    check("salon créé avec un code de 4 lettres (%s)" % code,
          len(code) == 4 and code.isalpha() and code.isupper() and info["role"] == P.ROLE_HOST and info["members"] == 1)
    check("seul dans le salon : pas d'adresse à joindre", info["key"] == 0 and info["peer_addr"] == P.NO_ADDR)
    check("créer deux fois rend le même salon", a.ask(P.PKT_CREATE)["code"] == code)

    wrong = "ZZZZ" if code != "ZZZZ" else "YYYY"
    check("code inconnu refusé", b.ask(P.PKT_JOIN, P.put_string(wrong))["join_error"] == P.JOIN_UNKNOWN)
    check("version du mod différente refusée", old.ask(P.PKT_JOIN, P.put_string(code))["join_error"] == P.JOIN_VERSION)
    info = b.ask(P.PKT_JOIN, P.put_string(code.lower()))
    check("l'invité entre avec le code en minuscules",
          info["join_error"] == P.JOIN_OK and info["code"] == code and info["role"] == P.ROLE_GUEST
          and info["members"] == 2 and info["peer_name"] == a.shown)
    info = a.ask(P.PKT_STATE, b"etat de A")
    check("l'hôte voit l'invité", info["members"] == 2 and info["peer_name"] == b.shown)
    info_b = b.ask(P.PKT_STATE, b"etat de B")
    a.recv(P.PKT_PEER)
    check("liaison directe : chacun reçoit l'adresse de l'autre et la même clé",
          info["key"] != 0 and info["key"] == info_b["key"] and info["peer_addr"] == b.sock.getsockname()
          and info_b["peer_addr"] == a.sock.getsockname())
    check("... et son adresse locale s'il l'a annoncée, puisqu'ils sortent par la même adresse",
          info["peer_local"] == b.local and info_b["peer_local"] == P.NO_ADDR)
    a.ask(P.PKT_STATE, b"etat de A")  # l'invité a jeté le premier en attendant sa réponse
    check("salon plein refusé", c.ask(P.PKT_JOIN, P.put_string(code))["join_error"] == P.JOIN_FULL)

    data = b.recv(P.PKT_PEER)
    check("l'état de l'hôte arrive chez l'invité", data is not None and data[P.HEAD_SIZE:].startswith(b"etat de A"))
    b.ask(P.PKT_STATE, b"etat de B")
    data = a.recv(P.PKT_PEER)
    check("l'état de l'invité arrive chez l'hôte", data is not None and data[P.HEAD_SIZE:].startswith(b"etat de B"))

    a.match(P.PKT_SNAP, b"x" * 500)
    data = b.recv(P.PKT_SNAP)
    check("un état du match est relayé tel quel", data == struct.pack(">IB", P.MAGIC, P.PKT_SNAP) + b"x" * 500)
    b.match(P.PKT_INPUT, b"touches")
    data = a.recv(P.PKT_INPUT)
    check("les touches sont relayées tel quel", data == struct.pack(">IB", P.MAGIC, P.PKT_INPUT) + b"touches")
    c.match(P.PKT_INPUT, b"intrus")
    check("un joueur hors du salon n'est pas relayé", a.recv(P.PKT_INPUT) is None)
    b.match(P.PKT_PING, b"ping")
    data = a.recv(P.PKT_PING)
    check("la mesure du ping de l'invité est relayée telle quelle", data == struct.pack(">IB", P.MAGIC, P.PKT_PING) + b"ping")
    a.match(P.PKT_PONG, b"pong")
    data = b.recv(P.PKT_PONG)
    check("... et la réponse de l'hôte aussi", data == struct.pack(">IB", P.MAGIC, P.PKT_PONG) + b"pong")
    c.match(P.PKT_PING, b"intrus")
    check("... mais pas celle d'un joueur hors du salon", a.recv(P.PKT_PING) is None)

    b.new_socket()  # la box de l'invité change son port de sortie
    old_secret = b.secret
    info = b.ask(P.PKT_STATE, b"etat de B")
    check("nouvelle adresse : le jeu doit se présenter de nouveau", info["status"] == P.STATUS_UNKNOWN)
    info = b.hello()
    check("... avec son secret : il garde sa place et reçoit un nouveau secret",
          info["status"] == P.STATUS_OK and info["code"] == code and b.secret not in (0, old_secret))
    b.ask(P.PKT_STATE, b"etat de B")
    a.recv(P.PKT_PEER)
    a.match(P.PKT_SNAP, b"apres")
    check("le relais suit la nouvelle adresse de l'invité", b.recv(P.PKT_SNAP) is not None)

    b.ask(P.PKT_LEAVE)
    info = a.ask(P.PKT_STATE, b"")
    check("l'invité sort : le salon ferme aussi pour l'hôte", info["code"] == "" and info["role"] == P.ROLE_NONE)
    a.ask(P.PKT_CREATE)
    code = a.ask(P.PKT_STATE, b"")["code"]
    check("un autre invité peut entrer dans un nouveau salon", c.ask(P.PKT_JOIN, P.put_string(code))["join_error"] == P.JOIN_OK)
    a.ask(P.PKT_LEAVE)
    info = c.ask(P.PKT_STATE, b"")
    check("l'hôte sort : le salon ferme pour l'invité", info["code"] == "" and info["role"] == P.ROLE_NONE)
    check("le code du salon fermé n'existe plus", b.ask(P.PKT_JOIN, P.put_string(code))["join_error"] == P.JOIN_UNKNOWN)


def test_timeout(port):
    a, b = Game(port, 11, "Alice"), Game(port, 12, "Bob")
    a.hello()
    b.hello()
    code = a.ask(P.PKT_CREATE)["code"]
    check("code imposé par --code", code == "TEST")
    b.ask(P.PKT_JOIN, P.put_string(code))
    for _ in range(8):  # l'hôte se tait, l'invité continue de parler
        time.sleep(0.5)
        info = b.ask(P.PKT_STATE, b"")
    check("hôte silencieux oublié : le salon ferme", info["code"] == "")
    check("l'hôte oublié doit se présenter de nouveau", a.ask(P.PKT_STATE, b"")["status"] == P.STATUS_UNKNOWN)

    # quitter le menu en ligne puis revenir vite (nouvel identifiant) ne doit pas compter un joueur de plus
    c = Game(port, 13, "Carol")
    before = c.hello()["online"]
    c.seq += 1
    c.sock.sendto(P.make_lobby(P.PKT_LEAVE, c.client_id, c.seq, bytes([P.LEAVE_QUIT]), c.secret), c.server)
    time.sleep(0.2)
    after = Game(port, 14, "Carol").hello()["online"]
    check("menu en ligne fermé puis rouvert : pas de joueur fantôme (%d puis %d en ligne)" % (before, after), after == before)
    check("le jeu fermé est oublié", c.ask(P.PKT_STATE, b"")["status"] == P.STATUS_UNKNOWN)


def test_stale(port):
    a, b, c = Game(port, 31, "Alice"), Game(port, 32, "Bob"), Game(port, 33, "Bob revenu")
    for g in (a, b, c):
        g.hello()
    code = a.ask(P.PKT_CREATE)["code"]
    b.ask(P.PKT_JOIN, P.put_string(code))
    check("invité présent : sa place est gardée", c.ask(P.PKT_JOIN, P.put_string(code))["join_error"] == P.JOIN_FULL)
    for _ in range(4):  # l'invité se tait (jeu planté), l'hôte continue de parler
        time.sleep(0.5)
        a.ask(P.PKT_STATE, b"")
    info = c.ask(P.PKT_JOIN, P.put_string(code))
    check("invité muet : un autre jeu prend sa place", info["join_error"] == P.JOIN_OK and info["role"] == P.ROLE_GUEST)
    check("l'ancien invité n'est plus dans le salon", b.ask(P.PKT_STATE, b"")["code"] == "")
    check("l'hôte voit le nouvel invité", a.ask(P.PKT_STATE, b"")["peer_name"] == c.shown)


def test_lag(port):
    a, b = Game(port, 21, "Alice"), Game(port, 22, "Bob")
    a.hello()
    b.hello()
    code = a.ask(P.PKT_CREATE)["code"]
    info = b.ask(P.PKT_JOIN, P.put_string(code))
    check("retard simulé : pas de liaison directe, tout passe par le serveur",
          info["key"] == 0 and info["peer_addr"] == P.NO_ADDR)
    start = time.time()
    for _ in range(12):  # la moitié se perd (--loss 50) : on mesure le premier arrivé
        a.match(P.PKT_SNAP, b"lent")
    data = b.recv(P.PKT_SNAP)
    delay = (time.time() - start) * 1000
    check("--lag 150 : paquet relayé après %.0f ms" % delay, data is not None and 120 <= delay <= 400)
    b.sock.settimeout(0.6)
    while b.recv(P.PKT_SNAP) is not None:  # vide les paquets de la mesure précédente
        pass
    got = 0
    for i in range(200):
        a.match(P.PKT_SNAP, struct.pack(">i", i))
    b.sock.settimeout(0.6)
    while b.recv(P.PKT_SNAP) is not None:
        got += 1
    check("--loss 50 : %d paquets sur 200 arrivés" % got, 60 <= got <= 140)


# ------------------------------------------------------------------ partie rapide, Elo, classement (phase 4)

def pair(port, id_a, id_b, name_a="Alice", name_b="Bob"):
    """Deux joueurs passent par la file d'attente. Renvoie (hôte, invité), tirés au sort par le serveur."""
    a, b = Game(port, id_a, name_a), Game(port, id_b, name_b)
    a.hello()
    b.hello()
    a.ask(P.PKT_QUEUE)
    info_b = b.ask(P.PKT_QUEUE)
    return (b, a) if info_b["role"] == P.ROLE_HOST else (a, b)


def play(host, guest, match_id):
    """Les deux jeux annoncent le match, puis s'échangent des paquets : le match a vraiment commencé."""
    host.report(match_id, P.MATCH_PLAYING)
    guest.report(match_id, P.MATCH_PLAYING)
    guest.match(P.PKT_INPUT, b"touches")
    host.recv(P.PKT_INPUT)
    host.match(P.PKT_SNAP, b"etat")
    guest.recv(P.PKT_SNAP)


def test_dodge(port):
    """Serveur lancé avec --ranked-wait 3 --ranked-grace 1.5 : compte à rebours et dodges."""
    def same_room(x, y):
        x.ask(P.PKT_QUEUE)
        info = y.ask(P.PKT_QUEUE)
        return info["code"] != "" and x.ask(P.PKT_STATE, b"")["code"] == info["code"]

    dodger, other, third = Game(port, 1201, "Dodo"), Game(port, 1202, "Eve"), Game(port, 1203, "Fred")
    for g in (dodger, other, third):
        g.hello()
    check("hors salon : pas de compte à rebours", dodger.ask(P.PKT_STATE, b"")["countdown"] == P.NO_COUNTDOWN)
    check("salon classé formé", same_room(dodger, other))
    info = dodger.ask(P.PKT_STATE, b"")
    check("compte à rebours de 3 s (--ranked-wait 3)", 1 <= info["countdown"] <= 3)
    info = dodger.ask(P.PKT_LEAVE)
    check("dodge : celui qui part perd 5 Elo", info["code"] == "" and info["elo"] == 395 and info["games"] == 0
          and info["notice"][1:] == (P.NOTICE_DODGED, -5, 1))
    first_notice = info["notice"][0]
    info = other.ask(P.PKT_STATE, b"")
    check("... l'autre ne perd rien, il est prévenu et le salon ferme",
          info["code"] == "" and info["elo"] == 400 and info["notice"][1] == P.NOTICE_PEER_DODGED
          and info["notice"][0] == first_notice)
    time.sleep(0.5)
    info = other.ask(P.PKT_QUEUE)
    check("... et il garde son temps d'attente dans la file (écart accepté %d > 100)" % info["queue_range"],
          info["queued"] and info["queue_range"] > 100)
    other.ask(P.PKT_LEAVE)

    check("ils se retrouvent", same_room(dodger, other))
    info = dodger.ask(P.PKT_LEAVE)
    check("deuxième dodge d'affilée : 10 Elo", info["elo"] == 385 and info["notice"][1:] == (P.NOTICE_DODGED, -10, 2)
          and info["notice"][0] != first_notice)
    check("... et un troisième : 15", same_room(dodger, other) and dodger.ask(P.PKT_LEAVE)["notice"][1:] == (P.NOTICE_DODGED, -15, 3))

    check("salon classé pour un match", same_room(dodger, other))
    host, guest = (dodger, other) if dodger.ask(P.PKT_STATE, b"")["role"] == P.ROLE_HOST else (other, dodger)
    play(host, guest, 1301)
    check("match lancé : plus de compte à rebours", host.ask(P.PKT_STATE, b"")["countdown"] == P.NO_COUNTDOWN)
    host.report(1301, P.MATCH_FINISHED, 1, 1)
    guest.report(1301, P.MATCH_FINISHED, 1, 1)
    elo = dodger.ask(P.PKT_LEAVE)["elo"]
    check("quitter après le match : pas un dodge", dodger.ask(P.PKT_STATE, b"")["elo"] == elo)
    check("de nouveau ensemble", same_room(dodger, other))
    info = dodger.ask(P.PKT_LEAVE)
    check("un match classé joué remet la série à zéro : 5 Elo", info["notice"][1:] == (P.NOTICE_DODGED, -5, 1)
          and info["elo"] == elo - 5)
    check("dodges enregistrés dans la base (4)", db_one(
        "SELECT count(*), sum(delta), max(streak) FROM dodges d JOIN players p ON p.id = d.player_id WHERE p.name = 'Dodo'")
          == (4, -35, 3))

    # Le compte à rebours passe : Eve est prête, Fred ne se met jamais prêt
    eve = other.ask(P.PKT_STATE, b"")["elo"]
    check("salon classé entre Eve et Fred", same_room(other, third))
    other.ask(P.PKT_STATE, P.make_state(ready=True, animal=3))
    third.ask(P.PKT_STATE, P.make_state(ready=False, animal=5))
    time.sleep(3.2)
    info = third.ask(P.PKT_STATE, b"")
    check("compte à rebours fini : 0, le salon attend encore que l'hôte lance", info["countdown"] == 0 and info["code"] != "")
    time.sleep(2.8)
    info = third.ask(P.PKT_STATE, b"")
    check("match toujours pas lancé après le délai de grâce : salon fermé, dodge de Fred qui n'était pas prêt",
          info["code"] == "" and info["elo"] == 395 and info["notice"][1:] == (P.NOTICE_DODGED, -5, 1))
    info = other.ask(P.PKT_STATE, b"")
    check("... pas d'Eve, qui l'était", info["code"] == "" and info["elo"] == eve and info["notice"][1] == P.NOTICE_PEER_DODGED)

    check("salon classé entre Eve et Fred, tous deux prêts", same_room(other, third))
    for g in (other, third):
        g.ask(P.PKT_STATE, P.make_state(ready=True, animal=3))
    time.sleep(6.0)  # le serveur regarde les salons une fois par seconde : fermé entre 4,5 et 5,5 s
    info = third.ask(P.PKT_STATE, b"")
    check("deux joueurs prêts mais match pas lancé (souci technique) : salon fermé sans dodge",
          info["code"] == "" and info["elo"] == 395 and other.ask(P.PKT_STATE, b"")["elo"] == eve)


def test_ranked(port):
    a, b, c = Game(port, 41, "Alice"), Game(port, 42, "Bob"), Game(port, 43, "Chloé")
    info = a.hello()
    check("premier passage : compte créé à 400 Elo, aucun match", info["elo"] == 400 and info["games"] == 0)
    b.hello()
    c.hello()
    info = a.ask(P.PKT_QUEUE)
    check("seul dans la file : en attente, pas de salon", info["queued"] and info["code"] == "")
    a2 = Game(port, 44, "Alice", token=a.token)
    a2.hello()
    check("un joueur n'est pas opposé à lui-même", a2.ask(P.PKT_QUEUE)["code"] == "" and a.ask(P.PKT_QUEUE)["code"] == "")
    a2.ask(P.PKT_LEAVE)
    info_b = b.ask(P.PKT_QUEUE)
    info_a = a.ask(P.PKT_QUEUE)
    check("deux joueurs dans la file : un salon classé, un hôte et un invité",
          info_a["code"] == info_b["code"] != "" and info_a["ranked"] and info_b["ranked"]
          and {info_a["role"], info_b["role"]} == {P.ROLE_HOST, P.ROLE_GUEST} and not info_a["queued"])
    check("chacun voit le nom et l'Elo de l'autre", info_a["peer_name"] == b.shown and info_a["peer_elo"] == 400)
    check("on n'entre pas dans une partie classée avec son code",
          c.ask(P.PKT_JOIN, P.put_string(info_a["code"]))["join_error"] == P.JOIN_UNKNOWN)
    check("compte à rebours de 90 s avant le départ forcé du match",
          85 <= info_a["countdown"] <= 90 and 85 <= info_b["countdown"] <= 90)
    host, guest = (a, b) if info_a["role"] == P.ROLE_HOST else (b, a)
    # (quitter le salon avant le match : test_dodge)

    play(host, guest, 501)
    info = host.report(501, P.MATCH_FINISHED, 2, 1)
    check("un seul jeu annonce la fin : rien n'est compté", info["result"]["outcome"] == P.RESULT_NONE and info["elo"] == 400)
    info = guest.report(501, P.MATCH_FINISHED, 2, 1)
    check("les deux jeux annoncent 2-1 : le perdant passe à 384 (pas de bonus de placement sur une perte)",
          info["result"] == dict(match=501, outcome=P.RESULT_RATED, how=P.HOW_PLAYED, delta=-16) and info["elo"] == 384)
    info = host.report(501, P.MATCH_FINISHED, 2, 1)
    check("le vainqueur passe à 424", info["result"]["delta"] == 24 and info["elo"] == 424 and info["games"] == 1)
    info = guest.report(501, P.MATCH_FINISHED, 2, 1)
    check("le même match annoncé de nouveau n'est pas recompté", info["elo"] == 384 and info["games"] == 1)

    ranks = c.top()
    check("classement : le vainqueur devant, 2 joueurs classés", ranks["total"] == 2 and len(ranks["rows"]) == 2
          and ranks["rows"][0]["name"] == host.shown and ranks["rows"][0]["elo"] == 424 and ranks["rows"][0]["wins"] == 1
          and ranks["rows"][1]["losses"] == 1)
    check("un joueur sans match classé n'a pas de rang", ranks["my_rank"] == 0)
    check("le perdant est 2e", guest.top()["my_rank"] == 2)

    play(host, guest, 502)  # revanche dans le même salon
    host.report(502, P.MATCH_FINISHED, 3, 0)
    info = guest.report(502, P.MATCH_FINISHED, 0, 3)
    check("scores différents : match pas compté", info["result"]["outcome"] == P.RESULT_VOID and info["games"] == 1)

    play(host, guest, 503)
    guest.report(503, P.MATCH_PLAYING, 3, 0)
    info = guest.report(503, P.MATCH_ABANDON, 3, 0)
    check("abandon de l'invité mené 3-0 : forfait, compté comme une défaite de 3 buts",
          info["result"]["outcome"] == P.RESULT_RATED and info["result"]["how"] == P.HOW_MY_FORFEIT
          and info["result"]["delta"] < -20 and info["games"] == 2)  # Elo v2 : -25 (une défaite d'un but : -16)
    info = host.report(503, P.MATCH_PEER_LOST, 3, 0)
    check("l'hôte gagne par forfait", info["result"]["how"] == P.HOW_PEER_FORFEIT and info["result"]["delta"] > 0)

    host.report(504, P.MATCH_PLAYING)
    guest.report(504, P.MATCH_PLAYING)
    info = host.report(504, P.MATCH_ABANDON)
    check("quitté avant le coup d'envoi : pas compté", info["result"]["outcome"] == P.RESULT_VOID and info["games"] == 2)

    # Liaison directe : le serveur ne voit passer aucun paquet de match, les jeux lui disent qu'ils jouent
    games = host.hello()["games"]
    host.report(506, P.MATCH_PLAYING)
    guest.report(506, P.MATCH_PLAYING, flags=P.MATCH_LINKED)
    info = host.report(506, P.MATCH_ABANDON)
    check("liaison directe, l'hôte n'a pas encore chargé son terrain : abandon pas compté",
          info["result"] == dict(match=506, outcome=P.RESULT_VOID, how=0, delta=0))
    host.report(507, P.MATCH_PLAYING, flags=P.MATCH_LINKED)
    guest.report(507, P.MATCH_PLAYING, flags=P.MATCH_LINKED)
    host.report(507, P.MATCH_PLAYING, flags=P.MATCH_LINKED)
    info = host.report(507, P.MATCH_ABANDON, 0, 0, P.MATCH_LINKED)
    check("liaison directe, les deux jeux disent qu'ils jouent : l'abandon est un forfait",
          info["result"]["outcome"] == P.RESULT_RATED and info["result"]["how"] == P.HOW_MY_FORFEIT
          and info["games"] == games + 1)
    guest.report(507, P.MATCH_PEER_LOST)

    play(host, guest, 505)
    host.ask(P.PKT_LEAVE)
    info = host.hello()
    check("quitter le salon en plein match : forfait",
          info["result"]["how"] == P.HOW_MY_FORFEIT and info["games"] == games + 2)
    info = guest.ask(P.PKT_STATE, b"")
    check("le salon classé ferme pour l'autre, qui gagne par forfait",
          info["code"] == "" and info["result"]["how"] == P.HOW_PEER_FORFEIT)
    info = a.hello()
    SAVED.update(elo=info["elo"], games=info["games"])  # relu après un redémarrage du serveur (test_persist)


SAVED = {}


def test_ranked_lost(port):
    """Serveur lancé avec --lost 1 --claim 2 --timeout 3."""
    host, guest = pair(port, 51, 52)
    play(host, guest, 601)
    guest.report(601, P.MATCH_PLAYING, 1, 0)
    for _ in range(3):  # l'invité ne joue plus (connexion coupée), l'hôte continue
        time.sleep(0.5)
        host.match(P.PKT_SNAP, b"etat")
    info = host.report(601, P.MATCH_PEER_LOST, 1, 0)
    check("l'autre ne répond plus : il est forfait", info["result"]["how"] == P.HOW_PEER_FORFEIT and info["result"]["delta"] > 0)
    guest.hello()

    play(host, guest, 602)
    info = host.report(602, P.MATCH_PEER_LOST)
    check("« j'ai perdu l'autre » alors qu'il joue encore : rien n'est décidé tout de suite",
          info["result"]["match"] == 601)
    for _ in range(6):
        time.sleep(0.5)
        guest.match(P.PKT_INPUT, b"touches")
        info = host.report(602, P.MATCH_PEER_LOST)
    check("... puis le match est annulé", info["result"] == dict(match=602, outcome=P.RESULT_VOID, how=0, delta=0))

    # Liaison directe : c'est l'annonce du jeu (MATCH_LINKED) qui dit au serveur qu'un joueur joue encore
    for g in (host, guest, host):
        g.report(604, P.MATCH_PLAYING, flags=P.MATCH_LINKED)
    for _ in range(3):  # le jeu de l'invité ne dit plus rien, l'hôte continue
        time.sleep(0.5)
        host.report(604, P.MATCH_PLAYING, 2, 0, P.MATCH_LINKED)
    info = host.report(604, P.MATCH_PEER_LOST, 2, 0, P.MATCH_LINKED)
    check("liaison directe, l'autre ne dit plus rien : il est forfait",
          info["result"]["match"] == 604 and info["result"]["how"] == P.HOW_PEER_FORFEIT)
    guest.hello()

    play(host, guest, 603)
    for _ in range(9):  # l'hôte se tait tout à fait (jeu fermé), l'invité reste
        time.sleep(0.5)
        info = guest.ask(P.PKT_STATE, b"")
    check("jeu fermé en plein match : forfait après le délai de silence",
          info["result"]["match"] == 603 and info["result"]["how"] == P.HOW_PEER_FORFEIT and info["code"] == "")


def test_takeover(port):
    """Serveur lancé avec --takeover 1."""
    host, guest = pair(port, 61, 62)
    code = host.ask(P.PKT_STATE, b"")["code"]
    play(host, guest, 701)
    for _ in range(3):  # le jeu de l'invité a planté
        time.sleep(0.5)
        host.ask(P.PKT_STATE, b"")
    back = Game(port, 63, guest.name, token=guest.token)  # relancé : nouvel identifiant, même compte
    info = back.hello()
    check("le jeu relancé retrouve son salon classé sans rien demander",
          info["code"] == code and info["role"] == P.ROLE_GUEST and info["ranked"])
    back.report(701, P.MATCH_PLAYING)
    host.match(P.PKT_SNAP, b"suite")
    check("le match continue vers le jeu relancé", back.recv(P.PKT_SNAP) is not None)
    host.report(701, P.MATCH_FINISHED, 1, 1)
    info = back.report(701, P.MATCH_FINISHED, 1, 1)
    check("match nul compté : Elo inchangé entre deux joueurs à 400",
          info["result"]["outcome"] == P.RESULT_RATED and info["result"]["delta"] == 0 and info["games"] == 1)

    play(host, back, 702)
    for _ in range(3):  # cette fois c'est le jeu de l'hôte qui plante
        time.sleep(0.5)
        back.ask(P.PKT_STATE, b"")
    host2 = Game(port, 64, host.name, token=host.token)
    info = host2.hello()
    check("hôte relancé en plein match : il retrouve le salon, mais le match est perdu par forfait",
          info["code"] == code and info["role"] == P.ROLE_HOST and info["result"]["how"] == P.HOW_MY_FORFEIT)


def test_persist(port):
    a = Game(port, 71, "Alice", token="jeton%027d" % 41)  # le compte d'Alice du test « partie classée »
    info = a.hello()
    check("serveur relancé : l'Elo et les matchs du compte sont gardés (%d Elo, %d matchs)" % (info["elo"], info["games"]),
          info["games"] == SAVED["games"] == 4 and info["elo"] == SAVED["elo"])
    check("le classement aussi", a.top()["total"] >= 2)


def test_solo(port):
    a = Game(port, 81, "Solo", token="jeton%027d" % 81)
    a.hello()  # le compte existe

    def send(token, record, version=P.SOLO_VERSION):
        a.sock.sendto(P.make_solo(token, record, version), a.server)
        time.sleep(0.3)

    def solo():
        return db_one("SELECT solo_elo, solo_games, solo_wins, solo_draws, solo_losses, solo_peak FROM players"
                      " WHERE token = %s", (hashlib.sha256(a.token.encode("ascii")).hexdigest(),))

    check("compte neuf : pas d'Elo solo", solo() == (None, 0, 0, 0, 0, None))
    send(a.token, (1032, 25, 14, 3, 8, 1100))
    check("Elo solo enregistré", solo() == (1032, 25, 14, 3, 8, 1100))
    send(a.token, (1050, 26, 15, 3, 8, 1000))
    check("mis à jour, record jamais sous l'Elo", solo() == (1050, 26, 15, 3, 8, 1050))
    send(a.token, (5, 2, -1, 0, 0, 5))
    check("bilan négatif ignoré", solo()[0] == 1050)
    send(a.token, (1049, 25, 16, 3, 8, 1050))  # elo.dat retouché : V + N + D > matchs
    check("plus de résultats que de matchs : matchs recomptés", solo() == (1049, 27, 16, 3, 8, 1050))
    send(a.token, (1050, 26, 15, 3, 8, 1050))
    send(a.token, (900, 30, 15, 3, 8, 1100), version=99)
    check("autre version du paquet ignorée", solo()[0] == 1050)
    before = db_one("SELECT count(*) FROM players")[0]
    send("jeton%027d" % 82, (700, 3, 1, 1, 1, 700))
    check("jeton inconnu : pas de compte créé", db_one("SELECT count(*) FROM players")[0] == before)
    a.sock.sendto(P.make_solo(a.token, (1, 1, 1, 0, 0, 1))[:40], a.server)
    time.sleep(0.3)
    check("paquet trop court ignoré", solo()[0] == 1050)
    check("le serveur répond toujours", a.hello() is not None)


def same_prefix_tokens(count):
    """count jetons dont les empreintes commencent par les mêmes store.TAG_MIN caractères."""
    seen = {}
    for i in range(10 ** 7):
        token = "tag%029d" % i
        prefix = hashlib.sha256(token.encode("ascii")).hexdigest()[:store.TAG_MIN]
        seen.setdefault(prefix, []).append(token)
        if len(seen[prefix]) == count:
            return seen[prefix]
    raise SystemExit("pas de jetons au même début d'empreinte")


def test_tags(port):
    t1, t2, t3 = same_prefix_tokens(3)
    d1, d2, d3 = (hashlib.sha256(t.encode("ascii")).hexdigest() for t in (t1, t2, t3))
    yu = Game(port, 81, "yu", token=t1)
    check("le jeu reçoit son pseudo#tag : début de l'empreinte du jeton", yu.hello()["my_name"] == "yu#" + d1[:4] == yu.shown)
    info = Game(port, 82, "Yu", token=t2).hello()
    check("autre « yu » au même début d'empreinte : un caractère de plus", info["my_name"] == "Yu#" + d2[:5])
    check("reconnexion : le tag ne change pas", Game(port, 83, "yu", token=t1).hello()["my_name"] == "yu#" + d1[:4])
    info = Game(port, 84, "bob", token=t3).hello()
    check("pseudo libre : 4 caractères", info["my_name"] == "bob#" + d3[:4])
    info = Game(port, 85, "YU", token=t3).hello()
    check("passer de « bob » à « YU » : un tag libre pour ce pseudo (%s)" % info["my_name"],
          info["my_name"] == "YU#" + (d3[:5] if d3[:5] != d2[:5] else d3[:6]))
    with psycopg.connect(DB_URL) as conn:
        rows = conn.execute("SELECT lower(name), tag FROM players WHERE lower(name) = 'yu'").fetchall()
    check("en base : trois « yu », trois tags différents", len(rows) == 3 and len(set(rows)) == 3)
    try:
        with psycopg.connect(DB_URL, autocommit=True) as conn:
            conn.execute("UPDATE players SET tag = %s WHERE token = %s", (d1[:4], d3))
        check("en base : un tag pris deux fois pour un même pseudo est refusé", False)
    except psycopg.errors.UniqueViolation:
        check("en base : un tag pris deux fois pour un même pseudo est refusé", True)


# ------------------------------------------------------------------ matchs enregistrés : salon privé, tactiques, statistiques

TACTIC_A = "BETON;LIBERO,STOPPEUR,DEFENSEUR,DEFENSEUR,MILIEU,PIVOT;200/230,180/500,200/780,440/390,410/500,440/610;-;-;-"


def team_stats(shots, goals, slot_roles=True, origin=False):
    """Statistiques d'une équipe, comme les enverrait le jeu de l'hôte (protocol.read_match_stats). origin : jeu
    d'origine (mod v13), les joueurs 4 à 6 attaquants pour le moteur, les autres défenseurs."""
    players = [dict(number=n, slot=(n - 1 if slot_roles or origin else -1) if n else -1, goals=1 if n == 5 and goals else 0,
                    shots=2 if n == 5 else 0, passes=4, passes_ok=3, recoveries=1, distance=900 + n,
                    depth=0.1 if n == 0 else 0.5, lateral=0.5,
                    origin_role=(P.ORIGIN_ROLES[1] if n >= 4 else P.ORIGIN_ROLES[0]) if origin and n else None)
               for n in range(7)]
    return dict(shots=shots, possession=55, passes_ok=21, passes=28, recoveries=9, saves=2, supers=1, super_types=4,
                max_deficit=0, goals=[dict(minute=10 + 20 * i, number=5, own_goal=False, head=i == 0) for i in range(goals)],
                super_events=[dict(minute=33, type=2)],
                shot_events=[dict(minute=10, number=5, depth=0.8, lateral=0.4, result="goal", head=True),
                       dict(minute=50, number=3, depth=0.6, lateral=0.7, result="saved")],
                players=players, heatmap=[i % 256 for i in range(96)], ball_heatmap=[255 - i for i in range(96)])


def send_stats(game, match_id, teams, golden=False):
    t = teams
    game.seq += 1
    game.sock.sendto(P.make_lobby(P.PKT_MATCH_STATS, game.client_id, game.seq, P.make_match_stats(match_id, t, golden),
                                  game.secret), game.server)


def send_live(game, match_id, teams, minute, half=0):
    game.seq += 1
    game.sock.sendto(P.make_lobby(P.PKT_MATCH_LIVE, game.client_id, game.seq, P.make_match_live(match_id, teams, minute, half),
                                  game.secret), game.server)


def db_one(sql, params=()):
    with psycopg.connect(DB_URL) as conn:
        return conn.execute(sql, params).fetchone()


def db_all(sql, params=()):
    with psycopg.connect(DB_URL) as conn:
        return conn.execute(sql, params).fetchall()


def test_private(port):
    a = Game(port, 101, "Alice", token="jeton%027d" % 101)
    b = Game(port, 102, "Bob", token="jeton%027d" % 102)
    c = Game(port, 103, "Sans compte", token="court")  # jeton refusé : pas de compte
    for g in (a, b, c):
        g.hello()
    check("le serveur écrit son état dans la base (server_status)", db_one("SELECT online FROM server_status") is not None)
    code = a.ask(P.PKT_CREATE)["code"]
    b.ask(P.PKT_JOIN, P.put_string(code))
    teams = (7, 0, 12, 1)
    a.ask(P.PKT_STATE, P.make_state(True, True, 7, 0, TACTIC_A, level=3, half=120, match_id=601, teams=teams))
    b.ask(P.PKT_STATE, P.make_state(True, False, 12, 1, "ORIGINE", level=3, half=120, match_id=601, teams=teams))
    play(a, b, 601)
    a.report(601, P.MATCH_PLAYING, 2, 1)
    send_live(b, 601, [team_stats(99, 9), team_stats(99, 9)], 80)  # l'invité ne simule pas : ignoré
    send_live(a, 601, [team_stats(5, 2), team_stats(3, 1, origin=True)], 61, 1)
    time.sleep(3.5)  # le serveur écrit le direct toutes les 3 s
    live = db_one("SELECT key, kind, host_name, guest_name, host_animal, guest_animal, score_host, score_guest, minute,"
                  " half, ended, stats FROM live_matches WHERE key = %s", ("%s-601" % code,))
    check("direct : match en cours dans live_matches, 2-1 à la 61e, statistiques de l'hôte sans heatmaps",
          live is not None and live[1:11] == ("private", "Alice", "Bob", 7, 12, 2, 1, 61, 1, False)
          and live[11]["teams"][0]["shots"] == 5 and "heatmap" not in live[11]["teams"][0]
          and len(live[11]["teams"][0]["goals"]) == 2)
    send_stats(b, 601, [team_stats(99, 9), team_stats(99, 9)])  # l'invité ne simule pas : ignoré
    send_stats(a, 601, [team_stats(7, 3), team_stats(4, 1, origin=True)], golden=True)
    a.report(601, P.MATCH_FINISHED, 3, 1)
    info = b.report(601, P.MATCH_FINISHED, 3, 1)
    check("salon privé : les deux jeux annoncent 3-1, le match est tranché sans Elo",
          info["result"]["match"] == 601 and info["result"]["outcome"] == P.RESULT_VOID and info["elo"] == 400
          and info["games"] == 0)
    m = db_one("SELECT id, kind, rated, outcome, score_host, score_guest, stadium, half_seconds, golden_goal, has_stats,"
               " room_code FROM matches WHERE room_code = %s ORDER BY id", (code,))
    check("... et enregistré : salon privé, 3-1, stade 3, mi-temps 120 s, but en or, statistiques",
          m is not None and m[1:] == ("private", False, "played", 3, 1, 3, 120, True, True, code))
    rows = db_all("SELECT side, name, animal, clothes, goals, result, elo_before, scheme, roles, layouts, shots"
                  " FROM match_players WHERE match_id = %s ORDER BY side", (m[0],))
    check("équipes de l'hôte : Alice (7, tenue 0) gagne, Bob (12, tenue 1) perd, sans Elo",
          [r[:7] for r in rows] == [(0, "Alice", 7, 0, 3, "W", None), (1, "Bob", 12, 1, 1, "L", None)])
    check("tactique de l'hôte lue : schéma, rôles, placement de jeu",
          rows[0][7] == "BETON" and rows[0][8][0] == "LIBERO" and rows[0][8][5] == "PIVOT"
          and rows[0][9]["play"][0] == [0.2, 0.23] and rows[0][9]["kickoff"] is None)
    check("tactique de l'invité : jeu d'origine, sans rôles", rows[1][7] == "ORIGINE" and rows[1][8] is None)
    check("les statistiques sont celles de l'hôte, pas celles de l'invité", rows[0][10] == 7 and rows[1][10] == 4)
    fb = db_all("SELECT side, number, slot, role, goals, distance FROM match_footballers WHERE match_id = %s"
                " ORDER BY side, number", (m[0],))
    check("7 joueurs par équipe, avec le rôle de leur place (gardien sans rôle)",
          len(fb) == 14 and fb[0][2:4] == (-1, None) and fb[1][2:4] == (0, "LIBERO") and fb[6][2:4] == (5, "PIVOT")
          and fb[5][4] == 1 and fb[7][3] is None)
    check("jeu d'origine : place par points d'apparition, défenseur ou attaquant du moteur",
          fb[8][2:4] == (0, "ORIGINE_DEF") and fb[11][2:4] == (3, "ORIGINE_ATT") and fb[13][2:4] == (5, "ORIGINE_ATT"))
    time.sleep(3.5)
    live = db_one("SELECT ended, outcome, match_id, score_host, score_guest FROM live_matches WHERE key = %s",
                  ("%s-601" % code,))
    check("direct : le match fini y reste, avec son issue et son numéro dans matches", live == (True, "played", m[0], 3, 1))
    ev = db_all("SELECT kind, side, minute, result FROM match_events WHERE match_id = %s ORDER BY seq", (m[0],))
    kinds = [e[0] for e in ev]
    check("fil du match : 4 buts, 2 supers, 4 tirs (%d événements)" % len(ev),
          kinds.count("goal") == 4 and kinds.count("super") == 2 and kinds.count("shot") == 4)
    heads = db_all("SELECT kind, head FROM match_events WHERE match_id = %s AND kind IN ('goal', 'shot') ORDER BY seq", (m[0],))
    check("têtes : 1 but et 1 tir de la tête par équipe qui marque, les autres du pied (%s)" % heads,
          sum(1 for k, h in heads if k == "goal" and h) == 2 and sum(1 for k, h in heads if k == "shot" and h) == 2
          and all(h is not None for k, h in heads))
    heat = db_one("SELECT heatmap, ball_heatmap, heat_depth, heat_lateral FROM match_players WHERE match_id = %s AND side = 0",
                  (m[0],))
    check("heatmaps 12 x 8 gardées", len(heat[0]) == 96 and heat[0][5] == 5 and heat[1][0] == 255 and heat[2:] == (12, 8))

    # statistiques arrivées après la fin
    play(a, b, 602)
    a.report(602, P.MATCH_FINISHED, 0, 0)
    b.report(602, P.MATCH_FINISHED, 0, 0)
    check("match nul sans statistiques : enregistré",
          db_one("SELECT has_stats FROM matches WHERE room_code = %s ORDER BY id DESC", (code,)) == (False,))
    send_stats(a, 602, [team_stats(2, 0), team_stats(3, 0)])
    send_stats(a, 602, [team_stats(50, 0), team_stats(50, 0)])  # redites : la première seule compte
    a.ask(P.PKT_STATE, b"")
    m2 = db_one("SELECT id, has_stats FROM matches WHERE room_code = %s ORDER BY id DESC", (code,))
    check("... les statistiques arrivées juste après sont ajoutées au match",
          m2[1] and db_one("SELECT shots FROM match_players WHERE match_id = %s AND side = 1", (m2[0],)) == (3,))

    # forfait dans un salon privé
    play(a, b, 603)
    a.report(603, P.MATCH_PLAYING, 2, 0)
    b.report(603, P.MATCH_PLAYING, 2, 0)
    send_live(a, 603, [team_stats(6, 2), team_stats(1, 0)], 47)
    a.ask(P.PKT_STATE, b"")  # le direct est arrivé avant le départ de l'invité
    b.ask(P.PKT_LEAVE)
    m3 = db_one("SELECT outcome, forfeit_side, rated, has_stats, id FROM matches WHERE room_code = %s ORDER BY id DESC",
                (code,))
    check("l'invité quitte le match : forfait enregistré, toujours sans Elo", m3[:4] == ("forfeit", 1, False, False))
    # le jeu de l'hôte reçoit l'issue et n'envoie jamais ses statistiques : celles du direct les remplacent
    time.sleep(rooms.STATS_WAIT + 1.5)
    check("... sans statistiques de l'hôte, celles du dernier direct sont enregistrées après %d s" % rooms.STATS_WAIT,
          db_one("SELECT has_stats FROM matches WHERE id = %s", (m3[4],)) == (True,)
          and db_one("SELECT shots FROM match_players WHERE match_id = %s AND side = 0", (m3[4],)) == (6,))
    check("... et Bob n'a toujours aucun match classé", b.hello()["games"] == 0)

    check("... et le salon ferme aussi pour l'hôte", a.ask(P.PKT_STATE, b"")["code"] == "")

    # un invité sans compte
    code = a.ask(P.PKT_CREATE)["code"]
    c.ask(P.PKT_JOIN, P.put_string(code))
    c.ask(P.PKT_STATE, P.make_state(True, False, 3, 0, "", match_id=604, teams=(7, 0, 3, 0)))
    play(a, c, 604)
    a.report(604, P.MATCH_FINISHED, 1, 1)
    c.report(604, P.MATCH_FINISHED, 1, 1)
    row = db_one("SELECT mp.player_id, mp.name, mp.animal, mp.result FROM match_players mp JOIN matches m ON m.id = mp.match_id"
                 " WHERE m.room_code = %s AND mp.side = 1 ORDER BY m.id DESC", (code,))
    check("un invité sans compte est enregistré par son nom", row == (None, "Sans compte", 3, "D"))

    ranked = db_all("SELECT mp.elo_before, mp.elo_after, mp.delta FROM match_players mp JOIN matches m ON m.id = mp.match_id"
                    " WHERE m.kind = 'ranked' AND m.rated")
    check("les parties classées des tests précédents ont leur Elo avant et après (%d lignes)" % len(ranked),
          len(ranked) >= 8 and all(r[1] - r[0] == r[2] for r in ranked))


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


# ------------------------------------------------------------------ ligue en ligne

LEAGUE_SETTINGS = dict(qualifiers=4, reset=False, points_win=3, points_draw=1, form=2.0, goals_per_minute=0.2,
                       home_bonus=0.1, strength_effect=0.08, delay=40, half=4)  # délai : 40 « minutes » = 2 s (--league-minute 0.05)
RATINGS14 = [91.5, 88.0, 93.25, 86.0, 90.0, 89.5, 92.0, 87.25, 90.75, 88.5, 94.0, 85.5, 91.0, 89.0, 90.5, 87.5]  # 16 équipes depuis la 3.0
LEAGUE_SAVED = {}


def read_save(v):
    """La sauvegarde d'une ligue (ModLeague.Save) en dictionnaire : de quoi trouver les matchs."""
    p = [0]

    def get(k=1):
        out = v[p[0]:p[0] + k]
        p[0] += k
        return out if k > 1 else out[0]
    d = dict(version=get(), points=get(2), reset=get(), qualifiers=get(), teams=get(), player=get(), phase=get(),
             round=get(), rounds=get(), day=get(), champion=get())
    get(3 * d["teams"])
    d["fixtures"] = [get(6) for _ in range(get())]
    d["seed"] = [get() for _ in range(get())]
    d["matches"] = [get(11) for _ in range(get())]
    if p[0] != len(v):
        raise ValueError("sauvegarde de ligue mal formée")
    return d


def key_sides(save, key):
    """(équipe qui reçoit, invitée) du match de cette clé."""
    if key < 10000:
        f = save["fixtures"][key]
        return f[1], f[2]
    m = save["matches"][key - 10000]
    return (m[6], m[7]) if m[10] & 1 else (m[7], m[6])


def league_sync(game, known=0):
    return game.league(P.LG_SYNC, known)["league"]


def test_league(port):
    a, b, c = Game(port, 81, "Alice"), Game(port, 82, "Bob"), Game(port, 83, "Chloé")
    nobody = Game(port, 84, "Sans compte", token="court")
    for g in (a, b, c, nobody):
        g.hello()
    check("pas de ligue au départ", league_sync(a) is None)
    check("sans code et sans ligue ouverte : refusé", c.league(P.LG_JOIN, code="", animal=7)["error"] == P.LGE_UNKNOWN)
    check("sans compte : pas de ligue",
          nobody.league(P.LG_CREATE, settings=LEAGUE_SETTINGS, animal=3, ratings=RATINGS14)["error"] == P.LGE_NO_ACCOUNT)
    check("notes illisibles refusées",
          a.league(P.LG_CREATE, settings=LEAGUE_SETTINGS, animal=3, ratings=RATINGS14[:5])["error"] == P.LGE_BAD)
    info = a.league(P.LG_CREATE, settings=LEAGUE_SETTINGS, animal=3, clothes=1, ratings=RATINGS14)
    lg = info["league"]
    check("ligue créée (code %s), Alice en est la créatrice, pas encore lancée" % lg["code"],
          info["error"] == P.LGE_NONE and lg["code"] == "LIGA" and lg["flags"] == P.LGF_OWNER and len(lg["members"]) == 1
          and lg["members"][0]["animal"] == 3 and lg["members"][0]["clothes"] == 1 and lg["state"] is None)
    check("créer deux fois rend la même ligue",
          a.league(P.LG_CREATE, settings=LEAGUE_SETTINGS, animal=3, ratings=RATINGS14)["league"]["code"] == "LIGA")
    check("code inconnu", c.league(P.LG_JOIN, code="ZZZZ", animal=7)["error"] == P.LGE_UNKNOWN)
    info = b.league(P.LG_JOIN, code="liga", animal=3)
    check("Bob entre avec le code en minuscules ; équipe 3 déjà prise : il reçoit la première libre (0)",
          info["error"] == P.LGE_TEAM_TAKEN and [m["animal"] for m in info["league"]["members"]] == [3, 0])
    check("Bob ne peut pas prendre l'équipe d'Alice", b.league(P.LG_TEAM, animal=3)["error"] == P.LGE_TEAM_TAKEN)
    info = b.league(P.LG_TEAM, animal=5, clothes=2)
    check("Bob prend l'équipe 5", info["error"] == P.LGE_NONE and info["league"]["members"][1]["animal"] == 5)
    info = c.league(P.LG_JOIN, code="", animal=7)
    check("Chloé entre sans code dans la dernière ligue ouverte",
          info["error"] == P.LGE_NONE and info["league"]["code"] == "LIGA")
    check("sans code une deuxième fois : rien ne change", c.league(P.LG_JOIN, code="", animal=7)["league"]["code"] == "LIGA")
    members = league_sync(a)["members"]
    check("Alice voit les trois joueurs connectés, elle-même marquée",
          len(members) == 3 and all(m["flags"] & P.LGM_ONLINE for m in members) and members[0]["flags"] & P.LGM_ME
          and members[0]["flags"] & P.LGM_OWNER and not members[1]["flags"] & P.LGM_ME)
    check("seule la créatrice lance la ligue", b.league(P.LG_START)["error"] == P.LGE_NOT_OWNER)
    c.league(P.LG_LEAVE)
    check("Chloé sort avant le départ", league_sync(c) is None and len(league_sync(a)["members"]) == 2)

    info = a.league(P.LG_START)
    lg = info["league"]
    save = read_save(lg["state"])
    check("ligue lancée : 16 équipes, 15 journées, l'état arrive avec Alice comme « joueur » (%d octets)" % lg["size"],
          lg["flags"] & P.LGF_STARTED and save["teams"] == 16 and save["rounds"] == 15 and save["player"] == 3 == lg["my_team"]
          and lg["size"] < 1400)
    check("délai de la journée annoncé", 0 <= lg["deadline"] <= 2)
    check("état déjà connu : pas renvoyé", league_sync(a, lg["version"])["state"] is None)
    check("Chloé ne peut plus entrer", c.league(P.LG_JOIN, code="LIGA", animal=7)["error"] == P.LGE_STARTED)
    check("sans code : la ligue lancée n'est plus ouverte", c.league(P.LG_JOIN, code="", animal=7)["error"] == P.LGE_UNKNOWN)
    lb = league_sync(b)
    check("Bob voit la ligue lancée, son équipe comme « joueur »", read_save(lb["state"])["player"] == 5 == lb["my_team"])

    players = {3: a, 5: b}
    met = False  # Alice et Bob se sont rencontrés
    rounds = 0
    deadline_tested = grace_tested = skip_tested = abandon_tested = False
    playoffs_played = []
    while True:
        la, lb = league_sync(a), league_sync(b)
        save = read_save(la["state"])
        if save["phase"] == 2:
            break
        rounds += 1
        check("la ligue avance (%d)" % rounds, rounds <= 40) if rounds > 40 else None
        keys = {3: la["my_key"], 5: lb["my_key"] if lb else -1}
        if keys[3] >= 0 and keys[3] == keys[5]:
            # Alice contre Bob : chacun demande à jouer, le serveur ouvre un salon classé, l'équipe qui reçoit en hôte
            key = keys[3]
            home, away = key_sides(save, key)
            check("un match entre joueurs n'est pas envoyé comme un match contre l'IA",
                  a.league(P.LG_RESULT, key=key, goals_host=1)["error"] == P.LGE_REFUSED)
            a.league(P.LG_PLAY, key=key)
            check("Bob voit qu'Alice l'attend", any(m["flags"] & P.LGM_WAITING for m in league_sync(b)["members"]))
            b.league(P.LG_PLAY, key=key)
            host, guest = players[home], players[away]
            ih, ig = host.ask(P.PKT_STATE, b""), guest.ask(P.PKT_STATE, b"")
            check("match de ligue entre joueurs : salon classé ouvert, l'équipe qui reçoit en hôte",
                  ih["code"] != "" and ih["code"] == ig["code"] and ih["ranked"] and ih["league"] and ig["league"]
                  and ih["role"] == P.ROLE_HOST and ig["role"] == P.ROLE_GUEST)
            gh, gg = (3, 1) if key < 10000 else (2, 1)
            play(host, guest, 7000 + rounds)
            if not met:
                check("match de ligue entre joueurs : dans la liste des matchs à regarder",
                      [(r["code"], r["league"]) for r in live(host)] == [(ih["code"], True)])
            host.report(7000 + rounds, P.MATCH_FINISHED, gh, gg)
            info = guest.report(7000 + rounds, P.MATCH_FINISHED, gh, gg)
            check("le match compte pour l'Elo en ligne", info["result"]["outcome"] == P.RESULT_RATED and info["elo"] != 400)
            after = read_save(league_sync(a)["state"])
            rec = after["fixtures"][key] if key < 10000 else after["matches"][key - 10000]
            check("... et pour la ligue : %d-%d enregistré" % (gh, gg),
                  rec[3:5] == [gh, gg] and rec[5] == 1 if key < 10000 else bool(rec[10] & 2))
            host.ask(P.PKT_LEAVE)
            met = True
            continue
        if not deadline_tested and save["phase"] == 0:
            # personne ne joue : la journée se ferme au bout du délai, les matchs des joueurs sont simulés
            deadline_tested = True
            time.sleep(3.2)
            after = read_save(league_sync(a)["state"])
            check("délai dépassé : la journée %d est fermée, les matchs des joueurs simulés" % (save["round"] + 1),
                  after["round"] > save["round"] and all(after["fixtures"][k][5] for k in keys.values() if k >= 0))
            continue
        if not grace_tested and save["phase"] == 0 and keys[3] >= 0 and keys[5] >= 0:
            # Alice a lancé son match contre l'IA : le délai l'épargne tant qu'elle joue
            grace_tested = True
            a.league(P.LG_PLAY, key=keys[3])
            b.league(P.LG_RESULT, key=keys[5], goals_host=2, goals_guest=2)
            time.sleep(2.6)
            mid = read_save(league_sync(a)["state"])
            check("délai dépassé pendant le match d'Alice : la journée attend son score", mid["round"] == save["round"])
            info = a.league(P.LG_RESULT, key=keys[3], goals_host=1, goals_guest=0)
            again = a.league(P.LG_RESULT, key=keys[3], goals_host=1, goals_guest=0)
            check("score reçu, journée fermée ; le même score redit n'est pas une erreur",
                  info["error"] == P.LGE_NONE and read_save(info["league"]["state"])["round"] == save["round"] + 1
                  and again["error"] == P.LGE_NONE)
            continue
        if not skip_tested:
            skip_tested = True
            check("seule la créatrice passe une journée", b.league(P.LG_SKIP)["error"] == P.LGE_NOT_OWNER)
            check("seule la créatrice déclare forfait un joueur", b.league(P.LG_FORFEIT, animal=3)["error"] == P.LGE_NOT_OWNER
                  and not league_sync(a)["members"][0]["flags"] & P.LGM_LEFT)
            info = a.league(P.LG_SKIP)
            after = read_save(info["league"]["state"])
            check("la créatrice passe la journée : ce qui reste est simulé",
                  (after["phase"], after["round"], after["day"]) != (save["phase"], save["round"], save["day"]))
            continue
        # (en ligue ou en playoffs : le calendrier est tiré au hasard, ils peuvent se rencontrer à la dernière journée)
        if met and not abandon_tested and save["phase"] in (0, 1):
            abandon_tested = True
            b.league(P.LG_LEAVE)
            check("Bob abandonne : il n'a plus de ligue", league_sync(b) is None)
            members = league_sync(a)["members"]
            check("Alice le voit parti ; l'IA joue son équipe", members[1]["flags"] & P.LGM_LEFT and len(members) == 2)
            check("Bob ne peut pas en créer une autre ici : le code imposé est pris",
                  b.league(P.LG_CREATE, settings=LEAGUE_SETTINGS, animal=1, ratings=RATINGS14)["error"] == P.LGE_LIMIT)
            del players[5]
            continue
        for team, game in players.items():
            key = keys[team]
            if key < 0:
                continue
            game.league(P.LG_PLAY, key=key)
            if key >= 10000:
                check("nul en playoffs : à rejouer",
                      game.league(P.LG_RESULT, key=key, goals_host=1, goals_guest=1)["error"] == P.LGE_REPLAY)
                playoffs_played.append(key)
            win = (2, 0) if key_sides(save, key)[0] == team else (0, 2)  # le joueur gagne toujours : il va en playoffs
            info = game.league(P.LG_RESULT, key=key, goals_host=win[0], goals_guest=win[1])
            if info["error"] != P.LGE_NONE:
                check("score contre l'IA accepté (erreur %d)" % info["error"], False)
    final = read_save(league_sync(a)["state"])
    check("ligue finie : un champion, tous les matchs joués", final["champion"] >= 0 and all(f[5] for f in final["fixtures"]))
    check("Alice, qui gagne tout, joue les playoffs (%d matchs) et finit championne" % len(playoffs_played),
          len(playoffs_played) >= 2 and final["champion"] == 3)
    check("Alice et Bob se sont rencontrés ; délai, épargne, « passer » et abandon vus",
          met and deadline_tested and grace_tested and skip_tested and abandon_tested)
    check("la ligue finie reste visible", league_sync(a)["flags"] & P.LGF_OVER)
    LEAGUE_SAVED["version"] = league_sync(a)["version"]


def test_league_persist(port):
    a = Game(port, 91, "Alice", token="jeton%027d" % 81)
    a.hello()
    lg = league_sync(a)
    check("serveur relancé : la ligue est gardée, dans la même version",
          lg is not None and lg["version"] == LEAGUE_SAVED["version"] and lg["flags"] & P.LGF_OVER
          and read_save(lg["state"])["champion"] >= 0)
    a.league(P.LG_LEAVE)
    check("Alice quitte la ligue finie", league_sync(a) is None)


# ------------------------------------------------------------------ tournoi en ligne (cups.py), à 4 joueurs

CUP_ARGS = ["--cup-code", "COUP", "--cup-size", "4", "--cup-minute", "0.05"]  # délai de 40 « minutes » = 2 s
CUP_SAVED = {}


def cup_sync(game):
    return game.cup(P.CP_SYNC)["cup"]


def cup_room_match(games, key, match_id, gh, gg):
    """Les deux joueurs du match cliquent « jouer » : salon classé, le match se joue, score gh-gg (hôte, invité).
    Renvoie la réponse PKT_INFO de l'invité à la fin du match."""
    c = cup_sync(games[0])
    m = c["matches"][key]
    host, guest = games[m["a"]], games[m["b"]]
    host.cup(P.CP_PLAY, key=key)
    check("l'autre voit que %s l'attend" % host.name,
          any(x["flags"] & P.LGM_WAITING for x in cup_sync(guest)["members"]))
    guest.cup(P.CP_PLAY, key=key)
    ih, ig = host.ask(P.PKT_STATE, b""), guest.ask(P.PKT_STATE, b"")
    check("match de tournoi : salon classé ouvert, le premier nommé en hôte, drapeaux ligue + tournoi",
          ih["code"] != "" and ih["code"] == ig["code"] and ih["ranked"] and ih["league"] and ih["cup"] and ig["cup"]
          and ih["role"] == P.ROLE_HOST and ig["role"] == P.ROLE_GUEST)
    play(host, guest, match_id)
    host.report(match_id, P.MATCH_FINISHED, gh, gg)
    info = guest.report(match_id, P.MATCH_FINISHED, gh, gg)
    host.ask(P.PKT_LEAVE)
    guest.ask(P.PKT_LEAVE)
    return info


def test_cup(port):
    games = [Game(port, 121 + i, name) for i, name in enumerate(("Alice", "Bob", "Chloé", "David"))]
    extra = Game(port, 125, "Eve")
    for g in games + [extra]:
        g.hello()
    a = games[0]
    check("pas de tournoi au départ", cup_sync(a) is None)
    check("délai trop long refusé", a.cup(P.CP_CREATE, delay=99999)["error"] == P.LGE_BAD)
    info = a.cup(P.CP_CREATE, delay=40, half=3)
    c = info["cup"]
    check("tournoi créé (code %s), Alice créatrice, 4 places" % c["code"],
          info["error"] == P.LGE_NONE and c["code"] == "COUP" and c["flags"] == P.LGF_OWNER and c["size"] == 4
          and c["half"] == 3 and c["delay"] == 40 and len(c["members"]) == 1 and c["round"] == -1)
    check("lancer seule : refusé (il faut le tournoi complet)", a.cup(P.CP_START)["error"] == P.LGE_NOT_FULL)
    check("Bob entre sans code", games[1].cup(P.CP_JOIN, code="")["cup"]["code"] == "COUP")
    for g in games[2:]:
        check("%s entre avec le code" % g.name, g.cup(P.CP_JOIN, code="coup")["error"] == P.LGE_NONE)
    check("tournoi complet : Eve refusée", extra.cup(P.CP_JOIN, code="COUP")["error"] == P.LGE_FULL)
    check("seule la créatrice lance", games[1].cup(P.CP_START)["error"] == P.LGE_NOT_OWNER)
    info = a.cup(P.CP_START)
    c = info["cup"]
    check("tournoi lancé : 1 poule de 4, 2 matchs au premier tour, 4 tours, délai annoncé (%d octets)" % c["bytes"],
          c["flags"] & P.LGF_STARTED and c["round"] == 0 and c["rounds"] == 4 and len(c["matches"]) == 6
          and all(m["group"] == 0 for m in c["members"]) and 0 <= c["deadline"] <= 2 and c["my_key"] >= 0)
    check("Eve ne peut plus entrer", extra.cup(P.CP_JOIN, code="COUP")["error"] == P.LGE_STARTED)

    # tour 1 : le match d'Alice se joue dans un salon ; l'autre, personne ne clique « jouer » : forfait des deux au délai
    k1 = c["my_key"]
    k2 = next(k for k, m in enumerate(c["matches"]) if m["round"] == 0 and k != k1)
    m1 = c["matches"][k1]
    info = cup_room_match(games, k1, 9001, 2, 1)
    check("le match compte pour l'Elo en ligne", info["result"]["outcome"] == P.RESULT_RATED)
    c = cup_sync(a)
    check("... et pour le tournoi : 2-1", c["matches"][k1]["state"] == 1 and (c["matches"][k1]["ga"], c["matches"][k1]["gb"]) == (2, 1)
          and c["members"][m1["a"]]["pts"] == 3 and c["round"] == 0)
    time.sleep(2.6)
    c = cup_sync(a)
    check("délai dépassé : forfait des deux sur le match où personne n'a cliqué, tour suivant",
          c["matches"][k2]["state"] == 4 and c["round"] == 1)

    # tour 2 : un joueur de chaque match clique « jouer », l'autre pas : il gagne 3-0 au délai
    clicked = []
    for k, m in enumerate(c["matches"]):
        if m["round"] == 1:
            games[m["b"]].cup(P.CP_PLAY, key=k)
            clicked.append((k, m["b"]))
    time.sleep(2.6)
    c = cup_sync(a)
    check("délai dépassé : celui qui a cliqué « jouer » gagne 3-0",
          all(c["matches"][k]["state"] == 2 and c["matches"][k]["gb"] == 3 for k, _ in clicked) and c["round"] == 2)

    # tour 3 : la créatrice passe le tour (personne n'a cliqué : forfaits des deux)
    check("seule la créatrice passe un tour", games[1].cup(P.CP_SKIP)["error"] == P.LGE_NOT_OWNER)
    c = a.cup(P.CP_SKIP)["cup"]
    check("tour passé : la finale est ouverte entre les deux premiers", c["round"] == 3 and len(c["matches"]) == 7
          and {c["matches"][6]["a"], c["matches"][6]["b"]} == {i for i, m in enumerate(c["members"]) if m["rank"] in (0, 1)})
    fin = c["matches"][6]
    info = cup_room_match(games, 6, 9002, 1, 1)
    c = cup_sync(a)
    check("finale nulle (match interrompu) : à rejouer", c["matches"][6]["state"] == 0 and c["round"] == 3)
    cup_room_match(games, 6, 9003, 0, 2)
    c = cup_sync(a)
    check("finale jouée : tournoi fini, champion %s" % games[fin["b"]].name,
          c["flags"] & P.LGF_OVER and c["champion"] == fin["b"] and c["my_key"] == -1 and c["deadline"] == -1)
    check("le match de tournoi est enregistré dans la base (genre cup)",
          db_one("SELECT count(*) FROM matches WHERE kind = 'cup'")[0] == 3)
    CUP_SAVED["version"] = c["version"]


def test_cup_persist(port):
    a = Game(port, 131, "Alice", token="jeton%027d" % 121)
    a.hello()
    c = cup_sync(a)
    check("serveur relancé : le tournoi fini est gardé", c is not None and c["version"] == CUP_SAVED["version"]
          and c["flags"] & P.LGF_OVER)
    a.cup(P.CP_LEAVE)
    check("Alice quitte le tournoi fini", cup_sync(a) is None)
    b = Game(port, 132, "Bob", token="jeton%027d" % 122)
    b.hello()
    c = cup_sync(b)
    check("Bob le voit encore, Alice partie", c is not None and c["members"][0]["flags"] & P.LGM_LEFT)


# ------------------------------------------------------------------ sans réseau : file d'attente par Elo, adresses

def fake_session(lobby, n, elo, addr=None, version=MOD_VERSION):
    player = types.SimpleNamespace(id=n, elo=elo, games=0, name="j%d" % n)
    return lobby.hello(n, addr or ("127.0.0.1", 1000 + n), "j%d" % n, version, lobby.now, player, "jeton",
                       ("192.168.1.%d" % n, 5000))


def quiet_lobby(**options):
    return rooms.Lobby(queue_stale=1e9, timeout=1e9, rng=random.Random(1), **options)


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


# ------------------------------------------------------------------ sécurité : secret de session, amplification, limites

def test_security(port):
    a, b = Game(port, 201, "Alice"), Game(port, 202, "Bob")
    a.hello()
    b.hello()
    check("chaque jeu reçoit son secret de session", a.secret != 0 and b.secret != 0 and a.secret != b.secret)
    code = a.ask(P.PKT_CREATE)["code"]
    b.ask(P.PKT_JOIN, P.put_string(code))
    a.ask(P.PKT_STATE, b"")

    pirate = Game(port, 202, "Pirate")  # connaît l'identifiant du jeu de Bob, pas son secret
    info = pirate.ask(P.PKT_LEAVE)
    check("l'identifiant d'un autre jeu sans son secret : « jeu inconnu »", info and info["status"] == P.STATUS_UNKNOWN)
    check("... et Bob est toujours dans le salon", b.ask(P.PKT_STATE, b"")["members"] == 2)
    pirate.secret = b.secret
    info = pirate.ask(P.PKT_LEAVE)
    check("le bon secret depuis une autre adresse : refusé aussi",
          info["status"] == P.STATUS_UNKNOWN and b.ask(P.PKT_STATE, b"")["members"] == 2)
    pirate.secret = 0
    check("bonjour avec l'identifiant de Bob sans son secret : pas de réponse", pirate.hello() is None)
    pirate.secret = 12345
    check("... ni avec un faux secret", pirate.hello() is None)
    info = b.ask(P.PKT_STATE, b"")
    check("Bob garde son adresse, son secret et son salon", info["status"] == P.STATUS_OK and info["members"] == 2)
    a.match(P.PKT_SNAP, b"pour Bob")
    check("les paquets du match vont toujours chez Bob", b.recv(P.PKT_SNAP) is not None)
    check("... jamais chez le pirate", pirate.recv(P.PKT_SNAP) is None)

    # Bob n'a pas reçu la réponse à son premier bonjour : il le redit sans secret, depuis la même adresse
    secret = b.secret
    b.secret = 0
    info = b.hello()
    check("bonjour redit sans secret depuis l'adresse du jeu : le même secret est redonné",
          info["status"] == P.STATUS_OK and b.secret == secret and info["code"] == code)

    # Amplification : des paquets courts (adresse usurpée) n'ont pas de réponse, les autres jamais plus grosse
    top = struct.pack(">IBiiI", P.MAGIC, P.PKT_TOP, 202, 1, b.secret)
    pirate.sock.sendto(top, pirate.server)
    check("paquet pas complété à %d octets : ignoré" % P.LOBBY_MIN_SIZE, pirate.recv(P.PKT_INFO) is None)
    hello = P.make_hello(301, 1, "Court", MOD_VERSION, "jeton%027d" % 301)[:40]
    pirate.sock.sendto(hello, pirate.server)
    check("bonjour pas complété : ignoré", pirate.recv(P.PKT_INFO) is None and pirate.recv(P.PKT_RANKS) is None)
    pirate.sock.sendto(P.pad(top), pirate.server)
    data = pirate.recv(P.PKT_INFO)
    check("le classement ne part qu'à l'adresse du jeu ; ailleurs, une réponse pas plus grosse que la demande",
          data is not None and len(data) <= P.LOBBY_MIN_SIZE and pirate.recv(P.PKT_RANKS) is None)
    shown = "N" * store.NAME_MAX + "#" + "f" * (store.TAG_MIN + 2)  # pseudo#tag (tag allongé : pseudos en double)
    biggest = P.make_info(2 ** 31 - 1, P.STATUS_OK, "ABCD", P.ROLE_GUEST, 2, shown, flags=7, elo=3000,
                          games=9999, peer_elo=3000, online=9999, key=1, peer_addr=("1.2.3.4", 5), peer_local=("1.2.3.4", 5),
                          queue_range=9999, secret=2 ** 32 - 1, peer2_name=shown, rules_rev=0xFFFF, my_name=shown,
                          countdown=90, notice=(2 ** 32 - 1, P.NOTICE_DODGED, -50, 10))
    check("la plus grosse réponse à un bonjour (%d octets) tient dans un bonjour complété" % len(biggest),
          len(biggest) <= P.LOBBY_MIN_SIZE)


def test_limits(port):
    """Serveur lancé avec --ip-sessions 4 --ip-rate 20 --ip-hello 1 ; la sonde de start_server compte pour un jeu."""
    g = Game(port, 401, "Alice")
    g.hello()
    for _ in range(200):
        g.seq += 1
        g.sock.sendto(P.make_lobby(P.PKT_TOP, g.client_id, g.seq, secret=g.secret), g.server)
    got = 0
    while g.recv(P.PKT_RANKS) is not None:
        got += 1
    check("200 paquets d'un coup depuis une adresse IP : %d servis (20 par seconde, 40 d'un coup)" % got, 20 <= got <= 60)
    time.sleep(2.5)

    games = [Game(port, 410 + i, "J%d" % i) for i in range(15)]
    for x in games:
        x.seq += 1
        x.sock.sendto(P.make_hello(x.client_id, x.seq, x.name, MOD_VERSION, x.token, crcs=CRCS), x.server)
    replies = [x.recv(P.PKT_INFO) for x in games]
    infos = [games[i].info(d) for i, d in enumerate(replies) if d is not None]
    ok = sum(1 for i in infos if i["status"] == P.STATUS_OK)
    busy = sum(1 for i in infos if i["status"] == P.STATUS_BUSY)
    check("15 nouveaux jeux d'un coup depuis une adresse IP : 2 acceptés (4 au plus avec la sonde et Alice), %d « serveur plein »"
          % busy, ok == 2 and busy >= 5)
    check("le refus n'est jamais plus gros que la demande", all(len(d) <= P.LOBBY_MIN_SIZE for d in replies if d))


def test_hello_rate(port):
    """Serveur lancé avec --ip-hello 1 : un nouveau jeu par seconde et par adresse IP, dix d'un coup."""
    games = [Game(port, 500 + i, "J%d" % i) for i in range(20)]
    for x in games:
        x.seq += 1
        x.sock.sendto(P.make_hello(x.client_id, x.seq, x.name, MOD_VERSION, x.token, crcs=CRCS), x.server)
    ok = sum(1 for x in games if x.recv(P.PKT_INFO) is not None)
    check("20 nouveaux comptes d'un coup depuis une adresse IP : %d acceptés (la base n'est pas inondée)" % ok, 7 <= ok <= 12)


# ------------------------------------------------------------------ spectateurs

def live(game):
    """La liste des matchs qu'on peut regarder (PKT_LIVE)."""
    game.seq += 1
    game.sock.sendto(P.make_lobby(P.PKT_LIVE, game.client_id, game.seq, secret=game.secret), game.server)
    data = game.recv(P.PKT_LIVE_LIST)
    return P.read_live_list(data) if data else None


def spectate(game, code, ready=0):
    return game.ask(P.PKT_SPECTATE, P.make_spectate(code, ready))


def test_spectators(port):
    """Serveur lancé avec --max-spectators 2."""
    host, guest = pair(port, 701, 702, "Hugo", "Gina")
    s1, s2, s3 = Game(port, 703, "Sam"), Game(port, 704, "Sid"), Game(port, 705, "Sue")
    old = Game(port, 706, "Vieux", mod_version=MOD_VERSION - 1)
    friend, friend2 = Game(port, 707, "Ami"), Game(port, 708, "Ami2")
    for x in (s1, s2, s3, old, friend, friend2):
        x.hello()
    code = host.ask(P.PKT_STATE, b"")["code"]

    check("partie classée pas encore commencée : absente de la liste", live(s1) == [])
    play(host, guest, 1)
    host.ask(P.PKT_STATE, P.make_state(host=True, animal=7, level=3, half=60, match_id=1, teams=(7, 0, 12, 1)))
    host.report(1, P.MATCH_PLAYING, 2, 1)
    rows = live(s1)
    check("match classé en cours : dans la liste, avec noms, équipes et score",
          len(rows) == 1 and rows[0]["code"] == code and rows[0]["host"] == host.shown and rows[0]["guest"] == guest.shown
          and rows[0]["host_animal"] == 7 and rows[0]["guest_animal"] == 12
          and (rows[0]["score_host"], rows[0]["score_guest"]) == (2, 1) and not rows[0]["league"])

    # salon privé entre amis : ni dans la liste, ni regardable avec son code
    private = friend.ask(P.PKT_CREATE)["code"]
    friend2.ask(P.PKT_JOIN, P.put_string(private))
    play(friend, friend2, 1)
    check("salon privé en match : absent de la liste", [r["code"] for r in live(s1)] == [code])
    check("salon privé : on ne le regarde pas, même avec son code",
          spectate(s1, private)["join_error"] == P.JOIN_UNKNOWN and s1.ask(P.PKT_STATE, b"")["role"] == P.ROLE_NONE)
    check("code inconnu : refusé", spectate(s1, "ZZZZ")["join_error"] == P.JOIN_UNKNOWN)
    check("un joueur ne regarde pas son propre match", spectate(guest, code)["join_error"] == P.JOIN_UNKNOWN
          and guest.ask(P.PKT_STATE, b"")["role"] == P.ROLE_GUEST)
    check("autre version du mod : refusé", spectate(old, code)["join_error"] == P.JOIN_VERSION)

    info = spectate(s1, code)
    check("spectateur : rôle, code, noms de l'hôte et de l'invité",
          info["join_error"] == P.JOIN_OK and info["role"] == P.ROLE_SPECTATOR and info["code"] == code
          and info["peer_name"] == host.shown and info["peer2_name"] == guest.shown and info["spectators"] == 1)
    info = host.ask(P.PKT_STATE, P.make_state(host=True, animal=7, match_id=1, teams=(7, 0, 12, 1)))
    check("l'hôte voit un spectateur et une arrivée", info["spectators"] == 1 and info["spectator_joins"] == 1)
    peer = s1.recv(P.PKT_PEER)
    check("le spectateur reçoit l'état de salon de l'hôte (match à charger)",
          peer is not None and P.read_state(peer[P.HEAD_SIZE:])["match_id"] == 1)
    spectate(s1, code)
    check("demande redite : pas une nouvelle arrivée", host.ask(P.PKT_STATE, b"")["spectator_joins"] == 1)
    spectate(s1, code, ready=1)
    spectate(s1, code, ready=1)
    check("stade chargé chez le spectateur : l'hôte le voit une fois (il le remettra à niveau)",
          host.ask(P.PKT_STATE, b"")["spectator_joins"] == 2)

    host.match(P.PKT_SPEC_SNAP, b"copie 1")
    data = s1.recv(P.PKT_SPEC_SNAP)
    check("copie de l'hôte distribuée au spectateur", data is not None and data.endswith(b"copie 1"))
    guest.match(P.PKT_SPEC_SNAP, b"fausse copie")
    check("une copie venue de l'invité n'est pas distribuée", s1.recv(P.PKT_SPEC_SNAP) is None)
    s1.match(P.PKT_SNAP, b"intrus")
    check("un spectateur n'envoie rien aux joueurs", host.recv(P.PKT_SNAP) is None and guest.recv(P.PKT_SNAP) is None)
    check("le joueur ne reçoit pas la copie des spectateurs", guest.recv(P.PKT_SPEC_SNAP) is None)

    spectate(s2, code)
    check("places de spectateurs prises : refusé", spectate(s3, code)["join_error"] == P.JOIN_FULL)
    host.match(P.PKT_SPEC_SNAP, b"copie 2")
    check("une copie de l'hôte va à chaque spectateur",
          s1.recv(P.PKT_SPEC_SNAP) is not None and s2.recv(P.PKT_SPEC_SNAP) is not None)
    rows = live(s3)
    check("la liste compte les spectateurs", rows[0]["spectators"] == 2)
    info = s1.ask(P.PKT_LEAVE)
    check("le spectateur arrête de regarder", info["role"] == P.ROLE_NONE and info["code"] == "")
    check("l'hôte voit un spectateur de moins", host.ask(P.PKT_STATE, b"")["spectators"] == 1)
    check("une place libérée sert au suivant", spectate(s3, code)["role"] == P.ROLE_SPECTATOR)
    check("un spectateur qui entre dans la file d'attente ne regarde plus",
          s3.ask(P.PKT_QUEUE)["role"] == P.ROLE_NONE and host.ask(P.PKT_STATE, b"")["spectators"] == 1)
    s3.ask(P.PKT_LEAVE)

    host.report(1, P.MATCH_FINISHED, 2, 1)
    guest.report(1, P.MATCH_FINISHED, 2, 1)
    check("match fini : plus dans la liste", live(s1) == [])
    check("salon toujours ouvert : le spectateur reste jusqu'au match suivant",
          s2.ask(P.PKT_STATE, b"")["role"] == P.ROLE_SPECTATOR)
    guest.ask(P.PKT_LEAVE)
    check("salon classé fermé : le spectateur n'a plus de rôle", s2.ask(P.PKT_STATE, b"")["role"] == P.ROLE_NONE)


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


print("--- lecture des paquets")
test_parse()
print("--- spectateurs : silence")
test_spectator_silence()
print("--- file d'attente par Elo")
test_queue_elo()
print("--- liaison directe : adresses")
test_link_scope()

LEAGUE_ARGS = ["--league-code", "LIGA", "--league-minute", "0.05", "--league-grace", "0.1"]
def test_game_files():
    """La liste des fichiers de règles est la même dans le jeu et le serveur, et game_files.json est à jour."""
    java = open(os.path.join(os.path.dirname(HERE), "mods", "java", "ModLobby.java"), encoding="utf-8").read()
    start = java.index("_RULE_FILES = new String[]{")
    listed = [x.replace("\\\\", "/") for x in java[start:java.index("};", start)].split('"')[1::2]]
    check("ModLobby._RULE_FILES et game_files.FILES : mêmes fichiers, même ordre",
          [x.lower() for x in listed] == [x.lower() for x in game_files.FILES])
    current = game_files.compute()
    check("game_files.json à jour avec mods\\data (sinon : python server\\game_files.py)",
          [current[name] for name in game_files.FILES] == CRCS)
    check("CRC sans les \\r : fins de ligne Windows ou Unix, même empreinte",
          game_files.crc(b"Team(1)\r\nX(2)\r\n") == game_files.crc(b"Team(1)\nX(2)\n"))


def test_modified(port):
    """Anti-triche : un jeu dont un fichier de règles n'est pas celui du mod est refusé dès son bonjour."""
    crcs = list(CRCS)
    crcs[0] ^= 1  # supers.scr retouché
    cheat = Game(port, 11, "Tricheur", crcs=crcs)
    info = cheat.hello()
    check("supers.scr modifié : bonjour refusé (STATUS_MODIFIED)", info and info["status"] == P.STATUS_MODIFIED)
    cheat.seq += 1
    hello = P.make_hello(cheat.client_id, cheat.seq, cheat.name, MOD_VERSION, cheat.token, crcs=crcs)
    cheat.sock.sendto(hello, cheat.server)
    data = cheat.recv(P.PKT_INFO)
    check("le refus dit quels fichiers (bit 0 = supers.scr) et n'est pas plus gros que la demande",
          data is not None and struct.unpack_from(">I", data, P.HEAD_SIZE + 5)[0] == 1 and len(data) <= len(hello))
    info = cheat.ask(P.PKT_CREATE)
    check("... il ne peut pas créer de salon", info and info["status"] == P.STATUS_UNKNOWN)
    info = cheat.ask(P.PKT_QUEUE)
    check("... ni entrer dans la file d'attente classée", info and info["status"] == P.STATUS_UNKNOWN)

    crcs = list(CRCS)
    crcs[1] ^= 1
    crcs[3] ^= 1
    two = Game(port, 12, "Deux", crcs=crcs)
    two.seq += 1
    two.sock.sendto(P.make_hello(two.client_id, two.seq, two.name, MOD_VERSION, two.token, crcs=crcs), two.server)
    data = two.recv(P.PKT_INFO)
    check("roles.scr et ai_params.scr modifiés : bits 1 et 3",
          data is not None and struct.unpack_from(">I", data, P.HEAD_SIZE + 5)[0] == (1 << 1) | (1 << 3))
    short = Game(port, 13, "Court", crcs=CRCS[:-1])
    info = short.hello()
    check("liste d'empreintes incomplète : refusé", info and info["status"] == P.STATUS_MODIFIED)
    none = Game(port, 14, "Rien", crcs=[])
    info = none.hello()
    check("aucune empreinte : refusé", info and info["status"] == P.STATUS_MODIFIED)

    honest = Game(port, 15, "Honnête")
    info = honest.hello()
    check("fichiers du mod : accepté", info and info["status"] == P.STATUS_OK)
    info = honest.ask(P.PKT_CREATE)
    check("... et peut créer un salon", info and len(info["code"]) == 4)

    # un tricheur déjà connu (secret de session) qui change ses fichiers en cours de route : refusé aussi
    crcs = list(CRCS)
    crcs[2] ^= 1
    honest.crcs = crcs
    info = honest.hello()
    check("bonjour suivant avec difficulty.scr modifié : refusé", info and info["status"] == P.STATUS_MODIFIED)


def read_rules(data):
    """PKT_RULES -> (révision, dict comme team_rules.parse)."""
    (rev,) = struct.unpack_from(">H", data, P.HEAD_SIZE)
    f = struct.unpack_from(">7f", data, P.HEAD_SIZE + 2)
    off = P.HEAD_SIZE + 30
    count = data[off]
    off += 1
    teams = {}
    for _ in range(count):
        name, off = P.get_string(data, off)
        teams[name] = struct.unpack_from(">3h", data, off)
        off += 6
    (feint,) = struct.unpack_from(">f", data, off)  # 2.9.2 : à la fin, ignoré par les jeux plus anciens
    off += 4
    notice = struct.unpack_from(">2f", data, off)  # 3.0 : KeeperNotice, puis le gardien de chaque équipe
    off += 8
    keepers = {}
    for name in teams:
        (keepers[name],) = struct.unpack_from(">h", data, off)
        off += 2
    distance = struct.unpack_from(">3f", data, off)  # 3.0 : KeeperDistance, après les gardiens
    off += 12
    (dive,) = struct.unpack_from(">f", data, off)  # 3.0 : KeeperDive, après KeeperDistance
    off += 4
    check("PKT_RULES : rien après KeeperDive", off == len(data))
    return rev, dict(teams=teams, effects=f[0:3], force_effects=f[3:5], keeper_min_reach=f[5], keeper_min_width=f[6],
                     feint_chance=feint, keeper_notice=notice, keepers=keepers,
                     keeper_distance=distance, keeper_dive=dive)


def ask_rules(game):
    game.seq += 1
    game.sock.sendto(P.make_lobby(P.PKT_RULES_ASK, game.client_id, game.seq, secret=game.secret), game.server)
    data = game.recv(P.PKT_RULES)
    return read_rules(data) if data else None


def write_stats(text):
    with open(RULES_FILE, "w", encoding="cp1252", newline="\r\n") as f:
        f.write(text)


def test_team_rules_file():
    """Le fichier de stats du serveur : 16 équipes, mêmes noms que le jeu, lu comme lui."""
    java = open(os.path.join(os.path.dirname(HERE), "mods", "java", "EAnimals.java"), encoding="utf-8").read()
    start = java.index("m_sNames = new String[]{")
    names = java[start:java.index("};", start)].split('"')[1::2]
    check("team_rules.ANIMALS = EAnimals.m_sNames", names == team_rules.ANIMALS)
    with open(team_rules.DEFAULT_FILE, "rb") as f:
        served = f.read()
    with open(game_files.source("Data/team_stats.scr"), "rb") as f:
        check("server\\rules\\team_stats.scr = mods\\data (sinon : python server\\game_files.py)", f.read() == served)
    rules = team_rules.parse(served.decode("cp1252"))
    # le parseur du jeu abandonne le fichier au premier mot-clé sans déclaration « !Mot(...) » (2.9.2 : FeintChance)
    text = served.decode("cp1252")
    declared = {l[1:].split("(")[0].strip().lower() for l in text.splitlines() if l.startswith("!")}
    used = {l.split("(")[0].strip().lower() for l in (x.split("//", 1)[0].strip() for x in text.splitlines())
            if l and not l.startswith("!")}
    check("team_stats.scr : chaque mot-clé est déclaré par une ligne « ! » (sinon le jeu n'en lit pas la suite)",
          used <= declared)
    check("stats du mod lues : 16 équipes, Tigre 95/85/105, Effects(1.0, 2.6, 0.7), KeeperMinReach 0, FeintChance 60",
          len(rules["teams"]) == 16 and rules["teams"]["Tiger"] == (95, 85, 105) and rules["effects"] == (1.0, 2.6, 0.7)
          and rules["keeper_min_reach"] == 0.0 and rules["feint_chance"] == 60.0)
    check("gardiens (3.0) : KeeperNotice(0.1, 3), KeeperDistance(400, 1500, 0.5), KeeperDive(1), Robot 125, Girafe 82",
          rules["keeper_notice"] == (0.1, 3.0) and rules["keeper_distance"] == (400.0, 1500.0, 0.5)
          and rules["keeper_dive"] == 1.0
          and rules["keepers"]["Robo"] == 125 and rules["keepers"]["Giraffe"] == 82 and len(rules["keepers"]) == 16)
    no_dist = "\n".join(l for l in served.decode("cp1252").splitlines() if not l.startswith("KeeperDistance"))
    check("sans ligne KeeperDistance : 400, 400, 0,5 (jeu d'avant)",
          team_rules.parse(no_dist)["keeper_distance"] == (400.0, 400.0, 0.5))
    no_dive = "\n".join(l for l in served.decode("cp1252").splitlines() if not l.startswith("KeeperDive"))
    check("sans ligne KeeperDive : 0 (jeu d'avant)", team_rules.parse(no_dive)["keeper_dive"] == 0.0)
    no_feint = "\n".join(l for l in served.decode("cp1252").splitlines() if not l.startswith("FeintChance"))
    check("sans ligne FeintChance : 60 par défaut", team_rules.parse(no_feint)["feint_chance"] == 60.0)
    for bad, why in (('Team("Bear", 90, 90)', "deux stats"), ('Team("Ours", 90, 90, 90)', "équipe inconnue"),
                     ('Team("Bear", 900, 90, 90)', "stat hors bornes"), ("FeintChance(150)", "FeintChance au-delà de 100"),
                     ("KeeperDistance(1500, 400, 0.5)", "KeeperDistance loin < proche"),
                     ("KeeperDistance(400, 1500)", "KeeperDistance à deux valeurs"),
                     ("KeeperDive(9)", "KeeperDive au-delà de 5")):
        try:
            team_rules.parse(served.decode("cp1252") + "\n" + bad + "\n")
            ok = False
        except team_rules.RulesError:
            ok = True
        check("fichier refusé : %s" % why, ok)


def test_rules(port):
    """Stats d'équipe imposées par le serveur (--team-stats RULES_FILE, relu toutes les 0,2 s : --rules-check)."""
    g = Game(port, 21, "Hote")
    info = g.hello()
    first = info["rules_rev"]
    check("PKT_INFO porte la révision des stats du serveur (%d)" % first, first != 0)
    rev, rules = ask_rules(g)
    check("PKT_RULES_ASK : les stats du fichier du serveur, même révision",
          rev == first and rules["teams"]["Tiger"] == (95, 85, 105) and len(rules["teams"]) == 16
          and abs(rules["effects"][1] - 2.6) < 1e-6 and rules["keeper_min_width"] == 0.0 and rules["feint_chance"] == 60.0
          and abs(rules["keeper_notice"][0] - 0.1) < 1e-6 and rules["keepers"]["Robo"] == 125
          and rules["keeper_distance"] == (400.0, 1500.0, 0.5) and abs(rules["keeper_dive"] - 1.0) < 1e-6)
    info = g.ask(P.PKT_CREATE)
    check("... la révision est dans toutes les réponses (salon créé)", info["rules_rev"] == first and len(info["code"]) == 4)

    pirate = Game(port, 22, "Pirate")
    pirate.seq += 1
    pirate.sock.sendto(P.make_lobby(P.PKT_RULES_ASK, pirate.client_id, pirate.seq), pirate.server)
    check("PKT_RULES_ASK d'un jeu inconnu (adresse pas vérifiée) : pas de stats (réponse plus grosse que la demande)",
          pirate.recv(P.PKT_RULES) is None)

    # équilibrage changé à chaud : le serveur relit le fichier, sans être relancé
    write_stats(TEST_STATS.replace('Team("Tiger",       95,     85,      105)', 'Team("Tiger",       90,     90,       90)'))
    time.sleep(1.0)
    info = g.hello()
    second = info["rules_rev"]
    check("fichier changé : nouvelle révision (%d -> %d)" % (first, second), second not in (0, first))
    rev, rules = ask_rules(g)
    check("... et les nouvelles stats (Tigre 90/90/90)", rev == second and rules["teams"]["Tiger"] == (90, 90, 90))
    write_stats(TEST_STATS.replace("FeintChance(60)", "FeintChance(45)"))
    time.sleep(1.0)
    info = g.hello()
    rev, rules = ask_rules(g)
    check("FeintChance changée à chaud : nouvelle révision, 45 %", info["rules_rev"] not in (0, first, second)
          and rev == info["rules_rev"] and rules["feint_chance"] == 45.0)
    second = info["rules_rev"]
    write_stats(TEST_STATS.replace('Team("Tiger",       95,     85,      105)', 'Team("Tiger",       90,     90,       90)'))
    time.sleep(1.0)
    second = g.hello()["rules_rev"]

    write_stats('Team("Tiger", 999, 1, 1)\n')  # abîmé : 15 équipes manquent, stat hors bornes
    time.sleep(1.0)
    info = g.hello()
    rev, rules = ask_rules(g)
    check("fichier abîmé : les stats d'avant restent", info["rules_rev"] == second and rules["teams"]["Tiger"] == (90, 90, 90))
    write_stats(TEST_STATS)


def test_no_file_check(port):
    """Serveur lancé avec --no-file-check : essais d'équilibrage, fichiers modifiés acceptés."""
    crcs = list(CRCS)
    crcs[0] ^= 1
    info = Game(port, 16, "Equilibreur", crcs=crcs).hello()
    check("--no-file-check : supers.scr modifié accepté", info and info["status"] == P.STATUS_OK)


def test_min_version(port):
    """Serveur lancé avec --min-mod-version : un jeu plus ancien est refusé dès son bonjour, avec le statut que tous
    les jeux comprennent (« Mod pas à jour »), au lieu d'attendre sans fin dans la file de la partie rapide."""
    old = Game(port, 17, "Ancien", mod_version=MOD_VERSION - 1).hello()
    check("--min-mod-version : jeu plus ancien refusé, mod pas à jour", old and old["status"] == P.STATUS_BAD_PROTO)
    cur = Game(port, 18, "AJour").hello()
    check("--min-mod-version : jeu à jour accepté", cur and cur["status"] == P.STATUS_OK)


print("--- empreintes des fichiers de règles")
test_game_files()
print("--- stats d'équipe du serveur : fichier")
test_team_rules_file()
# fichier de stats propre aux tests de test_rules (il le change en cours de route)
RULES_FILE = os.path.join(HERE, "..", "build", "test_team_stats.scr")
os.makedirs(os.path.dirname(RULES_FILE), exist_ok=True)
with open(team_rules.DEFAULT_FILE, encoding="cp1252") as f:
    TEST_STATS = f.read()
write_stats(TEST_STATS)
DB_URL = testdb.fresh_test_db()  # la base de test, vidée : jamais celle des vrais joueurs
for name, test, args in (("salons", test_rooms, []), ("silence", test_timeout, ["--timeout", "2", "--code", "test"]),
                         ("invité muet", test_stale, ["--stale", "1.5"]),
                         ("mauvaise connexion", test_lag, ["--lag", "150", "--loss", "50"]),
                         ("partie classée", test_ranked, []),
                         ("partie classée : compte à rebours et dodges", test_dodge,
                          ["--ranked-wait", "3", "--ranked-grace", "1.5"]),
                         ("classé : joueur disparu", test_ranked_lost, ["--lost", "1", "--claim", "2", "--timeout", "3"]),
                         ("classé : jeu relancé", test_takeover, ["--takeover", "1"]),
                         ("comptes gardés", test_persist, []),
                         ("pseudo#tag unique", test_tags, []),
                         ("Elo solo pour le site", test_solo, []),
                         ("salon privé enregistré", test_private, []),
                         ("spectateurs", test_spectators, ["--max-spectators", "2"]),
                         ("ligue en ligne", test_league, LEAGUE_ARGS),
                         ("ligue gardée", test_league_persist, LEAGUE_ARGS),
                         ("tournoi en ligne", test_cup, CUP_ARGS),
                         ("tournoi gardé", test_cup_persist, CUP_ARGS),
                         ("sécurité : secret de session, amplification", test_security, []),
                         ("anti-triche : fichiers de règles modifiés", test_modified, []),
                         ("anti-triche coupé (--no-file-check)", test_no_file_check, ["--no-file-check"]),
                         ("mod pas à jour (--min-mod-version)", test_min_version, ["--min-mod-version", str(MOD_VERSION)]),
                         ("stats d'équipe imposées par le serveur", test_rules,
                          ["--team-stats", RULES_FILE, "--rules-check", "0.2"]),
                         ("sécurité : jeux par adresse IP, débit", test_limits, ["--ip-sessions", "4", "--ip-rate", "20"]),
                         ("sécurité : nouveaux comptes par adresse IP", test_hello_rate, ["--ip-hello", "1"])):
    print("--- " + name)
    port = free_port()
    server = start_server(port, *args)
    try:
        test(port)
    finally:
        server.kill()
        server.wait()
print("%d vérifications réussies" % checks)
