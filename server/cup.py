"""Tournoi en ligne, la logique seule (pas de réseau, pas de base) : 16 joueurs humains en 4 poules de 4, puis les deux
premiers de chaque poule en quarts de finale, demies, finale. Pas d'IA : chaque match oppose deux joueurs, qui
choisissent leur équipe avant chaque match. Voir notes/online-cup.md ; cups.py s'occupe des joueurs et des délais.

- Joueurs : index 0..n-1 dans la liste des membres du tournoi (cups.Member), n = 4, 8 ou 16 (1, 2 ou 4 poules ;
  4 et 8 servent aux tests).
- Poules tirées par chapeaux d'Elo en ligne : les 4 meilleurs dans 4 poules différentes, et ainsi de suite.
- Un tour à la fois : les 3 tours de poule (2 matchs par poule et par tour), puis chaque tour du tableau. Le tour
  suivant s'ouvre quand tous les matchs du tour sont tranchés.
- Poules : 3 points la victoire, 1 le nul. Égalité : points, différence de buts, buts marqués, puis les mêmes
  critères entre les seuls joueurs à égalité, puis le tirage au sort fait au départ (lot).
- Tableau : 1er A contre 2e B, etc. ; les deux premiers d'une même poule ne se retrouvent qu'en finale. Un nul n'y
  compte pas (le jeu joue le but en or) : le match est à rejouer.
- Forfait : 3-0 pour l'autre. Forfait des deux : défaite des deux en poule (0-0, pas de point) ; dans le tableau,
  le mieux classé en poule passe.
"""
import random

GROUP_SIZE = 4
GROUP_ROUNDS = 3
# paires de places dans une poule (index dans la poule), par tour
GROUP_PAIRS = (((0, 1), (2, 3)), ((0, 2), (1, 3)), ((3, 0), (2, 1)))
# premier tour du tableau : ((place, poule), (place, poule)), places comptées à partir de 0
FIRST_KO = {
    1: (((0, 0), (1, 0)),),
    2: (((0, 0), (1, 1)), ((0, 1), (1, 0))),
    4: (((0, 0), (1, 1)), ((0, 2), (1, 3)), ((0, 1), (1, 0)), ((0, 3), (1, 2))),
}
FORFEIT_GOALS = 3

# état d'un match
PENDING = 0
PLAYED = 1
FORFEIT_A = 2  # A forfait : B gagne 3-0
FORFEIT_B = 3  # B forfait : A gagne 3-0
DOUBLE = 4  # les deux forfaits (en poule : défaite des deux ; dans le tableau, `winner` dit qui passe)

NONE = -1


class Match:
    __slots__ = ("a", "b", "ga", "gb", "state", "round", "group", "winner")

    def __init__(self, a, b, rnd, group):
        self.a = a  # index du joueur, NONE tant que le tableau ne le connaît pas
        self.b = b
        self.ga = 0
        self.gb = 0
        self.state = PENDING
        self.round = rnd
        self.group = group  # NONE dans le tableau
        self.winner = NONE

    def to_list(self):
        return [self.a, self.b, self.ga, self.gb, self.state, self.round, self.group, self.winner]

    @classmethod
    def from_list(cls, v):
        m = cls(v[0], v[1], v[5], v[6])
        m.ga, m.gb, m.state, m.winner = v[2], v[3], v[4], v[7]
        return m


