"""Tournois au hasard joués par server/cup.py, à toutes les étapes : tests/unit/cup.test.ts vérifie que
web/lib/cup.ts lit l'état comme le serveur (vainqueur de chaque match du tableau, nombre de tours). Bibliothèque
standard seulement.

    python web/tests/fixtures/cup_snapshots.py [nombre]
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "server"))

import cup as C  # noqa: E402


def snapshot(c):
    return dict(state=json.loads(json.dumps(c.to_dict())), ko_winner=[c.ko_winner(k) for k in range(len(c.matches))],
                last_round=max(m.round for m in c.matches))


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    rng = random.Random(2026)
    out = []
    for _ in range(count):
        n = rng.choice((4, 8, 16))
        c = C.Cup(n)
        c.start([rng.randint(300, 2000) for _ in range(n)], random.Random(rng.random()))
        while not c.over:
            roll = rng.random()
            if roll < 0.03 and len(c.left) < n:
                c.drop(rng.choice([i for i in range(n) if i not in c.left]))
            elif roll < 0.08:
                asked = {(k, i) for k in c.pending() for i in range(n) if rng.random() < 0.5}
                c.close_round(lambda k, i: (k, i) in asked)
            else:
                c.report(rng.choice(c.pending()), rng.randint(0, 4), rng.randint(0, 4))
            if rng.random() < 0.15:
                out.append(snapshot(c))
        out.append(snapshot(c))
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
