"""Joueurs connectés, salons à code, file d'attente et matchs classés. Aucun réseau ici : server.py s'en occupe.

Partie classée : la file d'attente met deux joueurs dans un salon « classé ». Pendant le match, chaque jeu
annonce où il en est (PKT_MATCH). Le match compte quand les deux jeux annoncent la même fin avec le même
score. Un joueur qui quitte, ferme son jeu ou perd sa connexion pendant le match est forfait.

Salon classé de la partie rapide : le match part de lui-même au bout de ranked_wait secondes (le jeu de chacun se
met « prêt » d'office, celui de l'hôte lance). Quitter le salon avant ce premier match (dodge) coûte de l'Elo, de
plus en plus si le joueur recommence sans jouer de match classé entre deux (store.dodge_penalty) ; l'autre repart en
tête de la file d'attente. Si le match n'est toujours pas lancé ranked_grace secondes plus tard, le serveur ferme le
salon et compte un dodge à qui n'était pas prêt.

File d'attente : deux joueurs sont réunis quand leur écart d'Elo tient dans l'écart accepté, qui grandit sans
limite avec le temps d'attente (queue_range + queue_grow par seconde).

Liaison directe : le serveur donne à chaque joueur d'un salon l'adresse de l'autre, pour que les paquets du
match aillent d'un jeu à l'autre sans passer par lui. Il reste le relais de secours.
"""
import ipaddress
import math
import random
import secrets
import time

import protocol as P

# Lettres d'un code de salon : sans I ni O, trop proches de 1 et 0 quand on dicte le code
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
CODE_LENGTH = 4

# Portée d'une adresse vue par le serveur
SCOPE_LOOPBACK = 0  # le jeu tourne sur la machine du serveur
SCOPE_PRIVATE = 1  # le jeu est sur le réseau local du serveur
SCOPE_PUBLIC = 2  # le jeu arrive par Internet


def scope(ip):
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return SCOPE_PUBLIC
    if addr.is_loopback:
        return SCOPE_LOOPBACK
    return SCOPE_PRIVATE if addr.is_private or addr.is_link_local else SCOPE_PUBLIC


ENDED_KEEP = 300.0  # secondes pendant lesquelles le direct d'un match fini reste sur le site
STATS_WAIT = 10.0  # secondes laissées au jeu de l'hôte pour envoyer ses statistiques après un match compté sans elles


class Session:
    """Un jeu connecté au serveur."""

    def __init__(self, client_id, addr, name, mod_version, now):
        self.client_id = client_id
        self.addr = addr
        self.name = name
        self.mod_version = mod_version
        self.last_seen = now
        self.room = None
        self.token = ""
        self.secret = 0  # secret de session donné au jeu (PKT_INFO), redit dans chacun de ses paquets
        self.player = None  # compte du joueur (store.Player), None sans jeton valable
        self.local_addr = P.NO_ADDR  # adresse du jeu sur son réseau local, annoncée par lui (liaison directe)
        self.last_queue = 0.0  # dernière demande de partie rapide
        self.queue_since = 0.0  # entrée dans la file d'attente
        self.last_match = now  # dernier paquet de match de ce jeu : relayé, ou annoncé par lui (MATCH_LINKED)
        self.report = None  # dernier PKT_MATCH : (numéro du match, phase, buts de l'hôte, buts de l'invité)
        self.result = (0, P.RESULT_NONE, 0, 0)  # issue de son dernier match classé (voir protocol.make_info)
        self.state = None  # dernier PKT_STATE lu (protocol.read_state) : équipe, tactique...
        self.match_state = None  # dernier PKT_STATE qui portait un numéro de match
        self.watching = None  # salon dont ce jeu regarde le match (spectateur) ; il n'est alors dans aucun salon
        self.watch_ready = 0  # numéro du match dont le stade est chargé chez ce spectateur
        self.notice = (0, P.NOTICE_NONE, 0, 0)  # dernier avis de dodge (protocol.make_info)
        self.priority_since = 0.0  # l'autre a dodgé : en revenant dans la file, ce jeu reprend cette heure d'entrée...
        self.priority_until = 0.0  # ... s'il revient avant celle-ci

    def __repr__(self):
        return "%s (%s:%d)" % (self.name, self.addr[0], self.addr[1])

    @property
    def shown_name(self):
        """Nom montré aux autres jeux : « pseudo#tag » du compte, le pseudo seul sans compte."""
        return self.player.display if self.player is not None else self.name


class Room:
    """Un salon : l'hôte qui l'a créé, et au plus un invité."""

    def __init__(self, code, host, ranked=False, key=0):
        self.code = code
        self.host = host
        self.guest = None
        self.key = key  # secret du salon : les sondes de la liaison directe le portent
        self.ranked = ranked  # créé par la file d'attente : ses matchs comptent pour l'Elo
        self.relayed = 0  # paquets de match recopiés
        # partie classée
        self.live = 0  # numéro du match en cours, annoncé par les deux jeux
        self.engaged = set()  # rôles qui ont envoyé un paquet de match depuis : le match a vraiment commencé
        self.claim_at = None  # heure où un joueur a dit avoir perdu l'autre, pas encore confirmé
        self.decided = set()  # numéros des matchs déjà comptés ou annulés
        self.league = None  # (numéro de la ligue, clé du match) : salon ouvert pour un match de ligue entre deux joueurs
        self.cup = None  # (numéro du tournoi, clé du match) : salon ouvert pour un match de tournoi (cups.py)
        self.started_at = None  # heure réelle du début du match en cours (enregistrée avec le match)
        self.spectators = []  # jeux qui regardent ce salon (partie classée ou ligue seulement)
        self.spectator_joins = 0  # arrivées de spectateurs : l'hôte voit ce compteur changer et les remet à niveau
        self.live_stats = None  # dernier PKT_MATCH_LIVE de l'hôte pour le match en cours (page « En direct » du site)
        self.deadline = None  # partie rapide : heure du départ forcé du premier match (None : pas de compte à rebours)

    def before_first_match(self):
        """Salon classé de la partie rapide dont le premier match n'a pas commencé : le quitter est un dodge."""
        return self.deadline is not None and not self.live and not self.decided and self.guest is not None

    def watchable(self):
        """On ne regarde que les parties classées et les matchs de ligue ou de tournoi, pas les salons privés entre amis."""
        return self.ranked or self.league is not None or self.cup is not None

    def members(self):
        return 2 if self.guest else 1

    def peer(self, session):
        return self.guest if session is self.host else self.host


