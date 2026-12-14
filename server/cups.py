"""Tournois en ligne : 16 joueurs, 4 poules de 4 puis quarts, demies et finale, sans IA (logique dans cup.py).
Gardés par le serveur dans la base Postgres (table cups de schema.sql). Voir notes/online-cup.md.

- Un joueur crée un tournoi (code de 4 lettres, délai d'un tour et durée des mi-temps choisis par lui). Les autres le
  rejoignent avec ce code, ou sans code (le dernier tournoi ouvert). Le créateur le lance quand il est complet.
- Pas d'équipe attachée au joueur : chacun choisit la sienne dans son jeu avant chaque match.
- Un match : les deux joueurs cliquent « jouer » (CP_PLAY) ; rooms.Lobby.cup_play ouvre alors un salon classé entre
  eux (Elo en ligne), le premier nommé du match en hôte. Le score retenu pour l'Elo entre dans le tournoi.
- Tournoi en direct : chaque tour a un délai court (minutes). Au bout, un match pas joué est perdu par forfait (3-0)
  par celui qui n'a jamais cliqué « jouer » pendant ce tour ; aucun des deux, ou les deux : forfait des deux. Un
  match en cours dans un salon est épargné. Le créateur peut passer le tour (mêmes règles) ou déclarer forfait un
  joueur (il perd ses matchs, comme s'il avait quitté).
Pas de réseau ici : server.py et rooms.py s'en occupent.
"""
import json
import random
import time

import cup as C
import protocol as P
from rooms import CODE_LETTERS, CODE_LENGTH

SIZES = (4, 8, 16)  # joueurs d'un tournoi (16 en vrai ; 4 et 8 pour les tests, --cup-size)
WANT_FRESH = 3.0  # secondes pendant lesquelles un CP_PLAY vaut « j'attends l'autre joueur »
DELAYS = (0, 24 * 60)  # délai d'un tour accepté, en minutes (0 : pas de délai)


class Member:
    def __init__(self, player_id, name, elo):
        self.player_id = player_id
        self.name = name
        self.elo = elo  # Elo en ligne à l'entrée (chapeaux du tirage)
        self.left = False  # parti ou déclaré forfait après le départ : ses matchs sont perdus

    def to_dict(self):
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d):
        m = cls(d["player_id"], d["name"], d["elo"])
        m.left = d["left"]
        return m


class OnlineCup:
    def __init__(self, cup_id, code, owner, settings, size, now):
        self.id = cup_id
        self.code = code
        self.owner = owner  # numéro du compte du créateur (passe à un autre joueur s'il quitte après le départ)
        self.settings = settings  # dict(delay=minutes, half=minutes)
        self.size = size
        self.members = []  # dans l'ordre d'arrivée : leur index est celui de cup.Cup
        self.cup = None  # cup.Cup une fois lancé
        self.created = now
        self.deadline = 0.0  # fin du délai du tour en cours (time.time), 0 : aucun
        self.step = None  # tour en cours : quand il change, le délai repart
        self.version = 1
        self.asked = {}  # clé du match -> numéros des comptes qui ont cliqué « jouer » pendant ce tour
        self.over_at = 0.0

    def index_of(self, player_id):
        for i, m in enumerate(self.members):
            if m.player_id == player_id:
                return i
        return -1

    def active(self):
        return [m for m in self.members if not m.left]

    def to_dict(self):
        return dict(id=self.id, code=self.code, owner=self.owner, settings=self.settings, size=self.size,
                    members=[m.to_dict() for m in self.members], created=self.created, deadline=self.deadline,
                    step=self.step, version=self.version, asked={str(k): v for k, v in self.asked.items()},
                    over_at=self.over_at, cup=self.cup.to_dict() if self.cup else None)

    @classmethod
    def from_dict(cls, d):
        c = cls(d["id"], d["code"], d["owner"], d["settings"], d["size"], d["created"])
        c.members = [Member.from_dict(m) for m in d["members"]]
        c.deadline = d["deadline"]
        c.step = d["step"]
        c.version = d["version"]
        c.asked = {int(k): list(v) for k, v in d["asked"].items()}
        c.over_at = d["over_at"]
        c.cup = C.Cup.from_dict(d["cup"]) if d["cup"] else None
        return c


