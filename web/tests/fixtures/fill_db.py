"""Base de test du site (tests/integration) : petite base connue, écrite par le code du serveur de jeu
(server/store.py, league.py, leagues.py) comme en production. Vide la base de test (TEST_DATABASE_URL, nom
contenant « test »), la remplit, puis affiche en JSON ce que les tests doivent retrouver (numéros, tags, Elo).

    python web/tests/fixtures/fill_db.py

Code de sortie 3 : Postgres injoignable (les tests sont alors sautés, ou échouent avec REQUIRE_DB=1).
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "server"))

import psycopg  # noqa: E402

import league as L  # noqa: E402
import protocol as P  # noqa: E402
import store  # noqa: E402
import testdb  # noqa: E402
from cups import Cups  # noqa: E402
from leagues import Leagues, Member, OnlineLeague  # noqa: E402

TACTIC = "BETON;LIBERO,STOPPEUR,DEFENSEUR,DEFENSEUR,MILIEU,PIVOT;-;-;-;-"
HOUR = 3600


def token(n):
    return "jeton%027d" % n


def team(goals=(), shots=(), supers=(), possession=50, max_deficit=0, scorer=5):
    """Statistiques d'une équipe (protocol.read_match_stats). goals : minutes (ou (minute, numéro, csc)) ;
    shots : (minute, profondeur, latéral, résultat) ; supers : (minute, type)."""
    goals = [g if isinstance(g, tuple) else (g, scorer, False) for g in goals]
    players = [dict(number=n, slot=n - 1 if n else -1, goals=sum(1 for g in goals if g[1] == n and not g[2]),
                    shots=sum(1 for s in shots if n == scorer), passes=10, passes_ok=8, recoveries=2,
                    distance=1000 + 100 * n, depth=0.5, lateral=0.5, origin_role=None) for n in range(7)]
    return dict(shots=len(shots), possession=possession, passes_ok=40, passes=50, recoveries=12, saves=3,
                supers=len(supers), super_types=1, max_deficit=max_deficit,
                goals=[dict(minute=m, number=n, own_goal=og) for m, n, og in goals],
                super_events=[dict(minute=m, type=t) for m, t in supers],
                shot_events=[dict(minute=m, number=scorer, depth=d, lateral=l, result=r) for m, d, l, r in shots],
                players=players, heatmap=list(range(96)), ball_heatmap=[1] * 96)


def stats(host, guest, golden=False):
    return dict(match_id=1, golden_goal=golden, heat_size=(12, 8), teams=[host, guest])


def side(player, name, animal, tactic=None):
    return dict(player=player, name=name, animal=animal, clothes=0, tactic=tactic)


def play_league(lg, rnd_scores, stop_after=None):
    """Joue les matchs des humains (résultats tirés de rnd_scores) et ferme les journées, jusqu'à la fin
    (ou après stop_after matchs). Renvoie les clés des matchs d'humains joués, dans l'ordre."""
    played = []
    while lg.phase != L.PHASE_OVER and (stop_after is None or len(played) < stop_after):
        keys = lg.pending_keys()
        if not keys:
            break
        key = keys[0]
        gh, gg = next(rnd_scores)
        if lg.report(key, gh, gg):
            played.append((key, gh, gg))
        if not lg.pending_keys():
            lg.close_step(())
    return played


def cups_url(url):
    """Base à part pour les tournois : leurs matchs changeraient tous les totaux de la base principale."""
    # adresse postgresql://… gardée telle quelle (le site la lit avec postgres.js), seul le nom de la base change
    base, _, query = url.partition("?")
    head, _, name = base.rpartition("/")
    return "%s/%s_cups%s" % (head, name, "?" + query if query else "")


def fill_cups(url, now):
    """Tournois (3.0), par le code du serveur (cups.py) : un fini à 4 (finale nulle rejouée), un en inscription, un
    fermé avant le départ (pas affiché)."""
    testdb.fresh_test_db(url)
    st = store.Store(url)
    yu, bob, chloe, yu2 = (st.login(token(n), name) for n, name in ((1, "yu"), (2, "Bob_%"), (4, "Chloé"), (3, "Yu")))
    lonely = st.login(token(5), "Jamais classé")
    cups = Cups(st.db, rng=random.Random(5), size=4, clock=lambda: now)
    cup_players = {p.id: (p, n) for p, n in ((yu, "yu"), (bob, "Bob_%"), (chloe, "Chloé"), (yu2, "Yu"))}
    cups.command(yu, "yu", P.CP_CREATE, dict(delay=0, half=4), now - 2 * 86400)
    done = cups.by_player[yu.id]
    for pid, (p, n) in cup_players.items():
        if pid != yu.id:
            cups.command(p, n, P.CP_JOIN, dict(code=done.code), now - 2 * 86400)
    cups.command(yu, "yu", P.CP_START, {}, now - 2 * 86400)
    cup_scores = iter([(2, 0), (1, 1), (0, 3), (2, 2), (1, 0), (4, 1), (1, 1), (2, 1)])
    cup_games = []  # (clé, numéro du match en base) dans l'ordre joué
    t = now - 40 * HOUR
    while not done.cup.over:
        for k in done.cup.pending():
            m = done.cup.matches[k]
            while True:
                gh, gg = next(cup_scores)
                (pa, na), (pb, nb) = cup_players[done.members[m.a].player_id], cup_players[done.members[m.b].player_id]
                mid, _ = st.record_match([side(pa, na, 14), side(pb, nb, 15)], (gh, gg), (gh, gg), kind="cup",
                                         rated=False, league=(done.id, k), half_seconds=240)
                t += HOUR
                with psycopg.connect(url, autocommit=True) as conn:
                    conn.execute("UPDATE matches SET played_at = to_timestamp(%s) WHERE id = %s", (t, mid))
                cup_games.append((k, mid))
                if cups.match_result(done.id, k, gh, gg):
                    break
    cups.close(done, now - 86400)
    cups.command(lonely, "Jamais classé", P.CP_CREATE, dict(delay=30, half=5), now - 600)
    cups.command(chloe, "Chloé", P.CP_CREATE, dict(delay=0, half=4), now - 300)
    cups.close(cups.by_player[chloe.id], now - 200)

    out = dict(url=url, code=done.code, champion=done.members[done.cup.champion].player_id, keys=len(done.cup.matches),
               games={k: mid for k, mid in cup_games}, replayed=len(cup_games) - len(done.cup.matches))
    st.close()
    return out


def main():
    url = os.environ.get("TEST_DATABASE_URL") or testdb.test_url()
    try:
        testdb.fresh_test_db(url)
    except psycopg.OperationalError as e:
        print("base de test injoignable : %s" % e, file=sys.stderr)
        sys.exit(3)
    st = store.Store(url)
    yu = st.login(token(1), "yu")
    bob = st.login(token(2), "Bob_%")
    yu2 = st.login(token(3), "Yu")
    chloe = st.login(token(4), "Chloé")
    lonely = st.login(token(5), "Jamais classé")
    st.set_solo(token(1), (700, 5, 3, 1, 1, 750))
    st.set_solo(token(5), (1300, 2, 2, 0, 0, 1300))

    matches = {}
    matches["first"], _ = st.record_match(
        [side(yu, "yu", 7, TACTIC), side(bob, "Bob_%", 3, "ORIGINE")], (2, 1), (2, 1), room_code="ABCD", stadium=2,
        started=time.time() - 600, half_seconds=240,
        stats=stats(team(goals=(10, 60), shots=((9, 0.9, 0.5, "goal"), (59, 0.95, 0.45, "goal"), (70, 0.6, 0.1, "missed")),
                         supers=((58, 0),), possession=55),
                    team(goals=((30, 2, False),), shots=((29, 0.92, 0.55, "goal"), (80, 0.75, 0.9, "saved")), possession=45)))
    matches["draw"], _ = st.record_match(
        [side(yu, "yu", 7, TACTIC), side(bob, "Bob_%", 3)], (0, 0), (0, 0), half_seconds=240,
        stats=stats(team(shots=((20, 0.8, 0.5, "saved"),)), team()))
    matches["big_win"], _ = st.record_match(
        [side(yu, "yu", 7, TACTIC), side(bob, "Bob_%", 3)], (4, 0), (4, 0), half_seconds=240,
        stats=stats(team(goals=(5, 15, 25, (35, 4, True))), team()))
    matches["forfeit"], _ = st.record_match(
        [side(chloe, "Chloé", 12), side(bob, "Bob_%", 13)], (1, 1), (0, 1), forfeit_side=0, half_seconds=240)
    matches["private"], _ = st.record_match(
        [side(yu2, "Yu", 12), side(None, "Copain", 1)], (1, 0), (1, 0), kind="private", rated=False, half_seconds=180)
    matches["comeback"], _ = st.record_match(
        [side(bob, "Bob_%", 3), side(yu, "yu", 7, TACTIC)], (2, 3), (2, 3), half_seconds=240,
        stats=stats(team(goals=(5, 10)), team(goals=(50, 70, 94), max_deficit=2, supers=((93, 4),)), golden=True))

    # ligues : une finie (4 équipes, deux humains), une en cours, une encore en inscription (pas affichée)
    now = time.time()
    leagues = Leagues(st.db, clock=lambda: now)
    scores = iter([(2, 1), (0, 0), (1, 3), (3, 2), (2, 0), (1, 1), (4, 2), (0, 1)] * 20)
    finished = OnlineLeague(1, "LIGA", yu.id, dict(delay=0), [90.0] * 4, now - 5 * 86400)
    finished.members = [Member(yu.id, "yu", 7, 0), Member(bob.id, "Bob_%", 3, 0)]
    finished.league = L.League(L.JavaRandom(42))
    finished.league.qualifiers = 4
    finished.league.start([7, 3, 12, 0], [91.5, 88.0, 93.25, 86.0], 2.0, [0, 1])
    league_played = play_league(finished.league, scores)
    finished.over_at = now - 3600
    # le match de ligue entre les deux humains est aussi dans matches (matchByKey)
    key, gh, gg = league_played[0]
    host, guest = finished.league.sides(key)
    by_team = {0: (yu, "yu"), 1: (bob, "Bob_%")}
    if host in by_team and guest in by_team:
        matches["league"], _ = st.record_match(
            [side(by_team[host][0], by_team[host][1], finished.league.teams[host]),
             side(by_team[guest][0], by_team[guest][1], finished.league.teams[guest])],
            (gh, gg), (gh, gg), kind="league", league=(1, key), half_seconds=240)
    leagues.save(finished, now - 3600)

    running = OnlineLeague(2, "COUR", bob.id, dict(delay=0), [90.0] * 6, now - 86400)
    running.members = [Member(bob.id, "Bob_%", 3, 0), Member(chloe.id, "Chloé", 12, 0)]
    running.members[1].left = True
    running.league = L.League(L.JavaRandom(7))
    running.league.qualifiers = 2
    running.league.start([3, 12, 1, 2, 4, 5], [90.0] * 6, 2.0, [0, 1])
    play_league(running.league, scores, stop_after=2)
    leagues.save(running, now)

    waiting = OnlineLeague(3, "ATTE", chloe.id, dict(delay=0), [90.0] * 14, now)
    waiting.members = [Member(chloe.id, "Chloé", 0, 0)]
    leagues.save(waiting, now)

    st.record_dodge(bob, yu, room_code="DODG")  # le plus récent : après tous les matchs

    # heures connues : un match par heure, dans l'ordre d'enregistrement, le dernier il y a une heure
    order = sorted(matches.values())
    with psycopg.connect(url, autocommit=True) as conn:
        for i, mid in enumerate(order):
            conn.execute("UPDATE matches SET played_at = to_timestamp(%s) WHERE id = %s",
                         (now - (len(order) - i) * HOUR, mid))
    st.write_status(online=7, queued=2, rooms=3, live=1)
    st.write_live([dict(key="LIVE-1", kind="ranked", started=now - 120, host_id=yu.id, host_name="yu", host_animal=7,
                        host_elo=yu.elo, guest_id=bob.id, guest_name="Bob_%", guest_animal=3, guest_elo=bob.elo,
                        score_host=1, score_guest=0, minute=33, half=0, half_seconds=240, stadium=1, spectators=2,
                        stats=None, ended=False, outcome=None, match_db=None)])
    finished_lg = finished.league
    print(json.dumps(dict(
        url=url,
        players={k: dict(id=p.id, tag=p.tag, elo=p.elo, games=p.games, wins=p.wins, draws=p.draws, losses=p.losses,
                         peak=p.peak)
                 for k, p in dict(yu=yu, bob=bob, yu2=yu2, chloe=chloe, lonely=lonely).items()},
        matches=matches,
        league=dict(ranking=finished_lg.ranking(), champion=finished_lg.champion, teams=finished_lg.teams,
                    played=[k for k, _, _ in league_played]),
        cup=fill_cups(cups_url(url), now),
    )))
    st.close()


if __name__ == "__main__":
    main()
