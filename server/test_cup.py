"""Tests de la logique du tournoi (cup.py) et des tournois du serveur (cups.py), sans réseau ni base.

    python server\\test_cup.py

- Tournois au hasard de 4, 8 et 16 joueurs : scores, nuls du tableau à rejouer, départs, délais dépassés. Chacun va
  au bout, chaque joueur joue 3 matchs de poule contre les 3 autres de sa poule, le tableau a le bon nombre de
  matchs, le champion a gagné tous ses matchs du tableau, l'état se relit à l'identique.
- Cas choisis : chapeaux du tirage, départage, forfaits au délai, forfait déclaré par le créateur.
"""
import json
import random
import sys

import cup as C
import cups as CS
import protocol as P

failures = 0


def check(cond, what):
    global failures
    if not cond:
        failures += 1
        print("ÉCHEC :", what)


class FakePlayer:
    def __init__(self, pid, name, elo=1000):
        self.id = pid
        self.name = name
        self.elo = elo

    def __repr__(self):
        return self.name


def play_random(seed):
    rng = random.Random(seed)
    n = rng.choice((4, 8, 16))
    c = C.Cup(n)
    c.start([rng.randint(300, 2000) for _ in range(n)], random.Random(seed))
    guard = 0
    while not c.over:
        guard += 1
        if guard > 500:
            check(False, "tournoi %d sans fin" % seed)
            return
        roll = rng.random()
        if roll < 0.03 and len(c.left) < n:
            c.drop(rng.choice([i for i in range(n) if i not in c.left]))
            continue
        if roll < 0.08:
            asked = {(k, i) for k in c.pending() for i in range(n) if rng.random() < 0.5}
            c.close_round(lambda k, i: (k, i) in asked)
            continue
        pending = c.pending()
        if not pending:
            check(False, "tour sans match mais pas fini (%d)" % seed)
            return
        k = rng.choice(pending)
        res = c.report(k, rng.randint(0, 4), rng.randint(0, 4))
        check(res in (True, None), "résultat refusé d'un match à jouer (%d)" % seed)
        if res is None:
            check(c.is_ko(k) and c.matches[k].state == C.PENDING, "nul hors tableau à rejouer (%d)" % seed)
    # poules : chaque joueur a affronté les 3 autres de sa poule
    for gi, group in enumerate(c.groups):
        for i in group:
            opp = sorted([m.b if m.a == i else m.a for m in c.matches if m.group == gi and i in (m.a, m.b)])
            check(opp == sorted(j for j in group if j != i), "poule %d : adversaires de %d %s (%d)" % (gi, i, opp, seed))
    check(sorted(i for g in c.groups for i in g) == list(range(n)), "chaque joueur dans une poule (%d)" % seed)
    ko = [m for m in c.matches if m.group == C.NONE]
    check(len(ko) == 2 * c.n_groups - 1, "tableau de %d matchs pour %d poules (%d)" % (len(ko), c.n_groups, seed))
    check(all(m.state != C.PENDING for m in c.matches), "match pas tranché à la fin (%d)" % seed)
    check(c.champion != C.NONE, "pas de champion (%d)" % seed)
    for k, m in enumerate(c.matches):
        if m.group == C.NONE and c.champion in (m.a, m.b):
            check(c.ko_winner(k) == c.champion, "le champion a perdu un match du tableau (%d)" % seed)
    for k, m in enumerate(c.matches):
        if m.group == C.NONE and m.state == C.PLAYED:
            check(m.ga != m.gb, "nul compté dans le tableau (%d)" % seed)
    # les deux premiers d'une même poule ne se croisent qu'en finale
    if c.n_groups > 1:
        first = [m for m in ko if m.round == C.GROUP_ROUNDS]
        for m in first:
            check(c.group_of(m.a) != c.group_of(m.b), "même poule au premier tour du tableau (%d)" % seed)
    again = C.Cup.from_dict(json.loads(json.dumps(c.to_dict())))
    check(again.to_dict() == c.to_dict(), "état relu différent (%d)" % seed)