class Cup:
    def __init__(self, n_players):
        if n_players % GROUP_SIZE or n_players // GROUP_SIZE not in FIRST_KO:
            raise ValueError("tournoi de %d joueurs : 4, 8 ou 16" % n_players)
        self.n = n_players
        self.n_groups = n_players // GROUP_SIZE
        self.groups = []  # poule -> index des joueurs, dans l'ordre des chapeaux
        self.lot = []  # tirage au sort fait au départ, dernier critère d'égalité (plus grand = mieux)
        self.matches = []
        self.round = 0
        ko_rounds = 0
        while (1 << ko_rounds) < 2 * self.n_groups:
            ko_rounds += 1
        self.rounds = GROUP_ROUNDS + ko_rounds
        self.left = set()  # joueurs partis ou déclarés forfait : leurs matchs sont perdus d'office
        self.over = False
        self.champion = NONE

    # ------------------------------------------------------------ départ

    def start(self, elos, rng=None):
        """elos[i] : Elo en ligne du joueur i (chapeaux). Tire les poules et ouvre le premier tour."""
        rng = rng or random.Random()
        if len(elos) != self.n:
            raise ValueError("il faut %d joueurs" % self.n)
        self.lot = list(range(self.n))
        rng.shuffle(self.lot)
        order = sorted(range(self.n), key=lambda i: (-elos[i], -self.lot[i]))
        g = self.n_groups
        self.groups = [[] for _ in range(g)]
        for pot in range(GROUP_SIZE):
            members = order[pot * g:(pot + 1) * g]
            rng.shuffle(members)
            for k, i in enumerate(members):
                self.groups[k].append(i)
        for rnd, pairs in enumerate(GROUP_PAIRS):
            for gi, group in enumerate(self.groups):
                for x, y in pairs:
                    self.matches.append(Match(group[x], group[y], rnd, gi))
        self.round = 0
        self.settle_left()

    # ------------------------------------------------------------ lecture

    def group_of(self, i):
        for gi, group in enumerate(self.groups):
            if i in group:
                return gi
        return NONE

    def current(self):
        """Index des matchs du tour en cours."""
        return [k for k, m in enumerate(self.matches) if m.round == self.round]

    def pending(self):
        """Index des matchs du tour en cours pas encore tranchés."""
        if self.over:
            return []
        return [k for k in self.current() if self.matches[k].state == PENDING]

    def next_match(self, i):
        """Le match à jouer du joueur i dans le tour en cours, None s'il n'en a pas."""
        for k in self.pending():
            m = self.matches[k]
            if i in (m.a, m.b):
                return k
        return None

    def is_ko(self, k):
        return self.matches[k].group == NONE

    def stats(self, i):
        """Bilan du joueur i en poule : dict(played, won, drawn, lost, gf, ga, pts)."""
        s = dict(played=0, won=0, drawn=0, lost=0, gf=0, ga=0, pts=0)
        for m in self.matches:
            if m.group == NONE or m.state == PENDING or i not in (m.a, m.b):
                continue
            self.add(s, m, i)
        return s

    @staticmethod
    def add(s, m, i):
        mine, theirs = (m.ga, m.gb) if i == m.a else (m.gb, m.ga)
        s["played"] += 1
        s["gf"] += mine
        s["ga"] += theirs
        if m.state == DOUBLE:
            s["lost"] += 1
        elif mine > theirs:
            s["won"] += 1
            s["pts"] += 3
        elif mine == theirs:
            s["drawn"] += 1
            s["pts"] += 1
        else:
            s["lost"] += 1

    def standings(self, gi):
        """Les joueurs de la poule, du premier au dernier."""
        group = self.groups[gi]
        full = {i: self.stats(i) for i in group}

        def crit(s):
            return (s["pts"], s["gf"] - s["ga"], s["gf"])

        def among(players):
            """Les mêmes critères dans les seuls matchs entre ces joueurs."""
            out = {i: dict(played=0, won=0, drawn=0, lost=0, gf=0, ga=0, pts=0) for i in players}
            for m in self.matches:
                if m.group == gi and m.state != PENDING and m.a in out and m.b in out:
                    self.add(out[m.a], m, m.a)
                    self.add(out[m.b], m, m.b)
            return out

        ranked = sorted(group, key=lambda i: crit(full[i]), reverse=True)
        out = []
        k = 0
        while k < len(ranked):
            tied = [i for i in ranked[k:] if crit(full[i]) == crit(full[ranked[k]])]
            if len(tied) > 1:
                h2h = among(tied)
                tied.sort(key=lambda i: (crit(h2h[i]), self.lot[i]), reverse=True)
            out += tied
            k += len(tied)
        return out

    def rank_in_group(self, i):
        gi = self.group_of(i)
        return self.standings(gi).index(i) if gi != NONE else NONE

    def seed_key(self, i):
        """Pour départager deux joueurs du tableau qui ont tous les deux fait forfait : place en poule, puis bilan."""
        s = self.stats(i)
        return (-self.rank_in_group(i), s["pts"], s["gf"] - s["ga"], s["gf"], self.lot[i])

    def ko_winner(self, k):
        m = self.matches[k]
        if m.state == PENDING:
            return NONE
        if m.state == DOUBLE:
            return m.winner
        if m.state == FORFEIT_A:
            return m.b
        if m.state == FORFEIT_B:
            return m.a
        return m.a if m.ga > m.gb else m.b

    # ------------------------------------------------------------ résultats

    def report(self, k, ga, gb):
        """Score d'un match joué (buts de A, de B). True s'il compte, None si c'est un nul du tableau (à rejouer),
        False s'il n'est pas à jouer."""
        if k not in self.pending():
            return False
        m = self.matches[k]
        if m.group == NONE and ga == gb:
            return None
        m.ga, m.gb, m.state = ga, gb, PLAYED
        self.advance()
        return True

    def forfeit(self, k, loser_a, loser_b):
        """Tranche un match pas joué : forfait de A, de B, ou des deux. Sans advance()."""
        m = self.matches[k]
        if m.state != PENDING:
            return
        if loser_a and loser_b:
            m.state = DOUBLE
            m.ga = m.gb = 0
            if m.group == NONE:
                m.winner = max((m.a, m.b), key=self.seed_key)
        elif loser_a:
            m.state, m.ga, m.gb = FORFEIT_A, 0, FORFEIT_GOALS
        elif loser_b:
            m.state, m.ga, m.gb = FORFEIT_B, FORFEIT_GOALS, 0

    def drop(self, i):
        """Le joueur i quitte le tournoi (ou est déclaré forfait) : ses matchs à venir sont perdus d'office."""
        if i in self.left or self.over:
            self.left.add(i)
            return
        self.left.add(i)
        self.settle_left()

    def settle_left(self):
        """Les matchs du tour d'un joueur parti sont tranchés tout de suite (forfait), puis le tournoi avance."""
        for k in self.pending():
            m = self.matches[k]
            if m.a in self.left or m.b in self.left:
                self.forfeit(k, m.a in self.left, m.b in self.left)
        self.advance()

    def close_round(self, present, keep=()):
        """Délai du tour dépassé, ou le créateur le passe : chaque match pas joué (sauf ceux de keep, en cours dans
        un salon) est tranché. present(k, i) : le joueur i a demandé à jouer le match k (« jouer » cliqué). Celui qui
        l'a demandé gagne par forfait ; aucun ou les deux : forfait des deux. Renvoie les matchs tranchés."""
        done = []
        for k in self.pending():
            if k in keep:
                continue
            m = self.matches[k]
            pa, pb = present(k, m.a), present(k, m.b)
            both = pa == pb
            self.forfeit(k, both or not pa, both or not pb)
            done.append(k)
        self.advance()
        return done

    def advance(self):
        """Tour fini : le suivant s'ouvre (poules -> tableau -> finale), autant de fois qu'il le faut."""
        while not self.over and not self.pending():
            if self.round + 1 >= self.rounds:
                self.over = True
                final = [k for k in self.current()]
                self.champion = self.ko_winner(final[0]) if final else NONE
                return
            done = self.current()
            self.round += 1
            if self.round == GROUP_ROUNDS:
                tables = [self.standings(gi) for gi in range(self.n_groups)]
                for (pa, ga), (pb, gb) in FIRST_KO[self.n_groups]:
                    self.matches.append(Match(tables[ga][pa], tables[gb][pb], self.round, NONE))
            elif self.round > GROUP_ROUNDS:
                winners = [self.ko_winner(k) for k in done]
                for x in range(0, len(winners), 2):
                    self.matches.append(Match(winners[x], winners[x + 1], self.round, NONE))
            for k in self.pending():
                m = self.matches[k]
                if m.a in self.left or m.b in self.left:
                    self.forfeit(k, m.a in self.left, m.b in self.left)

    # ------------------------------------------------------------ base

    def to_dict(self):
        return dict(n=self.n, groups=self.groups, lot=self.lot, matches=[m.to_list() for m in self.matches],
                    round=self.round, left=sorted(self.left), over=self.over, champion=self.champion)

    @classmethod
    def from_dict(cls, d):
        c = cls(d["n"])
        c.groups = [list(g) for g in d["groups"]]
        c.lot = list(d["lot"])
        c.matches = [Match.from_list(v) for v in d["matches"]]
        c.round = d["round"]
        c.left = set(d["left"])
        c.over = d["over"]
        c.champion = d["champion"]
        return c
