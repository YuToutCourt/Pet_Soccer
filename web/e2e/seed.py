"""Base des tests e2e du site : celle de démonstration (server/seed_demo.py), plus deux ligues (finie et en cours).

    python web/e2e/seed.py            # vide et remplit E2E_DATABASE_URL (nom contenant « test » ou « demo »)
    python web/e2e/seed.py --live     # ensuite : faux matchs en direct et serveur « en ligne », jusqu'à l'arrêt

E2E_DATABASE_URL : par défaut pet_soccer_e2e_test du Postgres de docker-compose.yml. Lancé par
e2e/global-setup.ts (playwright.config.ts).
"""
import os
import random
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "server"))
sys.path.insert(0, os.path.join(HERE, "..", "tests", "fixtures"))

import league as L  # noqa: E402
import seed_demo  # noqa: E402
from fill_db import play_league  # noqa: E402
from leagues import Leagues, Member, OnlineLeague  # noqa: E402
from store import Store  # noqa: E402

DEFAULT_URL = "postgresql://pet-soccer:{password}@127.0.0.1:54320/pet_soccer_e2e_test"


def url():
    return os.environ.get("E2E_DATABASE_URL") or DEFAULT_URL.format(password=os.environ.get("POSTGRES_PASSWORD", "toor"))


def add_leagues(store):
    """Ligue 1 finie (tableau et champion), ligue 2 en cours : les membres sont les deux premiers joueurs."""
    players = store.db.all("SELECT id, name FROM players WHERE games > 0 ORDER BY id LIMIT 2")
    now = time.time()
    leagues = Leagues(store.db, clock=lambda: now)
    scores = iter([(2, 1), (0, 0), (1, 3), (3, 2), (2, 0), (1, 1), (4, 2), (0, 1)] * 40)
    for league_id, n, qualifiers, stop in ((1, 6, 4, None), (2, 8, 4, 3)):
        animals = list(range(n))
        lg = OnlineLeague(league_id, "E2E%d" % league_id, players[0][0], dict(delay=0), [90.0] * n, now - 86400 * (3 - league_id))
        lg.members = [Member(pid, name, animals[i], 0) for i, (pid, name) in enumerate(players)]
        lg.league = L.League(L.JavaRandom(league_id))
        lg.league.qualifiers = qualifiers
        lg.league.start(animals, [90.0 + i for i in range(n)], 2.0, [0, 1])
        play_league(lg.league, scores, stop_after=stop)
        if lg.league.phase == L.PHASE_OVER:
            lg.over_at = now - 3600
        leagues.save(lg, now - 3600 * league_id)


def keep_alive(target):
    """Le serveur de jeu « tourne » : statut rafraîchi toutes les 10 s et faux matchs en direct (seed_demo)."""
    status = Store(target)

    def beat():
        while True:
            status.write_status(online=9, queued=1, rooms=2, live=3)
            time.sleep(10)
    threading.Thread(target=beat, daemon=True).start()
    seed_demo.fake_live(Store(target), random.Random(5), count=3, step=2.0)


def main():
    target = url()
    if "--live" in sys.argv[1:]:
        keep_alive(target)
        return
    sys.argv = [sys.argv[0], "--db", target, "--matches", "400", "--players", "28", "--seed", "1"]
    seed_demo.main()
    store = Store(target)
    add_leagues(store)
    store.close()
    print("ligues ajoutées")


if __name__ == "__main__":
    main()
