"""Lectures dans la base Postgres du jeu (en lecture seule, mêmes requêtes que web/lib/queries.ts)."""
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool


def _shown(alias, name=None):
    """SQL du pseudo montré : « yu#a3f9 » (le tag est unique par pseudo), le pseudo seul pour un jeu sans compte.
    alias : la table players jointe ; name : la colonne du pseudo (alias.name par défaut)."""
    return "%s || coalesce('#' || %s.tag, '')" % (name or alias + ".name", alias)


def split_tag(text):
    """« yu#a3f9 » -> (« yu », « a3f9 ») ; sans tag (ou tag pas hexadécimal) : (texte, None)."""
    name, sep, tag = text.rpartition("#")
    if not sep or not all(c in "0123456789abcdefABCDEF" for c in tag):
        return text, None
    return name, tag.lower()


_MATCH_SELECT = """
    SELECT m.id, extract(epoch FROM m.played_at)::float8 AS played, m.kind, m.rated, m.outcome, m.forfeit_side,
           m.score_host, m.score_guest, m.has_stats, m.golden_goal, m.duration_s, m.league_id
    FROM matches m
"""


class Data:
    def __init__(self, url):
        # open=False : le pool s'ouvre dans la boucle asyncio du bot (start)
        self.pool = AsyncConnectionPool(url, min_size=1, max_size=4, open=False,
                                        kwargs={"autocommit": True, "row_factory": dict_row})

    async def start(self):
        await self.pool.open()

    async def close(self):
        await self.pool.close()

    async def all(self, query, *args):
        async with self.pool.connection() as conn:
            cur = await conn.execute(query, args or None)
            return await cur.fetchall()

    async def one(self, query, *args):
        rows = await self.all(query, *args)
        return rows[0] if rows else None

    # --- joueurs ---

    async def search_players(self, text, limit=25):
        def escape(t):
            return t.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        name, tag = split_tag(text)
        if tag is not None:
            # « yu#a3 » : ce pseudo-là, tag qui commence par la saisie
            return await self.all(
                "SELECT id, " + _shown("p") + " AS name, elo FROM players p WHERE games > 0 AND lower(name) = lower(%s)"
                " AND tag LIKE %s ORDER BY elo DESC LIMIT %s", name, escape(tag) + "%", limit)
        return await self.all(
            "SELECT id, " + _shown("p") + " AS name, elo FROM players p WHERE games > 0 AND name ILIKE %s"
            " ORDER BY elo DESC LIMIT %s", "%" + escape(text) + "%", limit)

    async def find_player(self, name):
        if name.isdigit():
            row = await self.one("SELECT id FROM players WHERE id = %s", int(name))
            if row:
                return row["id"]
        pseudo, tag = split_tag(name)
        if tag:
            row = await self.one("SELECT id FROM players WHERE lower(name) = lower(%s) AND tag = %s", pseudo, tag)
            if row:
                return row["id"]
        row = await self.one("SELECT id FROM players WHERE lower(name) = lower(%s) ORDER BY games DESC LIMIT 1", name)
        return row["id"] if row else None

    async def player(self, pid):
        p = await self.one("""
            SELECT id, """ + _shown("p") + """ AS name, elo, games, wins, draws, losses, peak,
                   extract(epoch FROM now() - last_seen)::float8 AS seen_ago
            FROM players p WHERE id = %s""", pid)
        if not p:
            return None
        p["pos"], p["total"] = (await self.one("""
            SELECT (1 + count(*) FILTER (WHERE elo > %s))::int AS pos, count(*)::int AS total
            FROM players WHERE games > 0""", p["elo"])).values()
        p["teams"] = await self.all("""
            SELECT animal, count(*)::int AS n, sum((result = 'W')::int)::int AS w FROM match_players
            WHERE player_id = %s AND animal IS NOT NULL GROUP BY animal ORDER BY n DESC LIMIT 3""", pid)
        p["scheme"] = await self.one("""
            SELECT scheme, count(*)::int AS n, sum((result = 'W')::int)::int AS w FROM match_players
            WHERE player_id = %s AND scheme IS NOT NULL GROUP BY scheme ORDER BY n DESC LIMIT 1""", pid)
        p["averages"] = await self.one("""
            SELECT count(*)::int AS n, avg(goals)::float8 AS goals, avg(shots)::float8 AS shots,
                   avg(possession)::float8 AS possession, sum(passes_ok)::int AS passes_ok, sum(passes)::int AS passes
            FROM match_players WHERE player_id = %s AND shots IS NOT NULL""", pid)
        p["recent"] = await self.all("""
            SELECT m.id, m.kind, m.outcome, mp.result, mp.goals, mp.delta, mp.animal,
                   o.goals AS opp_goals, """ + _shown("op", "o.name") + """ AS opp_name, o.animal AS opp_animal
            FROM match_players mp
            JOIN matches m ON m.id = mp.match_id
            JOIN match_players o ON o.match_id = m.id AND o.side <> mp.side
            LEFT JOIN players op ON op.id = o.player_id
            WHERE mp.player_id = %s ORDER BY m.played_at DESC LIMIT 10""", pid)
        return p

    async def leaderboard(self, low=None, high=None, limit=10):
        return await self.all("""
            SELECT p.id, p.pos, """ + _shown("p") + """ AS name, p.elo, p.games, p.wins, p.draws, p.losses,
                   (SELECT mp.animal FROM match_players mp WHERE mp.player_id = p.id AND mp.animal IS NOT NULL
                    GROUP BY mp.animal ORDER BY count(*) DESC LIMIT 1) AS team
            FROM (SELECT *, (row_number() OVER (ORDER BY elo DESC, games DESC, id))::int AS pos
                  FROM players WHERE games > 0) p
            WHERE p.elo >= %s AND p.elo < %s
            ORDER BY p.pos LIMIT %s""", low if low is not None else -10 ** 9, high if high is not None else 10 ** 9, limit)

    async def ranked_count(self, low=None, high=None):
        row = await self.one("SELECT count(*)::int AS n FROM players WHERE games > 0 AND elo >= %s AND elo < %s",
                             low if low is not None else -10 ** 9, high if high is not None else 10 ** 9)
        return row["n"]

    # --- matchs ---

    async def match(self, mid):
        m = await self.one(_MATCH_SELECT + " WHERE m.id = %s", mid)
        if not m:
            return None
        m["sides"] = await self.all(
            "SELECT mp.*, " + _shown("p", "mp.name") + " AS name FROM match_players mp"
            " LEFT JOIN players p ON p.id = mp.player_id WHERE mp.match_id = %s ORDER BY mp.side", mid)
        if len(m["sides"]) != 2:
            return None
        m["events"] = await self.all(
            "SELECT * FROM match_events WHERE match_id = %s AND kind IN ('goal', 'own_goal') ORDER BY minute, seq", mid)
        return m

    async def last_match_id(self):
        row = await self.one("SELECT coalesce(max(id), 0) AS id FROM matches")
        return row["id"]

    async def matches_after(self, mid, limit=10):
        rows = await self.all("SELECT id FROM matches WHERE id > %s ORDER BY id LIMIT %s", mid, limit)
        return [r["id"] for r in rows]

    # --- serveur, direct, méta ---

    async def status(self):
        """None si le serveur de jeu n'a rien écrit depuis une minute (arrêté)."""
        try:
            return await self.one("""
                SELECT online, queued, rooms, live_matches FROM server_status
                WHERE updated > now() - interval '60 seconds'""")
        except Exception:
            return None

    async def totals(self):
        return await self.one("""
            SELECT (SELECT count(*) FROM players WHERE games > 0)::int AS players,
                   (SELECT count(*) FROM matches)::int AS matches,
                   (SELECT coalesce(sum(score_host + score_guest), 0) FROM matches)::int AS goals""")

    async def live(self):
        try:
            return await self.all("""
                SELECT key, kind, host_id, """ + _shown("hp", "l.host_name") + """ AS host_name, host_animal, host_elo,
                       guest_id, """ + _shown("gp", "l.guest_name") + """ AS guest_name, guest_animal, guest_elo,
                       score_host, score_guest, minute, half, spectators, ended, outcome, match_id
                FROM live_matches l LEFT JOIN players hp ON hp.id = l.host_id LEFT JOIN players gp ON gp.id = l.guest_id
                WHERE updated > now() - interval '30 seconds'
                ORDER BY ended, coalesce(host_elo, 0) + coalesce(guest_elo, 0) DESC, started_at DESC LIMIT 10""")
        except Exception:
            return []

    async def meta(self, kind=None):
        """Score de chaque équipe (victoire 1, nul ½) sur les matchs allés au bout."""
        return await self.all("""
            SELECT mp.animal, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
            FROM match_players mp JOIN matches m ON m.id = mp.match_id
            WHERE mp.animal IS NOT NULL AND m.outcome = 'played' AND (%s::text IS NULL OR m.kind = %s::text)
            GROUP BY mp.animal""", kind, kind)