class Cups:
    def __init__(self, db, rng=None, size=16, keep_over=24 * 3600, max_cups=200, fixed_code=None, delay_scale=60.0,
                 clock=time.time):
        if size not in SIZES:
            raise ValueError("tournoi de %d joueurs : %s" % (size, SIZES))
        self.clock = clock
        self.db = db  # store.Database, None : rien n'est gardé (tests)
        self.rng = rng or random.Random()
        self.size = size
        self.keep_over = keep_over  # un tournoi fini reste visible ce temps-là
        self.max_cups = max_cups
        self.fixed_code = fixed_code
        self.delay_scale = delay_scale  # secondes par minute de délai (tests : moins de 60)
        self.by_code = {}
        self.by_player = {}  # numéro du compte -> son tournoi (en cours, ou fini et pas encore quitté)
        self.want = {}  # numéro du compte -> (clé du match, heure) : il attend de jouer ce match
        self.next_id = 1
        self.log = lambda text: None
        if db is not None:
            for row_id, data in db.all("SELECT id, data FROM cups WHERE NOT closed"):
                try:
                    self.add(OnlineCup.from_dict(data if isinstance(data, dict) else json.loads(data)))
                except (ValueError, KeyError, TypeError) as e:
                    print("tournoi %d illisible dans la base : %s" % (row_id, e))
            self.next_id = 1 + (db.one("SELECT MAX(id) FROM cups")[0] or 0)

    def add(self, c):
        self.by_code[c.code] = c
        for m in c.members:
            if not m.left:
                self.by_player[m.player_id] = c
        self.next_id = max(self.next_id, c.id + 1)

    def save(self, c, now, closed=False):
        if self.db is None:
            return
        d = c.to_dict()
        if c.cup is not None:
            # pour le site (web/lib/cup.ts) : classement de chaque poule déjà départagé, avec le bilan de chacun
            d["table"] = [[dict(player=i, **c.cup.stats(i)) for i in c.cup.standings(gi)]
                          for gi in range(c.cup.n_groups)]
        data = json.dumps(d, separators=(",", ":"))
        self.db.execute("INSERT INTO cups (id, code, closed, created, updated, data) VALUES (%s, %s, %s, %s, %s, %s::jsonb)"
                        " ON CONFLICT (id) DO UPDATE SET code = EXCLUDED.code, closed = EXCLUDED.closed,"
                        " updated = EXCLUDED.updated, data = EXCLUDED.data",
                        (c.id, c.code, bool(closed), c.created, now, data))

    def new_code(self):
        if self.fixed_code:
            return None if self.fixed_code in self.by_code else self.fixed_code
        for _ in range(200):
            code = "".join(self.rng.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
            if code not in self.by_code:
                return code
        return None

    def close(self, c, now):
        self.by_code.pop(c.code, None)
        for pid, other in list(self.by_player.items()):
            if other is c:
                del self.by_player[pid]
        self.save(c, now, closed=True)

    # ------------------------------------------------------------ commandes

    def command(self, player, name, cmd, args, now, busy=()):
        """Une commande PKT_CUP d'un joueur (store.Player). Renvoie un code P.LGE_*. busy : comme pour tick."""
        if player is None:
            return P.LGE_NO_ACCOUNT
        c = self.by_player.get(player.id)
        i = c.index_of(player.id) if c else -1
        if i >= 0 and c.members[i].name != name:
            c.members[i].name = name
            self.save(c, now)
        if cmd == P.CP_CREATE:
            return self.create(player, name, args, now)
        if cmd == P.CP_JOIN:
            return self.join(player, name, args["code"], now)
        if c is None:
            return P.LGE_NONE
        if cmd == P.CP_START:
            return self.start(c, player, now)
        if cmd == P.CP_LEAVE:
            return self.leave(c, i, now)
        if cmd == P.CP_PLAY:
            return self.play(c, i, args["key"], now)
        if cmd == P.CP_SKIP:
            return self.skip(c, player, now, busy)
        if cmd == P.CP_FORFEIT:
            return self.forfeit(c, player, args["member"], now)
        return P.LGE_NONE

    def create(self, player, name, args, now):
        c = self.by_player.get(player.id)
        if c is not None and c.owner == player.id and c.cup is None:
            return P.LGE_NONE  # demande répétée
        delay, half = args["delay"], args["half"]
        if not DELAYS[0] <= delay <= DELAYS[1] or not 1 <= half <= 10:
            return P.LGE_BAD
        if len(self.by_code) >= self.max_cups:
            return P.LGE_LIMIT
        code = self.new_code()
        if code is None:
            return P.LGE_LIMIT
        if c is not None:
            self.leave(c, c.index_of(player.id), now)
        c = OnlineCup(self.next_id, code, player.id, dict(delay=delay, half=half), self.size, now)
        self.next_id += 1
        c.members.append(Member(player.id, name, player.elo))
        self.add(c)
        self.save(c, now)
        self.log("tournoi %s créé par %r : %d joueurs, délai %d min, mi-temps %d min" % (code, player, c.size, delay, half))
        return P.LGE_NONE

    def open_cup(self, player_id):
        """Sans code : le tournoi pas encore lancé, avec de la place, créé le plus récemment par un autre joueur."""
        best = None
        for c in self.by_code.values():
            if (c.cup is None and c.owner != player_id and len(c.members) < c.size
                    and (best is None or (c.created, c.id) > (best.created, best.id))):
                best = c
        return best

    def join(self, player, name, code, now):
        code = code.strip().upper()
        current = self.by_player.get(player.id)
        if not code:
            if current is not None and current.cup is None:
                return P.LGE_NONE  # déjà dans un tournoi qui attend (ou demande répétée)
            c = self.open_cup(player.id)
            if c is None:
                return P.LGE_UNKNOWN
            code = c.code
        c = self.by_code.get(code)
        if c is not None and current is c:
            return P.LGE_NONE
        if c is None:
            return P.LGE_UNKNOWN
        if c.cup is not None:
            return P.LGE_STARTED
        if len(c.members) >= c.size:
            return P.LGE_FULL
        if current is not None:
            self.leave(current, current.index_of(player.id), now)
        c.members.append(Member(player.id, name, player.elo))
        self.by_player[player.id] = c
        c.version += 1
        self.save(c, now)
        self.log("tournoi %s : %r entre (%d / %d)" % (code, player, len(c.members), c.size))
        return P.LGE_NONE

    def start(self, c, player, now):
        if c.cup is not None:
            return P.LGE_NONE  # demande répétée
        if c.owner != player.id:
            return P.LGE_NOT_OWNER
        if len(c.members) < c.size:
            return P.LGE_NOT_FULL
        cup = C.Cup(c.size)
        cup.start([m.elo for m in c.members], random.Random(self.rng.randrange(1 << 48)))
        c.cup = cup
        self.changed(c, now)
        self.log("tournoi %s lancé : poules %s" % (c.code, " / ".join(
            ", ".join(c.members[i].name for i in g) for g in cup.groups)))
        return P.LGE_NONE

    def leave(self, c, i, now):
        if i < 0:
            return P.LGE_NONE
        me = c.members[i]
        self.by_player.pop(me.player_id, None)
        self.want.pop(me.player_id, None)
        if c.cup is None:
            if me.player_id == c.owner:
                self.log("tournoi %s fermé : le créateur est parti avant le départ" % c.code)
                self.close(c, now)
                return P.LGE_NONE
            c.members.pop(i)
            c.version += 1
            self.save(c, now)
            self.log("tournoi %s : %s sort" % (c.code, me.name))
            return P.LGE_NONE
        self.drop(c, i, "abandonne")
        self.changed(c, now)
        if not c.active():
            self.close(c, now)
        return P.LGE_NONE

    def drop(self, c, i, why):
        """Tournoi lancé : le joueur n'y joue plus, ses matchs sont perdus par forfait. Sans changed()."""
        me = c.members[i]
        self.by_player.pop(me.player_id, None)
        self.want.pop(me.player_id, None)
        if me.left:
            return
        me.left = True
        if not c.cup.over:
            c.cup.drop(i)
            self.log("tournoi %s : %s %s, ses matchs sont perdus par forfait" % (c.code, me.name, why))
        if me.player_id == c.owner and c.active():
            c.owner = c.active()[0].player_id

    def forfeit(self, c, player, member, now):
        """Le créateur déclare forfait un autre joueur du tournoi lancé."""
        if c.owner != player.id:
            return P.LGE_NOT_OWNER
        if c.cup is None or c.cup.over or not 0 <= member < len(c.members):
            return P.LGE_NONE
        target = c.members[member]
        if target.left or target.player_id == player.id:
            return P.LGE_NONE  # déjà parti (commande redite), ou lui-même : c'est « quitter »
        self.drop(c, member, "déclaré forfait par le créateur")
        self.changed(c, now)
        return P.LGE_NONE

    def play(self, c, i, key, now):
        if c.cup is None or i < 0 or c.members[i].left or key not in c.cup.pending():
            return P.LGE_REFUSED
        m = c.cup.matches[key]
        if i not in (m.a, m.b):
            return P.LGE_REFUSED
        pid = c.members[i].player_id
        self.want[pid] = (key, now)
        asked = c.asked.setdefault(key, [])
        if pid not in asked:
            asked.append(pid)
            self.save(c, now)
        return P.LGE_NONE

    def skip(self, c, player, now, busy=()):
        if c.owner != player.id:
            return P.LGE_NOT_OWNER
        if c.cup is None or c.cup.over:
            return P.LGE_NONE
        done = self.close_round(c, busy)
        self.log("tournoi %s : tour passé par le créateur, %d matchs tranchés" % (c.code, len(done)))
        self.changed(c, now)
        return P.LGE_NONE

    def close_round(self, c, busy=()):
        keep = {k for (cup_id, k) in busy if cup_id == c.id}

        def present(k, i):
            return 0 <= i < len(c.members) and c.members[i].player_id in c.asked.get(k, ())

        done = c.cup.close_round(present, keep)
        for k in done:
            m = c.cup.matches[k]
            self.log("tournoi %s : %s tranché au délai (%s)" % (c.code, self.key_name(c, k), {
                C.FORFEIT_A: "forfait de %s" % self.name(c, m.a), C.FORFEIT_B: "forfait de %s" % self.name(c, m.b),
                C.DOUBLE: "forfait des deux"}.get(m.state, "?")))
        return done

    # ------------------------------------------------------------ matchs (rooms.Lobby)

    def pairing(self, player_id, now):
        """Ce joueur attend de jouer son match, et l'autre l'attend aussi : renvoie (tournoi, clé, numéro du compte de
        l'hôte (premier nommé du match), de l'invité), sinon None."""
        c = self.by_player.get(player_id)
        want = self.want.get(player_id)
        if c is None or c.cup is None or want is None or now - want[1] > WANT_FRESH:
            return None
        key = want[0]
        if key not in c.cup.pending():
            return None
        m = c.cup.matches[key]
        home, away = c.members[m.a], c.members[m.b]
        if home.left or away.left:
            return None
        other = away if home.player_id == player_id else home
        theirs = self.want.get(other.player_id)
        if theirs is None or theirs[0] != key or now - theirs[1] > WANT_FRESH:
            return None
        return c, key, home.player_id, away.player_id

    def match_result(self, cup_id, key, goals_host, goals_guest):
        """Match compté par le salon (rooms.Lobby.settle). Renvoie True s'il entre dans le tournoi."""
        now = self.clock()
        c = next((x for x in self.by_code.values() if x.id == cup_id), None)
        if c is None or c.cup is None:
            return False
        res = c.cup.report(key, min(goals_host, 30), min(goals_guest, 30))
        if res is not True:
            self.log("tournoi %s : %s %d-%d pas retenu (%s)" % (c.code, self.key_name(c, key), goals_host, goals_guest,
                                                               "nul dans le tableau, à rejouer" if res is None else "plus à jouer"))
            return False
        self.log("tournoi %s : %s %d-%d" % (c.code, self.key_name(c, key), goals_host, goals_guest))
        self.changed(c, now)
        return True

    # ------------------------------------------------------------ temps

    def changed(self, c, now):
        """L'état du tournoi a changé : nouvelle version ; nouveau tour -> le délai repart."""
        c.version += 1
        cup = c.cup
        step = cup.round if cup and not cup.over else None
        if step != c.step:
            c.step = step
            c.asked = {}
            delay = c.settings["delay"]
            c.deadline = now + delay * self.delay_scale if delay and step is not None else 0.0
            if cup and cup.over and not c.over_at:
                c.over_at = now
                self.log("tournoi %s fini : champion %s" % (c.code, self.name(c, cup.champion)))
        self.save(c, now)

    def tick(self, now, busy=()):
        """Une fois par seconde : délais dépassés, tournois finis depuis longtemps. busy : (tournoi, clé) des matchs
        en cours dans un salon."""
        for c in list(self.by_code.values()):
            cup = c.cup
            if cup is None:
                continue
            if cup.over:
                if now - c.over_at > self.keep_over:
                    self.close(c, now)
                continue
            if c.deadline and now >= c.deadline:
                done = self.close_round(c, busy)
                if done:
                    self.log("tournoi %s : délai du tour dépassé, %d matchs tranchés" % (c.code, len(done)))
                    self.changed(c, now)
                # sinon les matchs qui restent se jouent dans un salon : on attend leur fin

    # ------------------------------------------------------------ ce que voit un joueur

    def view(self, player, now, presence):
        """Pour make_cup_info. presence(numéro du compte) -> drapeaux LGM_ONLINE / LGM_BUSY."""
        if player is None:
            return None
        c = self.by_player.get(player.id)
        if c is None:
            return None
        cup = c.cup
        me = c.index_of(player.id)
        my_key = cup.next_match(me) if cup is not None and me >= 0 and not c.members[me].left else None
        members = []
        for i, m in enumerate(c.members):
            flags = presence(m.player_id)
            if m.player_id == player.id:
                flags |= P.LGM_ME
            if m.player_id == c.owner:
                flags |= P.LGM_OWNER
            if m.left:
                flags |= P.LGM_LEFT
            want = self.want.get(m.player_id)
            if (my_key is not None and want is not None and want[0] == my_key and now - want[1] <= WANT_FRESH
                    and m.player_id != player.id):
                flags |= P.LGM_WAITING
            row = dict(name=m.name, flags=flags, group=C.NONE, rank=C.NONE,
                       stats=dict(played=0, won=0, drawn=0, lost=0, gf=0, ga=0, pts=0))
            if cup is not None:
                row["group"] = cup.group_of(i)
                row["rank"] = cup.rank_in_group(i)
                row["stats"] = cup.stats(i)
            members.append(row)
        flags = (P.LGF_OWNER if c.owner == player.id else 0) | (P.LGF_STARTED if cup else 0)
        if cup is not None and cup.over:
            flags |= P.LGF_OVER
        deadline = int(max(0, c.deadline - now)) if c.deadline and cup and not cup.over else -1
        return dict(code=c.code, flags=flags, version=c.version, delay=c.settings["delay"], half=c.settings["half"],
                    size=c.size, deadline=deadline, round=cup.round if cup else C.NONE,
                    rounds=cup.rounds if cup else 0, groups=cup.n_groups if cup else c.size // C.GROUP_SIZE,
                    me=me, my_key=my_key if my_key is not None else C.NONE,
                    champion=cup.champion if cup and cup.over else C.NONE, members=members,
                    matches=[dict(a=m.a, b=m.b, ga=m.ga, gb=m.gb, state=m.state, round=m.round, group=m.group,
                                  winner=m.winner) for m in cup.matches] if cup else [])

    @staticmethod
    def name(c, i):
        return c.members[i].name if 0 <= i < len(c.members) else "?"

    def key_name(self, c, key):
        m = c.cup.matches[key]
        where = "poule %s, tour %d" % ("ABCD"[m.group], m.round + 1) if m.group != C.NONE else "tableau, tour %d" % (m.round + 1)
        return "%s : %s contre %s" % (where, self.name(c, m.a), self.name(c, m.b))
