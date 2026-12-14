"""Ligues au hasard jouées par server/league.py, à toutes les étapes, avec le classement calculé par le serveur :
tests/unit/league.test.ts vérifie que web/lib/league.ts trouve le même (bibliothèque standard seulement).

    python web/tests/fixtures/leagues.py [nombre]
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "server"))

import league as L  # noqa: E402

RATINGS = [91.5, 88.0, 93.25, 86.0, 90.0, 89.5, 92.0, 87.25, 90.75, 88.5, 94.0, 85.5, 91.0, 89.0, 90.5, 87.75]  # 16 équipes (3.0)


def snapshot(lg):
    return dict(state=json.loads(json.dumps(lg.to_dict())), ranking=lg.ranking(), stats=lg.stats())


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    rnd = random.Random(2026)
    out = []
    for _ in range(count):
        n = rnd.choice([16, 14, 13, 9, 6, 4, 3, 2])
        lg = L.League(L.JavaRandom(rnd.randrange(1 << 40)))
        lg.qualifiers = rnd.choice([2, 4, 8, 16])
        lg.reset = rnd.random() < 0.5
        lg.points_win, lg.points_draw = rnd.choice([(3, 1), (2, 1)])
        animals = rnd.sample(range(16), n)
        lg.start(animals, [rnd.choice(RATINGS) for _ in range(n)], 2.0, rnd.sample(range(n), rnd.randrange(0, n + 1)))
        stop = rnd.randrange(0, 200)
        for step in range(2000):
            if lg.phase == L.PHASE_OVER or step == stop:
                break
            keys = lg.pending_keys()
            if not keys or rnd.random() < 0.2:
                lg.close_step(())
                continue
            lg.report(rnd.choice(keys), rnd.randrange(5), rnd.randrange(5))
        out.append(snapshot(lg))
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
