"""Outils communs aux tests du serveur : un faux jeu qui parle le vrai protocole (protocol.py) en UDP, des
statistiques de match comme les envoie le jeu de l'hôte, un Lobby sans réseau.

Repris de l'ancien script server/test_server.py : check(texte, condition) garde la phrase de chaque vérification,
qui devient le message de l'assertion en cas d'échec.
"""
import json
import random
import socket
import struct
import time
import types
import hashlib

import game_files
import protocol as P
import rooms
import store

MOD_VERSION = 4
# empreintes des fichiers de règles d'un jeu honnête : celles que le serveur accepte (game_files.json)
with open(game_files.JSON_FILE, encoding="utf-8") as f:
    _current = json.load(f)["current"]
CRCS = [int(_current[name], 16) for name in game_files.FILES]


def check(what, ok):
    """Une vérification : son texte dit ce qui est attendu, et sert de message si elle échoue."""
    assert ok, what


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


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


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


def fake_session(lobby, n, elo, addr=None, version=MOD_VERSION):
    player = types.SimpleNamespace(id=n, elo=elo, games=0, name="j%d" % n, display="j%d#%04x" % (n, n))
    return lobby.hello(n, addr or ("127.0.0.1", 1000 + n), "j%d" % n, version, lobby.now, player, "jeton",
                       ("192.168.1.%d" % n, 5000))


def quiet_lobby(**options):
    return rooms.Lobby(queue_stale=1e9, timeout=1e9, rng=random.Random(1), **options)