def test_pots():
    c = C.Cup(16)
    elos = [2000 - 100 * i for i in range(16)]
    c.start(elos, random.Random(1))
    for g in c.groups:
        pots = sorted(i // 4 for i in g)
        check(pots == [0, 1, 2, 3], "un joueur de chaque chapeau par poule : %s" % g)
    check(len(c.pending()) == 8, "8 matchs au premier tour")


def test_tiebreak():
    c = C.Cup(4)
    c.start([1000] * 4, random.Random(2))
    g = c.groups[0]
    a, b, x, y = g
    # tour 1 : a-b 1-0, x-y 0-0 ; tour 2 : a-x 0-1, b-y 2-0 ; tour 3 : y-a 0-1, x-b 0-3
    results = {(a, b): (1, 0), (x, y): (0, 0), (a, x): (0, 1), (b, y): (2, 0), (y, a): (0, 1), (x, b): (0, 3)}
    for _ in range(3):
        for k in c.pending():
            m = c.matches[k]
            c.report(k, *results[(m.a, m.b)])
    # a : 6 pts (+1), b : 6 pts (+4), x : 4 pts (-2), y : 1 pt (-3) -> b, a, x, y
    check(c.standings(0) == [b, a, x, y], "classement %s attendu %s" % (c.standings(0), [b, a, x, y]))
    final = c.matches[c.pending()[0]]
    check((final.a, final.b) == (b, a), "finale à 4 : 1er contre 2e")
    k = c.pending()[0]
    check(c.report(k, 1, 1) is None, "nul en finale : à rejouer")
    check(c.report(k, 2, 1) is True and c.over and c.champion == b, "finale jouée, champion")


def test_head_to_head():
    c = C.Cup(4)
    c.start([1000] * 4, random.Random(3))
    a, b, x, y = c.groups[0]
    # a et b à égalité parfaite sauf leur match (a gagne 2-1) ; x et y derrière
    results = {(a, b): (2, 1), (x, y): (0, 0), (a, x): (0, 1), (b, y): (1, 0), (y, a): (0, 2), (x, b): (0, 1)}
    # a : V 2-1, D 0-1, V 2-0 -> 6 pts, +2, 4 buts ; b : D 1-2, V 1-0, V 1-0 -> 6 pts, +1 : pas encore l'égalité
    results[(x, b)] = (0, 2)  # b : 6 pts, +2, 4 buts : égalité parfaite avec a
    for _ in range(3):
        for k in c.pending():
            m = c.matches[k]
            c.report(k, *results[(m.a, m.b)])
    check(c.standings(0)[:2] == [a, b], "départage au match entre eux : %s" % c.standings(0))


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_server_cups():
    clock = Clock()
    cs = CS.Cups(None, rng=random.Random(5), size=4, fixed_code="TEST", clock=clock)
    players = [FakePlayer(i + 1, "J%d" % (i + 1), 1000 + 50 * i) for i in range(4)]
    now = clock()
    check(cs.command(players[0], "J1", P.CP_CREATE, dict(delay=10, half=4), now) == P.LGE_NONE, "création")
    check(cs.command(players[1], "J2", P.CP_JOIN, dict(code=""), now) == P.LGE_NONE, "entrée sans code")
    check(cs.command(players[0], "J1", P.CP_START, {}, now) == P.LGE_NOT_FULL, "lancé incomplet refusé")
    check(cs.command(players[1], "J2", P.CP_START, {}, now) == P.LGE_NOT_OWNER, "lancé par un autre refusé")
    for p in players[2:]:
        check(cs.command(p, p.name, P.CP_JOIN, dict(code="test"), now) == P.LGE_NONE, "entrée par le code")
    check(cs.command(FakePlayer(9, "J9"), "J9", P.CP_JOIN, dict(code="TEST"), now) == P.LGE_FULL, "complet")
    check(cs.command(players[0], "J1", P.CP_START, {}, now) == P.LGE_NONE, "lancé")
    c = cs.by_code["TEST"]
    check(c.deadline == now + 600, "délai du premier tour")
    view = cs.view(players[0], now, lambda pid: P.LGM_ONLINE)
    raw = P.make_cup_info(7, P.LGE_NONE, view)
    back = P.read_cup_info(raw)["cup"]
    check(back is not None and back["code"] == "TEST" and len(back["members"]) == 4 and len(back["matches"]) == 6,
          "paquet relu : %r" % ((back and (back["code"], len(back["members"]), len(back["matches"]))),))
    check(back["me"] == 0 and back["my_key"] == view["my_key"] and back["deadline"] == 600, "mon match dans le paquet")
    # premier tour : un seul joueur du premier match clique « jouer », l'autre match personne
    k1, k2 = c.cup.pending()
    m1 = c.cup.matches[k1]
    pa = next(p for p in players if p.id == c.members[m1.a].player_id)
    check(cs.command(pa, pa.name, P.CP_PLAY, dict(key=k1), now) == P.LGE_NONE, "jouer")
    check(cs.pairing(pa.id, now) is None, "pas de salon : l'autre n'attend pas")
    other = next(p for p in players if p.id == c.members[m1.b].player_id)
    cs.command(other, other.name, P.CP_PLAY, dict(key=k1), now + 1)
    pair = cs.pairing(other.id, now + 1)
    check(pair is not None and pair[1] == k1 and pair[2] == pa.id, "salon pour les deux")
    # le match k1 se joue dans un salon pendant que le délai tombe : il est épargné, k2 forfait des deux
    clock.t = now + 601
    cs.tick(clock(), busy={(c.id, k1)})
    check(c.cup.matches[k2].state == C.DOUBLE, "personne n'a cliqué : forfait des deux")
    check(c.cup.matches[k1].state == C.PENDING and c.cup.round == 0, "match en cours épargné")
    check(cs.match_result(c.id, k1, 2, 1) is True and c.cup.round == 1, "score du salon, tour suivant")
    check(c.deadline == clock() + 600, "le délai repart au nouveau tour")
    # deuxième tour : forfait déclaré par le créateur
    victim = next(i for i in range(4) if c.members[i].player_id != players[0].id)
    check(cs.command(players[1] if players[1].id != c.owner else players[2], "x", P.CP_FORFEIT, dict(member=victim),
                     clock()) == P.LGE_NOT_OWNER, "forfait par un autre refusé")
    check(cs.command(players[0], "J1", P.CP_FORFEIT, dict(member=victim), clock()) == P.LGE_NONE, "forfait déclaré")
    check(c.members[victim].left and all(c.cup.matches[k].state != C.PENDING for k in c.cup.current()
                                          if victim in (c.cup.matches[k].a, c.cup.matches[k].b)), "matchs du forfait perdus")
    # le créateur passe les tours jusqu'à la fin, celui qui clique gagne
    guard = 0
    while not c.cup.over and guard < 20:
        guard += 1
        for k in c.cup.pending():
            m = c.cup.matches[k]
            p = next(p for p in players if p.id == c.members[m.a].player_id)
            if not c.members[m.a].left:
                cs.command(p, p.name, P.CP_PLAY, dict(key=k), clock())
        cs.command(players[0], "J1", P.CP_SKIP, {}, clock())
    check(c.cup.over and c.cup.champion != C.NONE, "tournoi fini à force de passer les tours")
    check(c.cup.champion != victim, "le joueur forfait n'est pas champion")
    view = cs.view(players[0], clock(), lambda pid: 0)
    check(view["flags"] & P.LGF_OVER and view["champion"] == c.cup.champion, "fin vue par le joueur")
    # le créateur quitte avant le départ : le tournoi est fermé
    cs2 = CS.Cups(None, rng=random.Random(6), size=4, clock=clock)
    cs2.command(players[0], "J1", P.CP_CREATE, dict(delay=0, half=3), clock())
    cs2.command(players[1], "J2", P.CP_JOIN, dict(code=""), clock())
    cs2.command(players[0], "J1", P.CP_LEAVE, {}, clock())
    check(not cs2.by_code and not cs2.by_player, "créateur parti avant le départ : tournoi fermé")
    check(cs2.command(players[0], "J1", P.CP_CREATE, dict(delay=99999, half=3), clock()) == P.LGE_BAD, "délai refusé")
    # sauvegarde
    again = CS.OnlineCup.from_dict(json.loads(json.dumps(c.to_dict())))
    check(again.to_dict() == c.to_dict(), "tournoi relu différent")


def main():
    test_pots()
    test_tiebreak()
    test_head_to_head()
    test_server_cups()
    for seed in range(3000):
        play_random(seed)
    print("tournois : %s" % ("OK" if not failures else "%d échecs" % failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