class Lobby:
    def __init__(self, fixed_code=None, timeout=30.0, stale=10.0, max_rooms=500, rng=None, store=None,
                 lost_after=4.0, claim_wait=6.0, takeover_after=3.0, queue_stale=3.0,
                 queue_range=100.0, queue_grow=10.0, direct=True, max_sessions=5000, ip_sessions=16, max_spectators=8,
                 ranked_wait=90.0, ranked_grace=30.0, priority_keep=60.0):
        self.sessions = {}  # identifiant du jeu -> Session
        self.by_addr = {}  # adresse -> Session
        self.per_ip = {}  # adresse IP -> nombre de jeux connus venus d'elle
        self.max_sessions = max_sessions  # jeux connus en même temps, en tout
        self.ip_sessions = ip_sessions  # ... et depuis une même adresse IP (une box, une salle)
        self.by_player = {}  # numéro du compte -> sa dernière Session
        self.rooms = {}  # code -> Room
        self.queue = []  # joueurs qui attendent une partie rapide, le plus ancien d'abord
        self.fixed_code = fixed_code
        self.timeout = timeout  # silence après lequel un joueur est oublié
        self.stale = stale  # silence après lequel l'invité d'un salon peut être remplacé
        self.max_rooms = max_rooms
        self.rng = rng or random.Random()
        self.store = store  # comptes et Elo ; None : pas de partie classée
        self.lost_after = lost_after  # silence d'un jeu en match après lequel l'autre peut le déclarer perdu
        self.claim_wait = claim_wait  # temps laissé pour confirmer « j'ai perdu l'autre » avant d'annuler le match
        self.takeover_after = takeover_after  # silence après lequel un jeu relancé reprend la place de l'ancien
        self.queue_stale = queue_stale  # silence après lequel un joueur sort de la file d'attente
        self.queue_range = queue_range  # écart d'Elo accepté en entrant dans la file d'attente
        self.queue_grow = queue_grow  # points d'Elo ajoutés à cet écart par seconde d'attente, sans limite
        self.direct = direct  # donner aux joueurs d'un salon l'adresse de l'autre (liaison directe)
        self.max_spectators = max_spectators  # spectateurs par salon (chacun coûte au serveur ~16 Ko/s pendant le match)
        self.ranked_wait = ranked_wait  # secondes avant le départ forcé du match d'un salon de partie rapide
        self.ranked_grace = ranked_grace  # ... puis avant que le serveur ferme le salon si le match n'est pas parti
        self.priority_keep = priority_keep  # temps laissé à qui a subi un dodge pour revenir en tête de la file
        self.notices = 0  # numéro du dernier avis de dodge
        self.leagues = None  # leagues.Leagues : ligues en ligne
        self.cups = None  # cups.Cups : tournois en ligne
        self.clock = time.time  # heure réelle, pour la base
        self.pending_stats = {}  # (identifiant du jeu de l'hôte, n° du match) -> statistiques arrivées avant la fin
        self.recorded = {}  # (identifiant du jeu de l'hôte, n° du match) -> n° du match dans la base, sans statistiques
        # même clé -> (heure, statistiques du dernier PKT_MATCH_LIVE) : forfait sans PKT_MATCH_STATS (l'invité part et
        # le jeu de l'hôte, qui reçoit l'issue, n'annonce plus rien ; l'hôte ferme son jeu). Après STATS_WAIT s sans
        # les vraies, expire enregistre celles-là (vieilles de 10 s au plus).
        self.fallback_stats = {}
        self.ended_live = {}  # clé du direct -> sa dernière ligne (live_row), gardée ENDED_KEEP s après la fin du match
        self.now = 0.0
        self.log = lambda text: None

    # --- joueurs ---

    def hello(self, client_id, addr, name, mod_version, now, player=None, token="", local_addr=P.NO_ADDR):
        self.now = now
        session = self.sessions.get(client_id)
        if session is None:
            session = Session(client_id, addr, name, mod_version, now)
            session.secret = self.new_secret()
            self.sessions[client_id] = session
            self.count_ip(addr[0], 1)
            self.log("bonjour %r, mod v%d%s" % (session, mod_version, ", compte %r" % player if player else ""))
            old = self.by_player.get(player.id) if player is not None else None
            if old is not None and old.client_id in self.sessions and now - old.last_seen >= self.takeover_after:
                self.takeover(old, session)
        elif session.addr != addr:
            # adresse changée (le serveur n'est appelé ici qu'avec le bon secret) : un nouveau secret, que seule la
            # nouvelle adresse reçoit. Qui usurpe une adresse ne voit pas la réponse et ne peut rien envoyer de plus.
            session.secret = self.new_secret()
            self.log("%r change d'adresse : %s:%d" % (session, addr[0], addr[1]))
        session.name = name
        session.mod_version = mod_version
        session.token = token
        session.player = player
        session.local_addr = local_addr
        if player is not None:
            self.by_player[player.id] = session
        self.touch(session, addr, now)
        return session

    def touch(self, session, addr, now):
        """Le joueur vient de se présenter. Son adresse peut changer en route (box, 4G) : on suit la dernière.
        Seul PKT_HELLO change l'adresse, et avec le secret de session (server.py)."""
        self.now = now
        session.last_seen = now
        if session.addr != addr:
            if self.by_addr.get(session.addr) is session:
                del self.by_addr[session.addr]
            self.count_ip(session.addr[0], -1)
            self.count_ip(addr[0], 1)
            session.addr = addr
        self.by_addr[addr] = session

    def seen(self, session, now):
        """Un paquet du jeu, à son adresse et avec son secret."""
        self.now = now
        session.last_seen = now

    # --- sécurité ---

    @staticmethod
    def new_secret():
        return secrets.randbits(32) or 1

    def count_ip(self, ip, delta):
        n = self.per_ip.get(ip, 0) + delta
        if n > 0:
            self.per_ip[ip] = n
        else:
            self.per_ip.pop(ip, None)

    def refuse(self, addr, now):
        """Peut-on accepter un nouveau jeu à cette adresse ? Renvoie None (oui), P.STATUS_BUSY (trop de jeux connus),
        ou True : un autre jeu parle encore depuis cette même adresse et ce même port. Il garderait sinon le relais
        de ses paquets de match (by_addr) ; un jeu relancé qui retombe sur le même port attend que l'ancien se taise."""
        if len(self.sessions) >= self.max_sessions or self.per_ip.get(addr[0], 0) >= self.ip_sessions:
            return P.STATUS_BUSY
        other = self.by_addr.get(addr)
        if other is not None and now - other.last_seen < self.takeover_after:
            return True
        return None

    def forget(self, session):
        if self.sessions.get(session.client_id) is session:
            del self.sessions[session.client_id]
            self.count_ip(session.addr[0], -1)
        if self.by_addr.get(session.addr) is session:
            del self.by_addr[session.addr]
        if session.player is not None and self.by_player.get(session.player.id) is session:
            del self.by_player[session.player.id]

    def drop(self, session, why, silent=False):
        self.leave(session, why, silent)
        self.forget(session)
        self.log("parti : %r (%s)" % (session, why))

    def takeover(self, old, new):
        """Le jeu d'un joueur a été relancé (nouvel identifiant, même compte) : il retrouve son salon."""
        room = old.room
        if room is not None:
            if room.live and room.host is old:
                # l'hôte simulait le match : il est perdu avec son jeu
                self.exit_live(old, "jeu de l'hôte relancé")
            if room.host is old:
                room.host = new
            else:
                room.guest = new
            new.room = room
            old.room = None
            self.log("salon %s : %r reprend sa place" % (room.code, new))
        if old in self.queue:
            self.queue.remove(old)
        self.unwatch(old)
        new.result = old.result
        new.last_match = old.last_match
        new.notice = old.notice
        new.priority_since, new.priority_until = old.priority_since, old.priority_until
        self.forget(old)

    def expire(self, now):
        self.now = now
        for session in [s for s in self.sessions.values() if now - s.last_seen > self.timeout]:
            self.drop(session, "silence de %d s" % self.timeout, silent=True)
        self.queue = [s for s in self.queue if now - s.last_queue <= self.queue_stale]
        for room in [r for r in self.rooms.values() if r.before_first_match() and now > r.deadline + self.ranked_grace]:
            self.stalled(room)
        for key in [k for k, (at, _) in self.fallback_stats.items() if now - at >= STATS_WAIT]:
            stats = self.fallback_stats.pop(key)[1]
            db_id = self.recorded.pop(key, None)
            if db_id is None or self.store is None:
                continue
            try:
                self.store.attach_stats(db_id, stats)
                self.log("match %d : statistiques du direct (minute %d) enregistrées, l'hôte n'a pas envoyé les siennes"
                         % (key[1], stats["minute"]))
            except Exception as e:
                self.log("ERREUR statistiques du direct du match %d : %s" % (key[1], e))

    def stalled(self, room):
        """Le match du salon classé n'est pas parti malgré le compte à rebours : le serveur ferme le salon. Qui
        n'était pas prêt a dodgé ; si les deux l'étaient, personne n'est puni (souci technique)."""
        idle = [s for s in (room.host, room.guest) if not (s.state and s.state["ready"])]
        for session in idle:
            self.dodge(session, room, peer_notice=len(idle) == 1)
        self.leave(room.host, "match pas lancé après le compte à rebours", dodge=False)

    # --- salons ---

    def new_code(self):
        if self.fixed_code:
            return None if self.fixed_code in self.rooms else self.fixed_code
        for _ in range(200):
            code = "".join(self.rng.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
            if code not in self.rooms:
                return code
        return None

    def create(self, session):
        """Crée un salon dont le joueur est l'hôte. Renvoie le salon, ou None s'il n'y a plus de place."""
        room = session.room
        if room is not None and room.host is session and not room.ranked:
            return room  # demande répétée
        self.leave(session, "crée un autre salon")
        if len(self.rooms) >= self.max_rooms:
            return None
        code = self.new_code()
        if code is None:
            return None
        room = Room(code, session, key=self.new_key())
        self.rooms[code] = room
        session.room = room
        self.log("salon %s créé par %r" % (code, session))
        return room

    def new_key(self):
        return self.rng.randrange(1, 0x7FFFFFFF)

    def link(self, session):
        """Liaison directe : ce que le serveur dit à un joueur pour qu'il joigne l'autre sans passer par lui.
        Renvoie (clé du salon, adresse de l'autre vue par le serveur, son adresse locale).

        L'adresse de l'autre ne sert que si les deux joueurs arrivent par le même chemin : tous deux par
        Internet, par le réseau local du serveur, ou sur sa machine. Sinon (un joueur sur le PC du serveur,
        l'autre par Internet) elle ne mènerait nulle part, et le relais ne coûte alors rien : le serveur est
        déjà chez l'un des deux. L'adresse locale n'est donnée qu'à deux joueurs qui sortent par la même
        adresse, donc sans doute par la même box : beaucoup de box ne savent pas se joindre elles-mêmes.
        """
        room = session.room
        peer = room.peer(session) if room is not None else None
        if not self.direct or peer is None or scope(session.addr[0]) != scope(peer.addr[0]):
            return 0, P.NO_ADDR, P.NO_ADDR
        same_exit = session.addr[0] == peer.addr[0]
        return room.key, peer.addr, peer.local_addr if same_exit else P.NO_ADDR

    def join(self, session, code, now):
        """Fait entrer le joueur dans le salon. Renvoie un code P.JOIN_*.

        Un invité muet depuis `stale` secondes cède sa place : son jeu a sans doute planté, et un jeu sans
        compte ne peut pas reprendre sa place tout seul (voir takeover).
        """
        code = code.strip().upper()
        if session in self.queue:
            self.queue.remove(session)  # il a changé d'avis : même si ce code est refusé, il n'attend plus
        room = self.rooms.get(code)
        if room is not None and session.room is room:
            return P.JOIN_OK  # demande répétée
        if room is None or room.ranked:
            return P.JOIN_UNKNOWN  # on n'entre pas dans une partie classée avec son code
        if room.guest is not None:
            if now - room.guest.last_seen < self.stale:
                return P.JOIN_FULL
            self.leave(room.guest, "muet depuis %d s, remplacé" % (now - room.guest.last_seen), keep_room=True)
        if room.host.mod_version != session.mod_version:
            return P.JOIN_VERSION
        self.leave(session, "rejoint un autre salon")
        room.guest = session
        session.room = room
        self.log("salon %s : %r rejoint %r" % (code, session, room.host))
        return P.JOIN_OK

    def leave(self, session, why="quitte", silent=False, keep_room=False, dodge=True):
        """Sort le joueur de la file d'attente et de son salon. Le salon ferme : l'autre joueur en sort aussi.
        keep_room : seulement l'invité sort, le salon reste à l'hôte (invité muet remplacé par un autre).
        dodge : quitter un salon de partie rapide avant son premier match coûte de l'Elo (Lobby.dodge)."""
        if session in self.queue:
            self.queue.remove(session)
            self.log("file d'attente : %r sort (%s)" % (session, why))
        self.unwatch(session)
        room = session.room
        if room is None:
            return
        if dodge and room.before_first_match():
            self.dodge(session, room)
        self.exit_live(session, why, silent)
        session.room = None
        if room.host is session or room.ranked or not keep_room:
            for other in (room.host, room.guest):
                if other is not None:
                    other.room = None
            for spectator in room.spectators:
                spectator.watching = None  # leur jeu voit le rôle disparaître de PKT_INFO et revient à la liste
            room.spectators = []
            del self.rooms[room.code]
            self.log("salon %s fermé (%s), %d paquets de match relayés" % (room.code, why, room.relayed))
        else:
            room.guest = None
            self.log("salon %s : %r sort (%s)" % (room.code, session, why))

    def dodge(self, session, room, peer_notice=True):
        """Le joueur quitte un salon de partie rapide avant le premier match : il perd de l'Elo (store.record_dodge),
        l'autre reçoit l'avis et repart en tête de la file d'attente (peer_notice)."""
        other = room.peer(session)
        delta, streak = 0, 0
        if self.store is not None and session.player is not None:
            try:
                delta, streak = self.store.record_dodge(session.player, other.player if other else None, room.code)
            except Exception as e:  # base injoignable : pas de pénalité, le salon ferme quand même
                self.log("ERREUR enregistrement du dodge de %r : %s" % (session, e))
        self.notices += 1
        session.notice = (self.notices, P.NOTICE_DODGED, delta, streak)
        if other is not None and peer_notice:
            other.notice = (self.notices, P.NOTICE_PEER_DODGED, 0, 0)
            other.priority_since = other.queue_since
            other.priority_until = self.now + self.priority_keep
        self.log("partie classée %s : dodge de %r (%de d'affilée), Elo %+d" % (room.code, session.player or session,
                                                                         streak, delta))

    def countdown(self, room):
        """Secondes avant le départ forcé du match du salon (PKT_INFO), P.NO_COUNTDOWN sans compte à rebours."""
        if room is None or not room.before_first_match():
            return P.NO_COUNTDOWN
        return max(0, int(math.ceil(room.deadline - self.now)))

    def peer(self, session):
        """L'autre joueur du salon, ou None."""
        return session.room.peer(session) if session.room else None

    # --- spectateurs ---

    def spectate(self, session, code, ready=0):
        """PKT_SPECTATE : le jeu regarde le match d'un salon classé ou de ligue. Renvoie un code P.JOIN_*.
        Redit par le jeu tant qu'il regarde. ready : match dont le stade est chargé chez lui ; quand il change,
        l'hôte (compteur d'arrivées) lui renvoie ce qui dure dans le match (côtés, animations, lettres des supers)."""
        code = code.strip().upper()
        room = self.rooms.get(code)
        if room is not None and session.watching is room:
            if ready and ready != session.watch_ready:
                session.watch_ready = ready
                room.spectator_joins += 1
            return P.JOIN_OK
        if room is None or not room.watchable() or room.guest is None:
            return P.JOIN_UNKNOWN
        if session is room.host or session is room.guest:
            return P.JOIN_UNKNOWN  # on ne se regarde pas soi-même
        if room.host.mod_version != session.mod_version:
            return P.JOIN_VERSION  # paquets de match d'une autre version : illisibles
        if len(room.spectators) >= self.max_spectators:
            return P.JOIN_FULL
        self.leave(session, "regarde le salon %s" % code)
        room.spectators.append(session)
        room.spectator_joins += 1
        session.watching = room
        session.watch_ready = ready
        self.log("salon %s : %r regarde (%d spectateurs)" % (code, session, len(room.spectators)))
        return P.JOIN_OK

    def unwatch(self, session):
        room = session.watching
        if room is None:
            return
        session.watching = None
        if session in room.spectators:
            room.spectators.remove(session)
            self.log("salon %s : %r ne regarde plus (%d spectateurs)" % (room.code, session, len(room.spectators)))

    def live_matches(self):
        """Les matchs qu'on peut regarder : parties classées et matchs de ligue en cours, les mieux classés d'abord."""
        rows = []
        for room in self.rooms.values():
            if not room.watchable() or not room.live or room.guest is None:
                continue
            host, guest = room.host, room.guest
            hs = host.match_state if host.match_state and host.match_state["match_id"] == room.live else None
            teams = hs["teams"] if hs else (0, 0, 0, 0)
            report = host.report if host.report is not None and host.report[0] == room.live else None
            rows.append(dict(code=room.code, host=host.shown_name, guest=guest.shown_name,
                             host_elo=host.player.elo if host.player else 0, guest_elo=guest.player.elo if guest.player else 0,
                             host_animal=teams[0], guest_animal=teams[2],
                             score_host=report[2] if report else 0, score_guest=report[3] if report else 0,
                             spectators=len(room.spectators), league=room.league is not None, cup=room.cup is not None))
        rows.sort(key=lambda r: -(r["host_elo"] + r["guest_elo"]))
        return rows[:P.LIVE_ROWS]

    # --- file d'attente ---

    def enqueue(self, session, now):
        """Partie rapide : le joueur attend un adversaire. Demande répétée par le jeu tant qu'il attend."""
        self.now = now
        if session.player is None:
            return
        self.unwatch(session)
        room = session.room
        if room is not None:
            if room.ranked:
                return  # adversaire déjà trouvé
            self.leave(session, "cherche une partie rapide")
        session.last_queue = now
        if session not in self.queue:
            # l'adversaire vient de dodger : le joueur garde son temps d'attente, il passe donc devant
            session.queue_since = session.priority_since if now <= session.priority_until else now
            session.priority_until = 0.0
            self.queue.append(session)
            self.log("file d'attente : %r entre (%d en attente)" % (session, len(self.queue)))
        self.pair(now)

    def accepted_gap(self, session, now):
        """Écart d'Elo que ce joueur accepte : il grandit sans limite tant qu'il attend."""
        return self.queue_range + self.queue_grow * max(0.0, now - session.queue_since)

    def pair(self, now):
        """Réunit des joueurs de la file d'attente, de même version du mod et d'Elo assez proches.

        On part du joueur qui attend depuis le plus longtemps et on lui donne l'adversaire le plus proche de
        son Elo, pourvu que l'écart tienne dans ce que l'un des deux accepte : celui qui attend depuis
        longtemps finit donc par jouer contre n'importe qui, même si l'autre vient d'arriver.
        """
        waiting = [s for s in self.queue if now - s.last_queue <= self.queue_stale and s.room is None]
        waiting.sort(key=lambda s: s.queue_since)
        paired = set()
        for i, first in enumerate(waiting):
            if first in paired:
                continue
            best, best_gap = None, 0
            for second in waiting[i + 1:]:
                if second in paired or first.mod_version != second.mod_version or first.player is second.player:
                    continue
                gap = abs(first.player.elo - second.player.elo)
                if gap > max(self.accepted_gap(first, now), self.accepted_gap(second, now)):
                    continue
                if best is None or gap < best_gap:
                    best, best_gap = second, gap
            if best is None:
                continue
            code = self.new_code()
            if code is None or len(self.rooms) >= self.max_rooms:
                return
            # L'hôte simule le match et joue sans retard : tiré au sort
            host, guest = (first, best) if self.rng.random() < 0.5 else (best, first)
            room = Room(code, host, ranked=True, key=self.new_key())
            room.guest = guest
            room.deadline = now + self.ranked_wait
            self.rooms[code] = room
            for s in (host, guest):
                s.room = room
                s.report = None
                self.queue.remove(s)
                paired.add(s)
            self.log("partie classée %s : %r (hôte) contre %r, écart d'Elo %d après %d s d'attente" % (
                code, host.player, guest.player, best_gap, now - first.queue_since))

    # --- ligue en ligne : match entre deux joueurs ---

    def league_play(self, session, now):
        """Le joueur attend de jouer son match de ligue contre un autre joueur (LG_PLAY). Si l'autre l'attend aussi,
        le serveur ouvre un salon classé entre eux, l'équipe qui reçoit en hôte. Renvoie un code P.LGE_*."""
        if self.leagues is None or session.player is None:
            return P.LGE_NONE
        pair = self.leagues.pairing(session.player.id, self.leagues.clock())
        if pair is None:
            return P.LGE_NONE
        lg, key, home_id, away_id = pair
        host, guest = self.by_player.get(home_id), self.by_player.get(away_id)
        if host is None or guest is None:
            return P.LGE_NONE
        for s in (host, guest):
            if s.room is not None:
                if s.room.league == (lg.id, key):
                    return P.LGE_NONE  # déjà ouvert
                if s.room.live:
                    return P.LGE_NONE  # l'autre finit un match
        if host.mod_version != guest.mod_version:
            return P.LGE_VERSION
        code = self.new_code()
        if code is None or len(self.rooms) >= self.max_rooms:
            return P.LGE_LIMIT
        for s in (host, guest):
            self.leave(s, "match de ligue", dodge=False)  # le serveur l'ouvre de lui-même : pas un dodge
        room = Room(code, host, ranked=True, key=self.new_key())
        room.guest = guest
        room.league = (lg.id, key)
        self.rooms[code] = room
        for s in (host, guest):
            s.room = room
            s.report = None
            self.leagues.want.pop(s.player.id, None)
        self.log("ligue %s : salon %s pour %s, %r (hôte) contre %r" % (lg.code, code, self.leagues.key_name(lg, key),
                                                                     host.player, guest.player))
        return P.LGE_NONE

    def league_busy(self):
        """(ligue, clé) des matchs de ligue entre joueurs ouverts dans un salon : le délai les épargne."""
        return {room.league for room in self.rooms.values() if room.league is not None}

    # --- tournoi en ligne ---

    def cup_play(self, session, now):
        """Le joueur attend de jouer son match de tournoi (CP_PLAY). Si l'autre l'attend aussi, le serveur ouvre un
        salon classé entre eux, le premier nommé du match en hôte (comme league_play). Renvoie un code P.LGE_*."""
        if self.cups is None or session.player is None:
            return P.LGE_NONE
        pair = self.cups.pairing(session.player.id, self.cups.clock())
        if pair is None:
            return P.LGE_NONE
        c, key, home_id, away_id = pair
        host, guest = self.by_player.get(home_id), self.by_player.get(away_id)
        if host is None or guest is None:
            return P.LGE_NONE
        for s in (host, guest):
            if s.room is not None:
                if s.room.cup == (c.id, key):
                    return P.LGE_NONE  # déjà ouvert
                if s.room.live:
                    return P.LGE_NONE  # l'autre finit un match
        if host.mod_version != guest.mod_version:
            return P.LGE_VERSION
        code = self.new_code()
        if code is None or len(self.rooms) >= self.max_rooms:
            return P.LGE_LIMIT
        for s in (host, guest):
            self.leave(s, "match de tournoi", dodge=False)  # le serveur l'ouvre de lui-même : pas un dodge
        room = Room(code, host, ranked=True, key=self.new_key())
        room.guest = guest
        room.cup = (c.id, key)
        self.rooms[code] = room
        for s in (host, guest):
            s.room = room
            s.report = None
            self.cups.want.pop(s.player.id, None)
        self.log("tournoi %s : salon %s pour %s, %r (hôte) contre %r" % (c.code, code, self.cups.key_name(c, key),
                                                                      host.player, guest.player))
        return P.LGE_NONE

    def cup_busy(self):
        """(tournoi, clé) des matchs de tournoi ouverts dans un salon : le délai les épargne."""
        return {room.cup for room in self.rooms.values() if room.cup is not None}

    # --- matchs suivis : classés, de ligue, et dans un salon privé (enregistrés sans Elo) ---

    def set_state(self, session, state):
        """PKT_STATE lu : équipe, tenue et tactique que le joueur montre à l'autre."""
        session.state = state
        if state["match_id"]:
            session.match_state = state

    def status(self):
        """(joueurs connectés, en file d'attente, salons, matchs en cours) pour la table server_status."""
        return (len(self.sessions), len(self.queue), len(self.rooms), sum(1 for r in self.rooms.values() if r.live))

    def match_packet(self, session, now):
        """Ce joueur envoie des paquets de match : le serveur en relaie un, ou le jeu le dit (liaison directe)."""
        session.last_match = now
        room = session.room
        if room.live:
            room.engaged.add(session is room.host)

    def report(self, session, match_id, phase, score_host, score_guest, flags, now):
        """PKT_MATCH : le jeu dit où en est son match."""
        self.now = now
        session.report = (match_id, phase, score_host, score_guest)
        room = session.room
        if room is None or match_id == 0 or match_id in room.decided:
            return
        peer = room.peer(session)
        peer_report = peer.report if peer is not None else None
        if peer_report is None or peer_report[0] != match_id:
            return  # l'autre jeu n'a pas encore annoncé ce match
        if room.live != match_id:
            if room.live:
                self.void(room, "un autre match commence")
            room.live = match_id
            room.engaged = set()
            room.claim_at = None
            room.started_at = self.clock()
            room.live_stats = None
            self.log("%s %s : match %d en cours" % (self.room_kind(room), room.code, match_id))
        if flags & P.MATCH_LINKED:
            self.match_packet(session, now)

        engaged = len(room.engaged) == 2
        if phase == P.MATCH_ABANDON:
            if engaged:
                self.forfeit(room, session, "abandon")
            else:
                self.void(room, "quitté avant le coup d'envoi")
        elif phase == P.MATCH_PEER_LOST:
            if not engaged:
                self.void(room, "quitté avant le coup d'envoi")
            elif now - peer.last_match >= self.lost_after:
                self.forfeit(room, peer, "ne répond plus")
            elif room.claim_at is None:
                room.claim_at = now  # le jeu redit sa phase chaque seconde : on tranchera à ce moment-là
            elif now - room.claim_at > self.claim_wait:
                self.void(room, "%r dit avoir perdu %r, qui joue encore" % (session, peer))
        elif phase == P.MATCH_FINISHED and peer_report[1] == P.MATCH_FINISHED:
            if peer_report[2:] == (score_host, score_guest):
                self.settle(room, score_host, score_guest)
            else:
                self.void(room, "scores différents : %d-%d et %d-%d" % (score_host, score_guest, peer_report[2], peer_report[3]))

    def exit_live(self, session, why, silent=False):
        """Le joueur sort de son salon (départ, silence, jeu relancé) : s'il y joue un match classé, on tranche."""
        room = session.room
        if room is None or not room.live:
            return
        peer = room.peer(session)
        mine = session.report if session.report is not None and session.report[0] == room.live else None
        theirs = peer.report if peer is not None and peer.report is not None and peer.report[0] == room.live else None
        if len(room.engaged) < 2:
            self.void(room, "%s avant le coup d'envoi" % why)
        elif theirs is not None and theirs[1] == P.MATCH_FINISHED and mine is not None and mine[2:] == theirs[2:]:
            # l'autre a vu la fin du match, avec le score que ce joueur voyait aussi : le match est joué
            self.settle(room, theirs[2], theirs[3])
        elif mine is not None and mine[1] == P.MATCH_PEER_LOST:
            if self.now - peer.last_match >= self.lost_after:
                self.forfeit(room, peer, "ne répond plus")
            else:
                self.void(room, "%r dit avoir perdu %r, qui joue encore" % (session, peer))
        elif silent and self.now - peer.last_seen > self.lost_after:
            self.void(room, "les deux joueurs ont disparu")
        else:
            self.forfeit(room, session, why)

    @staticmethod
    def room_kind(room):
        if room.cup is not None:
            return "tournoi"
        return "ligue" if room.league is not None else ("partie classée" if room.ranked else "salon privé")

    @staticmethod
    def kind(room):
        """Genre du match pour la base (colonne kind de matches et live_matches)."""
        if room.cup is not None:
            return "cup"
        return "league" if room.league is not None else ("ranked" if room.ranked else "private")

    @staticmethod
    def side_info(session, match_id, teams, side):
        """Ce qu'on enregistre d'un côté du match : compte, équipe et tactique (dernier PKT_STATE de ce match)."""
        state = session.match_state if session.match_state and session.match_state["match_id"] == match_id else session.state
        if teams is not None:
            animal, clothes = teams[2 * side], teams[2 * side + 1]
        else:
            animal, clothes = (state["animal"], state["clothes"]) if state else (None, None)
        return dict(player=session.player, name=session.player.name if session.player else session.name,
                    animal=animal, clothes=clothes, tactic=state["tactic"] if state else None)

    def settle(self, room, score_host, score_guest, loser=None, why=""):
        """Compte le match en cours du salon. loser : le joueur forfait. Un salon privé est enregistré sans Elo."""
        match_id = room.live
        started = room.started_at
        snapshot = room.live_stats  # close_match l'efface
        live_key = self.close_match(room, "forfeit" if loser is not None else "played", (score_host, score_guest))
        host, guest = room.host, room.guest
        if self.store is None or host is None or guest is None:
            return
        rated = room.ranked and host.player is not None and guest.player is not None
        if room.ranked and not rated:
            return  # partie classée sans compte : ne devrait pas arriver (la file d'attente demande un compte)
        goals = (score_host, score_guest)
        if loser is not None:
            # Forfait : défaite d'au moins un but d'écart, ou de l'écart que le joueur subissait en partant
            # (sinon quitter un match mal engagé coûterait moins cher que le finir)
            margin = max(1, score_guest - score_host if loser is host else score_host - score_guest)
            goals = (0, margin) if loser is host else (margin, 0)
        # le jeu de l'hôte simule : ses équipes et son stade font foi
        hs = host.match_state if host.match_state and host.match_state["match_id"] == match_id else None
        teams = hs["teams"] if hs else None
        sides = [self.side_info(host, match_id, teams, 0), self.side_info(guest, match_id, teams, 1)]
        key = (host.client_id, match_id)
        stats = self.pending_stats.pop(key, None)
        kind = self.kind(room)
        try:
            db_id, (delta_host, delta_guest) = self.store.record_match(
                sides, (score_host, score_guest), goals, kind=kind, rated=rated,
                forfeit_side=None if loser is None else (0 if loser is host else 1), room_code=room.code,
                league=room.league or room.cup, started=started,  # tournoi : (numéro, clé), kind = cup
                stadium=hs["level"] if hs else None,
                half_seconds=hs["half"] if hs else None, mod_version=host.mod_version, stats=stats)
        except Exception as e:  # base injoignable : le match est perdu pour la base, pas pour la ligue
            self.log("ERREUR enregistrement du match %d (%s) : %s" % (match_id, room.code, e))
            db_id, delta_host, delta_guest, rated = None, 0, 0, False
        if live_key in self.ended_live:
            self.ended_live[live_key]["match_db"] = db_id
        if db_id is not None and stats is None:
            self.recorded[key] = db_id  # les statistiques de l'hôte arriveront peut-être juste après
            while len(self.recorded) > 1000:
                del self.recorded[next(iter(self.recorded))]
            if snapshot is not None and snapshot["match_id"] == match_id:
                self.fallback_stats[key] = (self.now, snapshot)
        if room.league is not None and self.leagues is not None:
            # match de ligue : le score retenu pour l'Elo (forfait compris) entre dans la ligue
            self.leagues.match_result(room.league[0], room.league[1], goals[0], goals[1])
        if room.cup is not None and self.cups is not None:
            self.cups.match_result(room.cup[0], room.cup[1], goals[0], goals[1])  # de même pour le tournoi
        for session, delta in ((host, delta_host), (guest, delta_guest)):
            how = P.HOW_PLAYED if loser is None else (P.HOW_MY_FORFEIT if session is loser else P.HOW_PEER_FORFEIT)
            # salon privé : le jeu n'affiche rien, la réponse sert seulement à arrêter ses comptes rendus
            session.result = (match_id, P.RESULT_RATED if rated else P.RESULT_VOID, how, delta)
        names = [s.player if s.player is not None else s.name for s in (host, guest)]
        self.log("%s %s : match %d, %r %d-%d %r%s%s%s" % (
            self.room_kind(room), room.code, match_id, names[0], score_host, score_guest, names[1],
            " (forfait de %r : %s)" % (names[0] if loser is host else names[1], why) if loser is not None else "",
            ", Elo %+d et %+d" % (delta_host, delta_guest) if rated else "",
            ", statistiques" if stats is not None else ""))

    def match_stats(self, session, stats):
        """PKT_MATCH_STATS : les statistiques du match, envoyées par le jeu de l'hôte (c'est lui qui simule)."""
        match_id = stats["match_id"]
        key = (session.client_id, match_id)
        db_id = self.recorded.pop(key, None)
        self.fallback_stats.pop(key, None)
        if db_id is not None:
            try:
                self.store.attach_stats(db_id, stats)
                self.log("match %d : statistiques de %r ajoutées" % (match_id, session))
            except Exception as e:
                self.log("ERREUR statistiques du match %d : %s" % (match_id, e))
            return
        room = session.room
        if room is None or room.host is not session or match_id == 0 or match_id in room.decided:
            return  # pas l'hôte, ou match déjà tranché (annulé, ou ses statistiques déjà reçues)
        self.pending_stats[key] = stats
        while len(self.pending_stats) > 1000:
            del self.pending_stats[next(iter(self.pending_stats))]

    def forfeit(self, room, loser, why):
        # Le score retenu est celui que le joueur forfait a lui-même annoncé en dernier
        report = loser.report if loser.report is not None and loser.report[0] == room.live else None
        self.settle(room, report[2] if report else 0, report[3] if report else 0, loser, why)

    def void(self, room, why):
        match_id = room.live
        self.close_match(room, "void")
        for session in (room.host, room.guest):
            if session is not None:
                session.result = (match_id, P.RESULT_VOID, 0, 0)
        self.log("%s %s : match %d pas compté (%s)" % (self.room_kind(room), room.code, match_id, why))

    def close_match(self, room, outcome="void", score=None):
        """Le match en cours du salon est tranché. Renvoie la clé de son direct (gardé ENDED_KEEP s, avec son issue)."""
        key = None
        if room.live and room.guest is not None:
            row = self.live_row(room)
            key = row["key"]
            row.update(ended=True, outcome=outcome, ended_at=self.clock())
            if score is not None:
                row["score_host"], row["score_guest"] = score
            self.ended_live[key] = row
        room.decided.add(room.live)
        room.live = 0
        room.live_stats = None
        room.engaged = set()
        room.claim_at = None
        return key

    # --- direct du site (table live_matches) ---

    def match_live(self, session, stats):
        """PKT_MATCH_LIVE : les statistiques du match en cours, envoyées par le jeu de l'hôte toutes les 10 s."""
        room = session.room
        if room is None or room.host is not session or not room.live or stats["match_id"] != room.live:
            return
        room.live_stats = stats

    def live_row(self, room):
        """Ce que la page « En direct » du site montre d'un match en cours (une ligne de live_matches)."""
        host, guest = room.host, room.guest
        hs = host.match_state if host.match_state and host.match_state["match_id"] == room.live else None
        teams = hs["teams"] if hs else None
        sides = [self.side_info(host, room.live, teams, 0), self.side_info(guest, room.live, teams, 1)]
        report = host.report if host.report is not None and host.report[0] == room.live else None
        stats = room.live_stats
        live = None
        if stats is not None:
            # sans les heatmaps : le direct montre le score, le fil du match et les statistiques d'équipe
            live = dict(golden_goal=stats["golden_goal"], teams=[
                {k: v for k, v in t.items() if k not in ("heatmap", "ball_heatmap")} for t in stats["teams"]])
        row = dict(key="%s-%d" % (room.code, room.live),
                   kind=self.kind(room),
                   started=room.started_at,
                   score_host=report[2] if report else 0, score_guest=report[3] if report else 0,
                   minute=stats["minute"] if stats else None, half=stats["half"] if stats else None,
                   half_seconds=hs["half"] if hs else None, stadium=hs["level"] if hs else None,
                   stats=live, spectators=len(room.spectators), ended=False, outcome=None, match_db=None, ended_at=None)
        for prefix, side in (("host", sides[0]), ("guest", sides[1])):
            player = side["player"]
            row[prefix + "_id"] = player.id if player else None
            row[prefix + "_name"] = side["name"]
            row[prefix + "_animal"] = side["animal"]
            row[prefix + "_elo"] = player.elo if player else None
        return row

    def live_rows(self):
        """Les matchs en cours, puis ceux finis depuis moins de ENDED_KEEP s (le site renvoie vers leur fiche)."""
        now = self.clock()
        for key in [k for k, r in self.ended_live.items() if now - r["ended_at"] > ENDED_KEEP]:
            del self.ended_live[key]
        rows = {}
        for room in self.rooms.values():
            if room.live and room.guest is not None:
                row = self.live_row(room)
                rows[row["key"]] = row
        for key, row in self.ended_live.items():
            rows.setdefault(key, row)
        return list(rows.values())
