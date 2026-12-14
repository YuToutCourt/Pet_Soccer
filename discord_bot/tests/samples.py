"""Données d'exemple au format de data.py (ce que les requêtes renvoient), pour les embeds et les commandes."""

PROFILE = dict(
    id=7, name="yu#a3f9", elo=1234, games=42, wins=25, draws=5, losses=12, peak=1400, seen_ago=3700.0, pos=3, total=40,
    teams=[dict(animal=7, n=20, w=12), dict(animal=13, n=10, w=5)],
    scheme=dict(scheme="BETON", n=15, w=9),
    averages=dict(n=30, goals=2.25, shots=6.5, possession=52.4, passes_ok=300, passes=400),
    recent=[dict(id=100 + i, kind="ranked", outcome="played", result=r, goals=2, delta=d, animal=7, opp_goals=1,
                 opp_name="Bob#b0b0", opp_animal=3) for i, (r, d) in enumerate([("W", 12), ("L", -9), ("D", 0)])],
)

LEADERBOARD = [dict(id=1, pos=1, name="Alice#aaaa", elo=1850, games=50, wins=40, draws=2, losses=8, team=7),
               dict(id=2, pos=2, name="Bob#bbbb", elo=1500, games=30, wins=15, draws=5, losses=10, team=None),
               dict(id=3, pos=4, name="Chloé#cccc", elo=120, games=3, wins=0, draws=1, losses=2, team=12)]


def side(**kw):
    out = dict(name="?", animal=0, elo_before=None, elo_after=None, delta=0, shots=None, possession=None, passes_ok=None,
               passes=None, recoveries=None, saves=None, supers=None, scheme=None)
    out.update(kw)
    return out


MATCH = dict(
    id=501, played=1_700_000_000.0, kind="ranked", rated=True, outcome="played", forfeit_side=None, score_host=2,
    score_guest=1, has_stats=True, golden_goal=True, duration_s=545, league_id=None,
    sides=[side(name="Alice#aaaa", animal=7, elo_before=890, elo_after=912, delta=22, shots=7, possession=55, passes_ok=20,
                passes=28, recoveries=9, saves=2, supers=1, scheme="BETON"),
           side(name="Bob#bbbb", animal=3, elo_before=905, elo_after=890, delta=-15, shots=4, possession=45, passes_ok=15,
                passes=25, recoveries=7, saves=4, supers=0, scheme=None)],
    events=[dict(side=0, minute=10, kind="goal", number=5), dict(side=1, minute=33, kind="goal", number=2),
            dict(side=0, minute=80, kind="own_goal", number=4)],
)

LIVE = [dict(key="ABCD-1", kind="ranked", host_id=1, host_name="Alice#aaaa", host_animal=7, host_elo=900, guest_id=2,
             guest_name="Bob#bbbb", guest_animal=3, guest_elo=880, score_host=1, score_guest=0, minute=37, half=0,
             spectators=2, ended=False, outcome=None, match_id=None),
        dict(key="WXYZ-4", kind="league", host_id=3, host_name="Chloé", host_animal=12, host_elo=None, guest_id=None,
             guest_name="Dan", guest_animal=13, guest_elo=None, score_host=2, score_guest=2, minute=None, half=2,
             spectators=0, ended=True, outcome="played", match_id=77)]

META = [dict(animal=a, n=n, w=w, d=d) for a, n, w, d in
        [(7, 40, 30, 2), (3, 40, 20, 4), (12, 40, 18, 4), (0, 40, 15, 2), (5, 40, 5, 3), (9, 3, 3, 0)]]
