// Requêtes du site (portage de l'ancien web.py). Les agrégats sont castés en int/float8 : postgres.js renvoie
// bigint et numeric sous forme de chaînes.
import type { Fragment } from "postgres";
import { db } from "./db";
import { rankOf, RANKS } from "./game";
import type { CupData } from "./cup";
import type { LeagueData } from "./league";

// --- types ---

export interface MatchRow {
  id: number;
  played: number;
  kind: string;
  rated: boolean;
  outcome: string;
  forfeit: boolean;
  forfeit_side: number | null;
  score_host: number;
  score_guest: number;
  has_stats: boolean;
  golden_goal: boolean | null;
  duration_s: number | null;
  stadium: number | null;
  room_code: string | null;
  host_id: number | null;
  host_name: string;
  host_tag: string | null; // « yu#a3f9 » : null pour un jeu sans compte
  team_host: number | null;
  delta_host: number;
  scheme_host: string | null;
  guest_id: number | null;
  guest_name: string;
  guest_tag: string | null;
  team_guest: number | null;
  delta_guest: number;
  scheme_guest: string | null;
}

export interface LeaderRow {
  id: number;
  pos: number; // place dans tout le classement, même filtré
  name: string;
  tag: string | null;
  elo: number;
  games: number;
  wins: number;
  draws: number;
  losses: number;
  peak: number;
  last_seen: number;
  team: number | null;
  // l'autre classement, montré en petit : Elo solo (contre l'IA, envoyé par le jeu, PKT_SOLO) dans le classement
  // en ligne, Elo en ligne dans le classement solo ; null s'il n'y en a pas
  alt_elo: number | null;
  alt_games: number;
  streak: number; // victoires d'affilée en cours (matchs classés), 0 dans le classement solo
}

export interface ServerStatus {
  online: number;
  queued: number;
  live_matches: number;
  updated: number;
}

export interface SidePlayer {
  side: number;
  player_id: number | null;
  name: string;
  tag: string | null;
  animal: number | null;
  goals: number;
  result: string;
  elo_before: number | null;
  elo_after: number | null;
  delta: number;
  scheme: string | null;
  roles: string[] | null;
  layouts: Record<string, [number, number][] | null> | null;
  shots: number | null;
  possession: number | null;
  passes_ok: number | null;
  passes: number | null;
  recoveries: number | null;
  saves: number | null;
  supers: number | null;
  heatmap: number[] | null;
  ball_heatmap: number[] | null;
  heat_depth: number | null;
  heat_lateral: number | null;
}

export interface FootballerRow {
  side: number;
  number: number;
  slot: number | null;
  role: string | null;
  goals: number;
  own_goals: number;
  shots: number;
  passes: number;
  passes_ok: number;
  recoveries: number;
  distance: number;
  avg_depth: number | null;
  avg_lateral: number | null;
}

export interface EventRow {
  seq: number;
  minute: number;
  side: number;
  kind: string;
  number: number | null;
  super_type: number | null;
  pos_depth: number | null;
  pos_lateral: number | null;
  result: string | null;
  head: boolean | null; // but ou tir de la tête ; null avant la 3.1 (pas enregistré)
}

// --- requêtes ---

/** extra : colonnes en plus (« , r.value »), lues dans from (« , LATERAL (...) r »). */
function matchSelect(extra?: Fragment, from?: Fragment) {
  const sql = db();
  return sql`
    SELECT m.id, extract(epoch FROM m.played_at)::float8 AS played, m.kind, m.rated, m.outcome,
           m.outcome = 'forfeit' AS forfeit, m.forfeit_side, m.score_host, m.score_guest, m.has_stats,
           m.golden_goal, m.duration_s, m.stadium, m.room_code,
           h.player_id AS host_id, h.name AS host_name, hp.tag AS host_tag, h.animal AS team_host, h.delta AS delta_host,
           h.scheme AS scheme_host,
           gu.player_id AS guest_id, gu.name AS guest_name, gp.tag AS guest_tag, gu.animal AS team_guest, gu.delta AS delta_guest,
           gu.scheme AS scheme_guest ${extra ?? sql``}
    FROM matches m
    JOIN match_players h ON h.match_id = m.id AND h.side = 0
    JOIN match_players gu ON gu.match_id = m.id AND gu.side = 1
    LEFT JOIN players hp ON hp.id = h.player_id
    LEFT JOIN players gp ON gp.id = gu.player_id ${from ?? sql``}
  `;
}

export async function getServerStatus(): Promise<ServerStatus | null> {
  try {
    const [row] = await db()<ServerStatus[]>`
      SELECT online, queued, live_matches, extract(epoch FROM updated)::float8 AS updated FROM server_status`;
    if (!row || Date.now() / 1000 - row.updated > 60) return null; // serveur de jeu arrêté
    return row;
  } catch {
    return null;
  }
}

export async function getTotals() {
  const [row] = await db()<{ players: number; matches: number; goals: number }[]>`
    SELECT (SELECT count(*) FROM players WHERE games > 0)::int AS players,
           (SELECT count(*) FROM matches)::int AS matches,
           (SELECT coalesce(sum(score_host + score_guest), 0) FROM matches)::int AS goals`;
  return row;
}

/** elo : [min, max[ d'un rang, null = tous. solo : classement par Elo solo (contre l'IA) des joueurs qui ont au moins un match solo. */
export async function getLeaderboard(query: string, elo: [number, number] | null = null, limit = 200, solo = false): Promise<LeaderRow[]> {
  const sql = db();
  const filter = query ? nameFilter(query) : sql``;
  const team = sql`(SELECT mp.animal FROM match_players mp WHERE mp.player_id = p.id AND mp.animal IS NOT NULL
            GROUP BY mp.animal ORDER BY count(*) DESC LIMIT 1) AS team`;
  if (solo) {
    const range = elo ? sql`AND p.solo_elo >= ${elo[0]} AND p.solo_elo < ${elo[1]}` : sql``;
    return sql<LeaderRow[]>`
      SELECT p.id, p.pos, p.name, p.tag, p.solo_elo AS elo, p.solo_games AS games, p.solo_wins AS wins, p.solo_draws AS draws,
             p.solo_losses AS losses, greatest(p.solo_peak, p.solo_elo) AS peak,
             CASE WHEN p.games > 0 THEN p.elo END AS alt_elo, p.games AS alt_games,
             extract(epoch FROM p.last_seen)::float8 AS last_seen, ${team}, 0 AS streak
      FROM (SELECT *, (row_number() OVER (ORDER BY solo_elo DESC, solo_games DESC, id))::int AS pos
            FROM players WHERE solo_games > 0 AND solo_elo IS NOT NULL) p
      WHERE true ${filter} ${range}
      ORDER BY p.pos LIMIT ${limit}`;
  }
  const range = elo ? sql`AND p.elo >= ${elo[0]} AND p.elo < ${elo[1]}` : sql``;
  return sql<LeaderRow[]>`
    SELECT p.id, p.pos, p.name, p.tag, p.elo, p.games, p.wins, p.draws, p.losses, p.peak,
           CASE WHEN p.solo_games > 0 THEN p.solo_elo END AS alt_elo, p.solo_games AS alt_games,
           extract(epoch FROM p.last_seen)::float8 AS last_seen, ${team},
           ${currentStreak()} AS streak
    FROM (SELECT *, (row_number() OVER (ORDER BY elo DESC, games DESC, id))::int AS pos FROM players WHERE games > 0) p
    WHERE true ${filter} ${range}
    ORDER BY p.pos LIMIT ${limit}`;
}

/** Nombre de joueurs classés dans chaque rang (clé : nom du rang), en ligne ou en solo. */
export async function getRankCounts(solo = false): Promise<Record<string, number>> {
  const sql = db();
  const rows = solo
    ? await sql<{ elo: number; n: number }[]>`
        SELECT solo_elo AS elo, count(*)::int AS n FROM players WHERE solo_games > 0 AND solo_elo IS NOT NULL GROUP BY solo_elo`
    : await sql<{ elo: number; n: number }[]>`SELECT elo, count(*)::int AS n FROM players WHERE games > 0 GROUP BY elo`;
  const out: Record<string, number> = Object.fromEntries(RANKS.map((r) => [r.name, 0]));
  for (const r of rows) out[rankOf(r.elo).name] += r.n;
  return out;
}

/** % et _ sont des jokers de ILIKE : un pseudo « 100% » se cherche tel quel. */
function likeEscape(s: string): string {
  return s.replace(/[\\%_]/g, (c) => "\\" + c);
}

/** « yu#a3f9 » -> pseudo et tag ; sans « # », tag null. Le pseudo peut lui-même contenir un « # » : on coupe au dernier. */
export function splitTag(text: string): { name: string; tag: string | null } {
  const i = text.lastIndexOf("#");
  if (i < 0 || !/^[0-9a-f]*$/i.test(text.slice(i + 1))) return { name: text, tag: null };
  return { name: text.slice(0, i), tag: text.slice(i + 1).toLowerCase() };
}

/** Filtre de recherche sur un joueur p : « yu » cherche dans le pseudo, « yu#a3 » le pseudo exact et le début du tag. */
function nameFilter(query: string) {
  const sql = db();
  const { name, tag } = splitTag(query.trim());
  if (tag === null) return sql`AND p.name ILIKE ${"%" + likeEscape(query.trim()) + "%"}`;
  return sql`AND lower(p.name) = lower(${name}) AND p.tag LIKE ${likeEscape(tag) + "%"}`;
}

export interface PlayerHit {
  id: number;
  name: string;
  tag: string | null;
  elo: number;
  games: number;
  team: number | null;
}

/** Suggestions de la recherche de joueur : pseudo qui commence par la saisie d'abord, puis qui la contient. */
export async function searchPlayers(query: string, limit = 8): Promise<PlayerHit[]> {
  const q = likeEscape(query.trim());
  if (!q) return [];
  const sql = db();
  return sql<PlayerHit[]>`
    SELECT p.id, p.name, p.tag, p.elo, p.games,
           (SELECT mp.animal FROM match_players mp WHERE mp.player_id = p.id AND mp.animal IS NOT NULL
            GROUP BY mp.animal ORDER BY count(*) DESC LIMIT 1) AS team
    FROM players p
    WHERE true ${nameFilter(query)}
    ORDER BY (p.name ILIKE ${q + "%"}) DESC, (p.games > 0) DESC, p.elo DESC, p.id
    LIMIT ${limit}`;
}

export async function getMatches(kind: string | null, page: number, perPage = 30) {
  const sql = db();
  const where = kind ? sql`WHERE m.kind = ${kind}` : sql``;
  const [{ n: total }] = await sql<{ n: number }[]>`SELECT count(*)::int AS n FROM matches m ${where}`;
  const pages = Math.max(1, Math.ceil(total / perPage));
  const cur = Math.min(Math.max(1, page), pages);
  const rows = await sql<MatchRow[]>`
    ${matchSelect()} ${where} ORDER BY m.played_at DESC LIMIT ${perPage} OFFSET ${(cur - 1) * perPage}`;
  return { rows, total, pages, page: cur };
}

export async function getMatch(id: number) {
  const sql = db();
  const [m] = await sql<MatchRow[]>`${matchSelect()} WHERE m.id = ${id}`;
  if (!m) return null;
  const [sides, footballers, events] = await Promise.all([
    sql<SidePlayer[]>`
      SELECT mp.*, p.tag FROM match_players mp LEFT JOIN players p ON p.id = mp.player_id
      WHERE mp.match_id = ${id} ORDER BY mp.side`,
    sql<FootballerRow[]>`SELECT * FROM match_footballers WHERE match_id = ${id} ORDER BY side, number`,
    sql<EventRow[]>`SELECT * FROM match_events WHERE match_id = ${id} ORDER BY minute, seq`,
  ]);
  return { m, sides, footballers, events };
}

/** Pseudo d'un joueur, pour le titre de son profil. */
export async function getPlayerName(id: number): Promise<string | null> {
  const sql = db();
  const [p] = await sql<{ name: string }[]>`SELECT name FROM players WHERE id = ${id}`;
  return p?.name ?? null;
}

export async function findPlayerByName(text: string): Promise<number | null> {
  const sql = db();
  const { name: tagged, tag } = splitTag(text);
  if (tag) {
    // « yu#a3f9 » : un seul compte (tag unique par pseudo, majuscules comprises)
    const [t] = await sql<{ id: number }[]>`
      SELECT id FROM players WHERE lower(name) = lower(${tagged}) AND tag = ${tag} LIMIT 1`;
    if (t) return t.id;
  }
  const name = text;
  const [row] = await sql<{ id: number }[]>`
    SELECT id FROM players WHERE name = ${name} ORDER BY games DESC LIMIT 1`;
  if (row) return row.id;
  const [ci] = await sql<{ id: number }[]>`
    SELECT id FROM players WHERE lower(name) = lower(${name}) ORDER BY games DESC LIMIT 1`;
  return ci?.id ?? null;
}

export interface PlayerRow {
  id: number;
  name: string;
  tag: string | null;
  elo: number;
  games: number;
  wins: number;
  draws: number;
  losses: number;
  peak: number;
  created: number;
  last_seen: number;
  solo_elo: number | null;
  solo_games: number;
  streak: number;
}

export async function getPlayer(id: number) {
  const sql = db();
  const [p] = await sql<PlayerRow[]>`
    SELECT id, name, tag, elo, games, wins, draws, losses, peak, solo_elo, solo_games,
           extract(epoch FROM created)::float8 AS created, extract(epoch FROM last_seen)::float8 AS last_seen,
           ${currentStreak()} AS streak
    FROM players p WHERE p.id = ${id}`;
  if (!p) return null;
  const [matches, rankRow, rated, teams, schemes, averages, form, dodges, [best], [comebacks], [forfeits]] = await Promise.all([
    sql<MatchRow[]>`${matchSelect()} WHERE h.player_id = ${id} OR gu.player_id = ${id} ORDER BY m.played_at DESC LIMIT 20`,
    sql<{ pos: number; total: number }[]>`
      SELECT (1 + count(*) FILTER (WHERE elo > ${p.elo}))::int AS pos, count(*)::int AS total
      FROM players WHERE games > 0`,
    sql<{ id: number; played: number; elo_before: number; elo_after: number; result: string; opp: string | null }[]>`
      SELECT m.id, extract(epoch FROM m.played_at)::float8 AS played, mp.elo_before, mp.elo_after, mp.result,
             (SELECT o.name || coalesce('#' || op.tag, '') FROM match_players o LEFT JOIN players op ON op.id = o.player_id
              WHERE o.match_id = m.id AND o.side <> mp.side) AS opp
      FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} AND m.rated AND mp.elo_before IS NOT NULL
      ORDER BY m.played_at DESC LIMIT 60`,
    sql<{ animal: number; n: number; w: number; d: number }[]>`
      SELECT mp.animal, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
      FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} AND mp.animal IS NOT NULL AND m.outcome = 'played' GROUP BY mp.animal ORDER BY n DESC LIMIT 6`,
    sql<{ scheme: string; n: number; w: number; d: number }[]>`
      SELECT mp.scheme, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
      FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} AND mp.scheme IS NOT NULL AND m.outcome = 'played' GROUP BY mp.scheme ORDER BY n DESC LIMIT 6`,
    sql<{
      n: number; shots: number | null; possession: number | null; passes_ok: number | null; passes: number | null;
      recoveries: number | null; saves: number | null; goals: number | null; max_goals: number | null;
    }[]>`
      SELECT count(*)::int AS n, avg(shots)::float8 AS shots, avg(possession)::float8 AS possession,
             sum(passes_ok)::int AS passes_ok, sum(passes)::int AS passes, avg(recoveries)::float8 AS recoveries,
             avg(saves)::float8 AS saves, avg(goals)::float8 AS goals, max(goals)::int AS max_goals
      FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} AND mp.shots IS NOT NULL AND m.outcome = 'played'`,
    sql<{ result: string; id: number }[]>`
      SELECT mp.result, m.id FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} ORDER BY m.played_at DESC LIMIT 10`,
    // salons classés quittés avant le match (dodges) : de l'Elo perdu hors match, à mettre dans la courbe
    sql<{ played: number; elo_before: number; elo_after: number; opp: string | null }[]>`
      SELECT extract(epoch FROM d.at)::float8 AS played, d.elo_before, d.elo_after,
             (SELECT o.name || '#' || o.tag FROM players o WHERE o.id = d.opponent_id) AS opp
      FROM dodges d WHERE d.player_id = ${id} ORDER BY d.at DESC LIMIT 60`,
    // meilleure série de victoires en classé
    sql<{ n: number }[]>`
      SELECT coalesce(max(n), 0)::int AS n FROM (
        SELECT count(*) AS n FROM (
          SELECT mp.result, row_number() OVER (ORDER BY m.played_at, m.id)
                 - row_number() OVER (PARTITION BY mp.result ORDER BY m.played_at, m.id) AS grp
          FROM match_players mp JOIN matches m ON m.id = mp.match_id WHERE mp.player_id = ${id} AND m.rated
        ) r WHERE r.result = 'W' GROUP BY r.grp
      ) s`,
    // remontées : victoires après avoir été mené d'au moins COMEBACK_MIN buts, et la plus grosse
    sql<{ n: number; max: number | null; id: number | null }[]>`
      SELECT count(*)::int AS n, max(mp.max_deficit)::int AS max,
             (array_agg(m.id ORDER BY mp.max_deficit DESC, m.played_at DESC))[1] AS id
      FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} AND mp.result = 'W' AND m.outcome = 'played' AND mp.max_deficit >= ${COMEBACK_MIN}`,
    // matchs que le joueur a quittés (forfait de son côté), tous modes
    sql<{ n: number }[]>`
      SELECT count(*)::int AS n FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE mp.player_id = ${id} AND m.outcome = 'forfeit' AND mp.side = m.forfeit_side`,
  ]);
  // matchs classés et dodges dans l'ordre du temps (« X » : dodge), les 60 derniers
  const steps = [
    ...rated.map((r) => ({ ...r, id: r.id as number | null })),
    ...dodges.map((d) => ({ ...d, id: null as number | null, result: "X" })),
  ]
    .sort((a, b) => a.played - b.played)
    .slice(-60);
  const history = steps.length
    ? [
        { i: 0, elo: steps[0].elo_before, played: steps[0].played, id: null as number | null, result: null as string | null, opp: null as string | null },
        ...steps.map((r, i) => ({ i: i + 1, elo: r.elo_after, played: r.played, id: r.id, result: r.result, opp: r.opp })),
      ]
    : [];
  return {
    p, matches, rankPos: rankRow[0].pos, totalPlayers: rankRow[0].total, history, teams, schemes,
    averages: averages[0], form, bestStreak: best.n, comebacks, forfeits: forfeits.n,
  };
}

export async function getMeta(kind: string | null) {
  const sql = db();
  // les forfaits ne comptent pas dans la méta (choix, scores, stats) : seulement leur nombre, par équipe
  const where = kind ? sql`WHERE m.kind = ${kind} AND m.outcome = 'played'` : sql`WHERE m.outcome = 'played'`;
  const kindF = kind ? sql`AND m.kind = ${kind}` : sql``;
  const [[{ n: total }], teams, schemes, roles, matchups, scorers, supers, superBase, forfeits] = await Promise.all([
    sql<{ n: number }[]>`SELECT count(*)::int AS n FROM matches m ${where}`,
    sql<{ animal: number; n: number; w: number; d: number; goals: number | null; conceded: number | null; supers: number | null; possession: number | null }[]>`
      SELECT mp.animal, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d,
             avg(mp.goals)::float8 AS goals, avg(o.goals)::float8 AS conceded, avg(mp.supers)::float8 AS supers,
             avg(mp.possession)::float8 AS possession
      FROM match_players mp JOIN matches m ON m.id = mp.match_id
      JOIN match_players o ON o.match_id = mp.match_id AND o.side <> mp.side
      ${where} AND mp.animal IS NOT NULL
      GROUP BY mp.animal ORDER BY n DESC`,
    sql<{ scheme: string; n: number; w: number; d: number }[]>`
      SELECT mp.scheme, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
      FROM match_players mp JOIN matches m ON m.id = mp.match_id ${where} AND mp.scheme IS NOT NULL
      GROUP BY mp.scheme ORDER BY n DESC`,
    sql<{ role: string; n: number; w: number; d: number }[]>`
      SELECT r.role, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
      FROM match_players mp JOIN matches m ON m.id = mp.match_id, unnest(mp.roles) AS r(role) ${where}
      GROUP BY r.role ORDER BY n DESC`,
    sql<{ a: number; b: number; n: number; w: number; d: number }[]>`
      SELECT a.animal AS a, b.animal AS b, count(*)::int AS n, sum((a.result = 'W')::int)::int AS w, sum((a.result = 'D')::int)::int AS d
      FROM match_players a JOIN match_players b ON b.match_id = a.match_id AND b.side <> a.side
      JOIN matches m ON m.id = a.match_id ${where} AND a.animal IS NOT NULL AND b.animal IS NOT NULL
      GROUP BY a.animal, b.animal`,
    sql<{ animal: number; number: number; goals: number; shots: number; n: number }[]>`
      SELECT mp.animal, f.number, sum(f.goals)::int AS goals, sum(f.shots)::int AS shots, count(*)::int AS n
      FROM match_footballers f JOIN match_players mp ON mp.match_id = f.match_id AND mp.side = f.side
      JOIN matches m ON m.id = f.match_id ${where}
      GROUP BY mp.animal, f.number HAVING sum(f.goals) > 0 ORDER BY goals DESC LIMIT 10`,
    // Supers : utilisations (fil du match), celles suivies d'un but de l'équipe, et résultat de l'équipe qui l'a
    // lancé (un match compte une fois par équipe)
    sql<{ super_type: number; uses: number; goals: number; n: number; w: number; d: number }[]>`
      WITH u AS (
        SELECT e.match_id, e.side, e.super_type, count(*)::int AS uses, sum(${superScored()}::int)::int AS goals
        FROM match_events e JOIN matches m ON m.id = e.match_id ${where} AND e.kind = 'super' AND e.super_type IS NOT NULL
        GROUP BY e.match_id, e.side, e.super_type
      )
      SELECT u.super_type, sum(u.uses)::int AS uses, sum(u.goals)::int AS goals, count(*)::int AS n,
             sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
      FROM u JOIN match_players mp ON mp.match_id = u.match_id AND mp.side = u.side
      GROUP BY u.super_type ORDER BY uses DESC`,
    // point de comparaison : chance qu'une équipe marque dans un moment de SUPER_GOAL_S secondes pris au hasard
    sql<{ base: number | null }[]>`
      SELECT sum(m.score_host + m.score_guest)::float8 * ${SUPER_GOAL_S} / nullif(sum(4 * m.half_seconds), 0) AS base
      FROM matches m ${where} AND m.has_stats AND m.half_seconds > 0 AND NOT coalesce(m.golden_goal, false)`,
    sql<{ animal: number; n: number }[]>`
      SELECT mp.animal, count(*)::int AS n FROM match_players mp JOIN matches m ON m.id = mp.match_id
      WHERE m.outcome = 'forfeit' AND mp.side = m.forfeit_side AND mp.animal IS NOT NULL ${kindF}
      GROUP BY mp.animal`,
  ]);
  return {
    total, teams, schemes, roles, matchups, scorers, supers, superBase: superBase[0]?.base ?? null,
    forfeits: Object.fromEntries(forfeits.map((f) => [f.animal, f.n])) as Record<number, number>,
  };
}

/** Un super « mène à un but » si son équipe marque dans les SUPER_GOAL_S secondes qui suivent. */
export const SUPER_GOAL_S = 10;

/**
 * Le fil du match ne garde que la minute « football » (temps réel × 45 / durée d'une mi-temps, notes/stats.md) et
 * pas l'ordre des événements : un but de la même minute que le super compte, même s'il est arrivé juste avant.
 * e : l'événement super, m : son match.
 */
function superScored() {
  return db()`EXISTS (
    SELECT 1 FROM match_events g WHERE g.match_id = e.match_id AND g.side = e.side AND g.kind IN ('goal', 'own_goal')
      AND g.minute >= e.minute AND (g.minute - e.minute) * coalesce(m.half_seconds, 180) <= ${SUPER_GOAL_S * 45})`;
}

// --- Cartes des tirs (méta) ---
// Repère du tireur : profondeur 0..1 (0 = son but), latéral 0..1. Les tirs partent de la moitié adverse :
// grille de SHOT_D cases sur la profondeur 0,5..1 et SHOT_L cases sur la largeur.
export const SHOT_D = 15;
export const SHOT_L = 12;
export const BOX_DEPTH = 0.159;
export const BOX_WIDTH = 0.49;

export interface ShotCell { d: number; l: number; shots: number; goals: number }
export interface ShotZone { zone: "box" | "front" | "far"; shots: number; goals: number }
export interface ShotMap { cells: ShotCell[]; zones: ShotZone[] }

/** Tirs de toutes les équipes, ceux d'une équipe, ou ceux de ses adversaires (against). */
export async function getShotMap(kind: string | null, animal: number | null = null, against = false): Promise<ShotMap> {
  const sql = db();
  const kindF = kind ? sql`AND m.kind = ${kind} AND m.outcome = 'played'` : sql`AND m.outcome = 'played'`;
  const teamF =
    animal == null
      ? sql``
      : against
        ? sql`AND EXISTS (SELECT 1 FROM match_players o WHERE o.match_id = e.match_id AND o.side <> e.side AND o.animal = ${animal})`
        : sql`AND EXISTS (SELECT 1 FROM match_players o WHERE o.match_id = e.match_id AND o.side = e.side AND o.animal = ${animal})`;
  return shotMap(sql`${kindF} ${teamF}`);
}

/** filter : conditions en plus sur le tir e et son match m (« AND ... »). */
async function shotMap(filter: Fragment): Promise<ShotMap> {
  const sql = db();
  // surface de réparation du jeu (mini-carte du HUD, Data/Menu/P_Menu.png) : 16 % de la longueur, moitié de la largeur.
  // Pas de petite surface. « Devant la surface » : jusqu'à 30 % de la longueur depuis le but.
  const rows = await sql<{ d: number; l: number; zone: ShotZone["zone"]; shots: number; goals: number }[]>`
    SELECT least(${SHOT_D - 1}, greatest(0, floor((e.pos_depth - 0.5) * ${SHOT_D * 2})))::int AS d,
           least(${SHOT_L - 1}, greatest(0, floor(e.pos_lateral * ${SHOT_L})))::int AS l,
           CASE WHEN e.pos_depth >= ${1 - BOX_DEPTH} AND abs(e.pos_lateral - 0.5) <= ${BOX_WIDTH / 2} THEN 'box'
                WHEN e.pos_depth >= 0.7 THEN 'front'
                ELSE 'far' END AS zone,
           count(*)::int AS shots, sum((e.result = 'goal')::int)::int AS goals
    FROM match_events e JOIN matches m ON m.id = e.match_id
    WHERE e.kind = 'shot' AND e.pos_depth IS NOT NULL AND e.pos_lateral IS NOT NULL ${filter}
    GROUP BY 1, 2, 3`;
  const cells = new Map<string, ShotCell>();
  const zones = new Map<string, ShotZone>((["box", "front", "far"] as const).map((z) => [z, { zone: z, shots: 0, goals: 0 }]));
  for (const r of rows) {
    const k = `${r.d}-${r.l}`;
    const c = cells.get(k) ?? { d: r.d, l: r.l, shots: 0, goals: 0 };
    c.shots += r.shots;
    c.goals += r.goals;
    cells.set(k, c);
    const z = zones.get(r.zone)!;
    z.shots += r.shots;
    z.goals += r.goals;
  }
  return { cells: [...cells.values()], zones: [...zones.values()] };
}

// --- Tirs d'un joueur (profil) ---

/** Tous les tirs du joueur, par case de la moitié offensive et par zone (heatmaps du profil). */
export async function getPlayerShots(id: number) {
  const sql = db();
  return shotMap(sql`AND m.outcome = 'played' AND EXISTS (SELECT 1 FROM match_players o WHERE o.match_id = e.match_id AND o.side = e.side AND o.player_id = ${id})`);
}

// --- Séries de victoires et remontées ---

/** Une remontée : match gagné après avoir été mené d'au moins COMEBACK_MIN buts. */
export const COMEBACK_MIN = 2;

/** Victoires d'affilée en cours dans les matchs classés du joueur p (fragment pour un SELECT sur players p). */
function currentStreak() {
  return db()`(
    SELECT count(*)::int FROM match_players s JOIN matches sm ON sm.id = s.match_id
    WHERE s.player_id = p.id AND sm.rated AND sm.played_at > coalesce((
      SELECT max(lm.played_at) FROM match_players l JOIN matches lm ON lm.id = l.match_id
      WHERE l.player_id = p.id AND lm.rated AND l.result <> 'W'), '-infinity'))`;
}

// --- Records ---

export interface RecordMatch extends MatchRow {
  value: number;
  side: number | null; // côté concerné (vainqueur, joueur du record), null pour le match entier
}

export interface RecordPlayer {
  player_id: number | null;
  name: string;
  tag: string | null;
  animal: number | null;
  value: number;
  match_id: number | null;
  played: number | null;
  number?: number | null; // footballeur
}

export async function getRecords(kind: string | null) {
  const sql = db();
  const kindF = kind ? sql`AND m.kind = ${kind}` : sql``;
  const played = sql`m.outcome = 'played' ${kindF}`;
  const one = async <T>(q: Promise<T[]>) => (await q)[0] ?? null;
  const rec = sql`, r.value, r.side`;
  const [biggestWin, mostGoals, fastestGolden, comebacks, streak, peak, delta, supers, distance, footballerGoals] = await Promise.all([
    one(sql<RecordMatch[]>`
      ${matchSelect(rec, sql`, LATERAL (SELECT abs(m.score_host - m.score_guest)::int AS value,
                                               CASE WHEN m.score_host > m.score_guest THEN 0 ELSE 1 END AS side) r`)}
      WHERE ${played} ORDER BY r.value DESC, m.score_host + m.score_guest DESC, m.played_at LIMIT 1`),
    one(sql<RecordMatch[]>`
      ${matchSelect(rec, sql`, LATERAL (SELECT (m.score_host + m.score_guest)::int AS value, NULL::int AS side) r`)}
      WHERE ${played} ORDER BY r.value DESC, m.played_at LIMIT 1`),
    // but en or : la minute du dernier but d'un match allé en prolongation (minute > 90)
    one(sql<RecordMatch[]>`
      ${matchSelect(rec, sql`, LATERAL (SELECT max(g.minute)::int - 90 AS value, (array_agg(g.side ORDER BY g.minute DESC))[1]::int AS side
                                        FROM match_events g WHERE g.match_id = m.id AND g.kind IN ('goal', 'own_goal')) r`)}
      WHERE ${played} AND m.golden_goal AND r.value > 0 ORDER BY r.value, m.played_at LIMIT 1`),
    sql<RecordMatch[]>`
      ${matchSelect(rec, sql`, LATERAL (SELECT w.max_deficit::int AS value, w.side::int AS side FROM match_players w
                                        WHERE w.match_id = m.id AND w.result = 'W' AND w.max_deficit >= ${COMEBACK_MIN}) r`)}
      WHERE ${played} ORDER BY r.value DESC, m.played_at DESC LIMIT 10`,
    // plus longue série de victoires en classé : îlots de résultats identiques consécutifs
    one(sql<RecordPlayer[]>`
      WITH r AS (
        SELECT mp.player_id, mp.result, m.id, m.played_at,
               row_number() OVER (PARTITION BY mp.player_id ORDER BY m.played_at, m.id)
               - row_number() OVER (PARTITION BY mp.player_id, mp.result ORDER BY m.played_at, m.id) AS grp
        FROM match_players mp JOIN matches m ON m.id = mp.match_id
        WHERE m.rated AND mp.player_id IS NOT NULL
      ), s AS (
        SELECT player_id, count(*)::int AS value, max(played_at) AS last, (array_agg(id ORDER BY played_at DESC))[1] AS match_id
        FROM r WHERE result = 'W' GROUP BY player_id, grp
      )
      SELECT s.player_id, p.name, p.tag, NULL::smallint AS animal, s.value, s.match_id, extract(epoch FROM s.last)::float8 AS played
      FROM s JOIN players p ON p.id = s.player_id ORDER BY s.value DESC, s.last LIMIT 1`),
    one(sql<RecordPlayer[]>`
      SELECT p.id AS player_id, p.name, p.tag, NULL::smallint AS animal, p.peak AS value, NULL::int AS match_id, NULL::float8 AS played
      FROM players p WHERE p.games > 0 ORDER BY p.peak DESC, p.id LIMIT 1`),
    one(sql<RecordPlayer[]>`
      SELECT mp.player_id, mp.name, p.tag, mp.animal, mp.delta AS value, m.id AS match_id, extract(epoch FROM m.played_at)::float8 AS played
      FROM match_players mp JOIN matches m ON m.id = mp.match_id LEFT JOIN players p ON p.id = mp.player_id
      WHERE m.rated AND ${played} ORDER BY mp.delta DESC, m.played_at LIMIT 1`),
    one(sql<RecordPlayer[]>`
      SELECT mp.player_id, mp.name, p.tag, mp.animal, mp.supers::int AS value, m.id AS match_id, extract(epoch FROM m.played_at)::float8 AS played
      FROM match_players mp JOIN matches m ON m.id = mp.match_id LEFT JOIN players p ON p.id = mp.player_id
      WHERE mp.supers IS NOT NULL AND ${played} ORDER BY mp.supers DESC, m.played_at LIMIT 1`),
    one(sql<RecordPlayer[]>`
      SELECT mp.player_id, mp.name, p.tag, mp.animal, f.distance AS value, m.id AS match_id,
             extract(epoch FROM m.played_at)::float8 AS played, f.number
      FROM match_footballers f JOIN matches m ON m.id = f.match_id
      JOIN match_players mp ON mp.match_id = f.match_id AND mp.side = f.side LEFT JOIN players p ON p.id = mp.player_id
      WHERE ${played} ORDER BY f.distance DESC, m.played_at LIMIT 1`),
    one(sql<RecordPlayer[]>`
      SELECT mp.player_id, mp.name, p.tag, mp.animal, f.goals::int AS value, m.id AS match_id,
             extract(epoch FROM m.played_at)::float8 AS played, f.number
      FROM match_footballers f JOIN matches m ON m.id = f.match_id
      JOIN match_players mp ON mp.match_id = f.match_id AND mp.side = f.side LEFT JOIN players p ON p.id = mp.player_id
      WHERE ${played} AND f.goals > 0 ORDER BY f.goals DESC, m.played_at LIMIT 1`),
  ]);
  return { biggestWin, mostGoals, fastestGolden, comebacks, streak, peak, delta, supers, distance, footballerGoals };
}

// --- Ligues en ligne ---

export interface LeagueRow {
  id: number;
  closed: boolean;
  updated: number;
  data: LeagueData;
}

/** Ligues lancées (celles encore en inscription n'ont ni calendrier ni classement), les plus récentes d'abord. */
export async function getLeagues(limit = 60): Promise<LeagueRow[]> {
  try {
    return await db()<LeagueRow[]>`
      SELECT id, closed, updated, data FROM leagues
      WHERE jsonb_typeof(data->'league') = 'object' ORDER BY updated DESC LIMIT ${limit}`;
  } catch {
    return []; // base d'avant les ligues en ligne
  }
}

export async function getLeague(id: number) {
  const sql = db();
  const [row] = await sql<LeagueRow[]>`
    SELECT id, closed, updated, data FROM leagues WHERE id = ${id} AND jsonb_typeof(data->'league') = 'object'`;
  if (!row) return null;
  // matchs joués en ligne entre deux joueurs (les matchs contre l'IA se jouent en solo et ne sont pas enregistrés)
  const matches = await sql<{ id: number; key: number }[]>`
    SELECT id, league_key AS key FROM matches WHERE kind = 'league' AND league_id = ${id} AND league_key IS NOT NULL ORDER BY played_at`;
  return { ...row, matchByKey: new Map(matches.map((m) => [m.key, m.id])) };
}

// --- Tournois en ligne ---

export interface CupRow {
  id: number;
  code: string;
  closed: boolean;
  updated: number;
  data: CupData;
}

/** Tournois (en inscription compris, mais pas ceux fermés avant le départ), les plus récents d'abord. */
export async function getCups(limit = 60): Promise<CupRow[]> {
  try {
    return await db()<CupRow[]>`
      SELECT id, code, closed, updated, data FROM cups
      WHERE NOT closed OR jsonb_typeof(data->'cup') = 'object' ORDER BY updated DESC LIMIT ${limit}`;
  } catch {
    return []; // base d'avant les tournois
  }
}

/** Un match de tournoi joué en ligne : sa fiche et les deux équipes (côté 0 : le joueur A du match, l'hôte). */
export interface CupGame {
  id: number;
  key: number;
  a: number | null;
  b: number | null;
}

export async function getCup(id: number) {
  const sql = db();
  let row: CupRow | undefined;
  try {
    [row] = await sql<CupRow[]>`SELECT id, code, closed, updated, data FROM cups WHERE id = ${id}`;
  } catch {
    return null;
  }
  if (!row) return null;
  // le dernier match compté de chaque clé (un nul du tableau est rejoué : la même clé revient)
  const games = await sql<CupGame[]>`
    SELECT DISTINCT ON (m.league_key) m.id, m.league_key AS key,
      (SELECT animal FROM match_players WHERE match_id = m.id AND side = 0) AS a,
      (SELECT animal FROM match_players WHERE match_id = m.id AND side = 1) AS b
    FROM matches m WHERE m.kind = 'cup' AND m.league_id = ${id} AND m.league_key IS NOT NULL
    ORDER BY m.league_key, m.played_at DESC`;
  return { ...row, games: new Map(games.map((g) => [g.key, g])) };
}

// --- Fiche d'une équipe (méta) ---
export async function getTeamMeta(animal: number, kind: string | null) {
  const sql = db();
  const anyKind = kind ? sql`AND m.kind = ${kind}` : sql``;
  // les statistiques ne comptent que les matchs joués ; les forfaits restent dans les derniers matchs et à part
  const kindF = sql`${anyKind} AND m.outcome = 'played'`;
  const [[{ n: total }], ranking, [avg], opponents, footballers, supers, schemes, heat, minutes, recent, shotsFor, shotsAgainst, possession, [forfeits]] =
    await Promise.all([
      sql<{ n: number }[]>`SELECT count(*)::int AS n FROM matches m WHERE true ${kindF}`,
      sql<{ animal: number; n: number; w: number; d: number }[]>`
        SELECT mp.animal, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
        FROM match_players mp JOIN matches m ON m.id = mp.match_id
        WHERE mp.animal IS NOT NULL ${kindF} GROUP BY mp.animal`,
      sql<{
        n: number; w: number; d: number; l: number; goals: number | null; conceded: number | null;
        shots: number | null; shots_against: number | null; possession: number | null; passes_ok: number | null;
        passes: number | null; recoveries: number | null; saves: number | null; supers: number | null;
        clean: number; scored: number; max_goals: number | null; best_diff: number | null;
      }[]>`
        SELECT count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d,
               sum((mp.result = 'L')::int)::int AS l, avg(mp.goals)::float8 AS goals, avg(o.goals)::float8 AS conceded,
               avg(mp.shots)::float8 AS shots, avg(o.shots)::float8 AS shots_against, avg(mp.possession)::float8 AS possession,
               sum(mp.passes_ok)::int AS passes_ok, sum(mp.passes)::int AS passes, avg(mp.recoveries)::float8 AS recoveries,
               avg(mp.saves)::float8 AS saves, avg(mp.supers)::float8 AS supers,
               sum((o.goals = 0)::int)::int AS clean, sum((mp.goals > 0)::int)::int AS scored,
               max(mp.goals)::int AS max_goals, max(mp.goals - o.goals)::int AS best_diff
        FROM match_players mp JOIN matches m ON m.id = mp.match_id
        JOIN match_players o ON o.match_id = mp.match_id AND o.side <> mp.side
        WHERE mp.animal = ${animal} ${kindF}`,
      sql<{ animal: number; n: number; w: number; d: number; goals: number; conceded: number }[]>`
        SELECT o.animal, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d,
               avg(mp.goals)::float8 AS goals, avg(o.goals)::float8 AS conceded
        FROM match_players mp JOIN matches m ON m.id = mp.match_id
        JOIN match_players o ON o.match_id = mp.match_id AND o.side <> mp.side
        WHERE mp.animal = ${animal} AND o.animal IS NOT NULL ${kindF}
        GROUP BY o.animal ORDER BY (sum((mp.result = 'W')::int) + 0.5 * sum((mp.result = 'D')::int))::float8 / count(*) DESC, count(*) DESC`,
      sql<{ number: number; role: string | null; n: number; goals: number; shots: number; passes: number; passes_ok: number; recoveries: number }[]>`
        SELECT f.number, mode() WITHIN GROUP (ORDER BY f.role) AS role, count(*)::int AS n,
               sum(f.goals)::int AS goals, sum(f.shots)::int AS shots, sum(f.passes)::int AS passes,
               sum(f.passes_ok)::int AS passes_ok, sum(f.recoveries)::int AS recoveries
        FROM match_footballers f JOIN match_players mp ON mp.match_id = f.match_id AND mp.side = f.side
        JOIN matches m ON m.id = f.match_id
        WHERE mp.animal = ${animal} ${kindF}
        GROUP BY f.number ORDER BY f.number`,
      sql<{ super_type: number; uses: number; n: number; w: number; d: number }[]>`
        WITH u AS (
          SELECT e.match_id, e.side, e.super_type, count(*)::int AS uses
          FROM match_events e JOIN matches m ON m.id = e.match_id
          JOIN match_players mp ON mp.match_id = e.match_id AND mp.side = e.side
          WHERE e.kind = 'super' AND e.super_type IS NOT NULL AND mp.animal = ${animal} ${kindF}
          GROUP BY 1, 2, 3
        )
        SELECT u.super_type, sum(u.uses)::int AS uses, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
        FROM u JOIN match_players mp ON mp.match_id = u.match_id AND mp.side = u.side
        GROUP BY u.super_type ORDER BY uses DESC`,
      sql<{ scheme: string; n: number; w: number; d: number }[]>`
        SELECT mp.scheme, count(*)::int AS n, sum((mp.result = 'W')::int)::int AS w, sum((mp.result = 'D')::int)::int AS d
        FROM match_players mp JOIN matches m ON m.id = mp.match_id
        WHERE mp.animal = ${animal} AND mp.scheme IS NOT NULL ${kindF} GROUP BY mp.scheme ORDER BY n DESC`,
      sql<{ i: number; v: number }[]>`
        SELECT h.i::int AS i, avg(h.v)::float8 AS v
        FROM match_players mp JOIN matches m ON m.id = mp.match_id, unnest(mp.heatmap) WITH ORDINALITY AS h(v, i)
        WHERE mp.animal = ${animal} AND mp.heat_depth = 12 AND mp.heat_lateral = 8 ${kindF}
        GROUP BY h.i ORDER BY h.i`,
      // buts contre son camp : side = l'équipe à qui le but profite
      sql<{ period: number; scored: number; conceded: number }[]>`
        SELECT least(5, (e.minute - 1) / 15)::int AS period,
               sum((e.side = mp.side)::int)::int AS scored, sum((e.side <> mp.side)::int)::int AS conceded
        FROM match_events e JOIN matches m ON m.id = e.match_id
        JOIN match_players mp ON mp.match_id = e.match_id AND mp.animal = ${animal}
        WHERE e.kind IN ('goal', 'own_goal') ${kindF}
        GROUP BY 1 ORDER BY 1`,
      sql<MatchRow[]>`
        ${matchSelect()} WHERE (h.animal = ${animal} OR gu.animal = ${animal}) ${anyKind}
        ORDER BY m.played_at DESC LIMIT 10`,
      getShotMap(kind, animal),
      getShotMap(kind, animal, true),
      // temps de balle détaillé (matchs méta mesurés par ModMeta.DiagPossession) : l'équipe, puis ses adversaires
      sql<PossessionDiag[]>`
        SELECT (p.side = mp.side) AS mine, count(*)::int AS n,
               avg(p.hold)::float8 AS hold, avg(p.loose)::float8 AS loose, avg(p.gk_hold)::float8 AS gk_hold,
               avg(p.super_time)::float8 AS super_time, avg(p.spells)::float8 AS spells,
               avg(p.spells_dead)::float8 AS spells_dead, avg(p.play)::float8 AS play,
               avg(p.longest)::float8 AS longest, avg(p.game_counter)::float8 AS game_counter
        FROM match_possession p JOIN matches m ON m.id = p.match_id
        JOIN match_players mp ON mp.match_id = p.match_id AND mp.animal = ${animal}
        WHERE true ${kindF}
        GROUP BY 1`,
      // forfaits de l'équipe (c'est elle qui a quitté le match)
      sql<{ n: number }[]>`
        SELECT count(*)::int AS n FROM match_players mp JOIN matches m ON m.id = mp.match_id
        WHERE m.outcome = 'forfeit' AND mp.side = m.forfeit_side AND mp.animal = ${animal} ${anyKind}`,
    ]);
  if (!avg || !avg.n) return null;
  const ranked = ranking.filter((r) => r.n > 0).sort((a, b) => (b.w + b.d / 2) / b.n - (a.w + a.d / 2) / a.n || b.n - a.n);
  const rankPos = ranked.findIndex((r) => r.animal === animal) + 1;
  const max = Math.max(0, ...heat.map((h) => h.v));
  const heatGrid =
    heat.length === 96 && max > 0
      ? Array.from({ length: 12 }, (_, d) => heat.slice(d * 8, (d + 1) * 8).map((h) => Math.round((h.v / max) * 255)))
      : null;
  return {
    total, avg, rankPos, teamsRanked: ranked.length, forfeits: forfeits.n, opponents, footballers, supers, schemes, heatGrid, minutes, recent,
    shotsFor, shotsAgainst,
    possession: {
      mine: possession.find((p) => p.mine) ?? null,
      opp: possession.find((p) => !p.mine) ?? null,
    },
  };
}

// moyennes par match, en secondes de jeu (état 0) ; voir match_possession dans server/schema.sql
export type PossessionDiag = {
  mine: boolean; n: number; hold: number; loose: number; gk_hold: number; super_time: number; spells: number;
  spells_dead: number; play: number; longest: number; game_counter: number;
};

// --- Direct (table live_matches, réécrite toutes les 3 s par le serveur de jeu) ---

export interface LiveTeam {
  shots: number;
  possession: number;
  passes_ok: number;
  passes: number;
  recoveries: number;
  saves: number;
  supers: number;
  goals: { minute: number; number: number; own_goal: boolean }[];
  super_events: { minute: number; type: number }[];
  shot_events: { minute: number; number: number; depth: number; lateral: number; result: string }[];
}

export interface LiveRow {
  key: string;
  kind: string;
  started: number | null;
  updated: number;
  host_id: number | null;
  host_name: string;
  host_tag: string | null;
  host_animal: number | null;
  host_elo: number | null;
  guest_id: number | null;
  guest_name: string;
  guest_tag: string | null;
  guest_animal: number | null;
  guest_elo: number | null;
  score_host: number;
  score_guest: number;
  minute: number | null; // null : l'hôte a un mod d'avant le direct (v13)
  half: number | null; // 0, 1, 2 = but en or
  half_seconds: number | null;
  stadium: number | null;
  spectators: number;
  stats: { golden_goal: boolean; teams: LiveTeam[] } | null;
  ended: boolean;
  outcome: string | null; // played | forfeit | void
  match_id: number | null; // fiche du match une fois enregistré
}

function liveSelect() {
  // une ligne qui n'a pas été réécrite depuis 30 s vient d'un serveur de jeu arrêté
  return db()`
    SELECT key, kind, extract(epoch FROM started_at)::float8 AS started, extract(epoch FROM updated)::float8 AS updated,
           host_id, host_name, hp.tag AS host_tag, host_animal, host_elo,
           guest_id, guest_name, gp.tag AS guest_tag, guest_animal, guest_elo,
           score_host, score_guest, minute, half, half_seconds, stadium, spectators, stats, ended, outcome, match_id
    FROM live_matches l LEFT JOIN players hp ON hp.id = l.host_id LEFT JOIN players gp ON gp.id = l.guest_id
    WHERE updated > now() - interval '30 seconds'`;
}

/** Matchs en cours (les mieux classés d'abord), puis ceux qui viennent de finir. */
export async function getLiveMatches(): Promise<LiveRow[]> {
  try {
    return await db()<LiveRow[]>`
      ${liveSelect()} ORDER BY ended, coalesce(host_elo, 0) + coalesce(guest_elo, 0) DESC, started_at DESC`;
  } catch {
    return []; // base d'avant le direct (pas de table live_matches)
  }
}

export async function getLiveMatch(key: string): Promise<LiveRow | null> {
  try {
    const [row] = await db()<LiveRow[]>`${liveSelect()} AND l.key = ${key}`;
    return row ?? null;
  } catch {
    return null;
  }
}

// --- Face-à-face entre deux joueurs (page /h2h/a/b) et adversaires d'un joueur (profil) ---

export interface H2HPlayer {
  id: number;
  name: string;
  tag: string | null;
  elo: number;
  peak: number;
  games: number;
  solo_elo: number | null;
  solo_games: number;
}

/** Bilan et moyennes d'un joueur dans les matchs contre l'autre. */
export interface H2HSide {
  n: number; // tous les matchs, forfaits compris
  w: number;
  d: number;
  l: number;
  ranked: number;
  rw: number;
  rd: number;
  rl: number;
  elo: number; // Elo gagné (ou perdu) contre l'autre, en classé
  goals: number; // buts marqués, tous les matchs
  played: number; // matchs allés au bout avec statistiques (moyennes ci-dessous)
  avg_goals: number | null;
  shots: number | null;
  possession: number | null;
  passes_ok: number | null;
  passes: number | null;
  recoveries: number | null;
  saves: number | null;
  supers: number | null;
  head_goals: number; // buts de la tête (matchs où la tête est enregistrée : depuis la 3.1)
  head_known: number; // buts dont on sait s'ils sont de la tête
  biggest: number | null; // plus large victoire (écart)
  biggest_id: number | null;
}

export interface H2HCount { key: string; n: number; w: number; d: number }

export async function getHeadToHead(a: number, b: number) {
  const sql = db();
  const players = await sql<H2HPlayer[]>`
    SELECT id, name, tag, elo, peak, games, solo_elo, solo_games FROM players WHERE id IN (${a}, ${b})`;
  const pa = players.find((p) => p.id === a);
  const pb = players.find((p) => p.id === b);
  if (!pa || !pb) return null;
  // matchs entre les deux : les lignes match_players de chacun dans ces matchs
  const pair = sql`
    SELECT me.*, m.rated, m.outcome, m.played_at, o.goals AS opp_goals
    FROM match_players me
    JOIN match_players o ON o.match_id = me.match_id AND o.side <> me.side
    JOIN matches m ON m.id = me.match_id
    WHERE me.player_id = ${a} AND o.player_id = ${b}
       OR me.player_id = ${b} AND o.player_id = ${a}`;
  const [matches, sides, heads, teams, schemes] = await Promise.all([
    sql<MatchRow[]>`${matchSelect()}
      WHERE h.player_id = ${a} AND gu.player_id = ${b} OR h.player_id = ${b} AND gu.player_id = ${a}
      ORDER BY m.played_at DESC LIMIT 60`,
    sql<(Omit<H2HSide, "head_goals" | "head_known"> & { player_id: number })[]>`
      SELECT x.player_id, count(*)::int AS n,
             sum((x.result = 'W')::int)::int AS w, sum((x.result = 'D')::int)::int AS d, sum((x.result = 'L')::int)::int AS l,
             count(*) FILTER (WHERE x.rated)::int AS ranked,
             count(*) FILTER (WHERE x.rated AND x.result = 'W')::int AS rw,
             count(*) FILTER (WHERE x.rated AND x.result = 'D')::int AS rd,
             count(*) FILTER (WHERE x.rated AND x.result = 'L')::int AS rl,
             coalesce(sum(x.delta) FILTER (WHERE x.rated), 0)::int AS elo,
             coalesce(sum(x.goals), 0)::int AS goals,
             count(*) FILTER (WHERE x.outcome = 'played' AND x.shots IS NOT NULL)::int AS played,
             avg(x.goals) FILTER (WHERE x.outcome = 'played' AND x.shots IS NOT NULL)::float8 AS avg_goals,
             avg(x.shots) FILTER (WHERE x.outcome = 'played')::float8 AS shots,
             avg(x.possession) FILTER (WHERE x.outcome = 'played')::float8 AS possession,
             sum(x.passes_ok) FILTER (WHERE x.outcome = 'played')::int AS passes_ok,
             sum(x.passes) FILTER (WHERE x.outcome = 'played')::int AS passes,
             avg(x.recoveries) FILTER (WHERE x.outcome = 'played')::float8 AS recoveries,
             avg(x.saves) FILTER (WHERE x.outcome = 'played')::float8 AS saves,
             avg(x.supers) FILTER (WHERE x.outcome = 'played')::float8 AS supers,
             max(x.goals - x.opp_goals) FILTER (WHERE x.outcome = 'played' AND x.goals > x.opp_goals)::int AS biggest,
             (array_agg(x.match_id ORDER BY x.goals - x.opp_goals DESC, x.played_at DESC)
                FILTER (WHERE x.outcome = 'played' AND x.goals > x.opp_goals))[1] AS biggest_id
      FROM (${pair}) x GROUP BY x.player_id`,
    sql<{ player_id: number; head_goals: number; head_known: number }[]>`
      SELECT x.player_id, count(*) FILTER (WHERE e.head)::int AS head_goals, count(e.head)::int AS head_known
      FROM (${pair}) x JOIN match_events e ON e.match_id = x.match_id AND e.side = x.side AND e.kind = 'goal'
      GROUP BY x.player_id`,
    sql<(H2HCount & { player_id: number })[]>`
      SELECT x.player_id, x.animal::text AS key, count(*)::int AS n,
             sum((x.result = 'W')::int)::int AS w, sum((x.result = 'D')::int)::int AS d
      FROM (${pair}) x WHERE x.animal IS NOT NULL AND x.outcome = 'played'
      GROUP BY x.player_id, x.animal ORDER BY n DESC`,
    sql<(H2HCount & { player_id: number })[]>`
      SELECT x.player_id, x.scheme AS key, count(*)::int AS n,
             sum((x.result = 'W')::int)::int AS w, sum((x.result = 'D')::int)::int AS d
      FROM (${pair}) x WHERE x.scheme IS NOT NULL AND x.outcome = 'played'
      GROUP BY x.player_id, x.scheme ORDER BY n DESC`,
  ]);
  const empty: H2HSide = {
    n: 0, w: 0, d: 0, l: 0, ranked: 0, rw: 0, rd: 0, rl: 0, elo: 0, goals: 0, played: 0, avg_goals: null, shots: null,
    possession: null, passes_ok: null, passes: null, recoveries: null, saves: null, supers: null, head_goals: 0,
    head_known: 0, biggest: null, biggest_id: null,
  };
  const side = (id: number): H2HSide => {
    const s = sides.find((r) => r.player_id === id);
    const h = heads.find((r) => r.player_id === id);
    return { ...empty, ...s, head_goals: h?.head_goals ?? 0, head_known: h?.head_known ?? 0 };
  };
  // tirs de chacun contre l'autre (cartes)
  const shotsOf = (me: number, opp: number) =>
    shotMap(sql`AND m.outcome = 'played'
      AND EXISTS (SELECT 1 FROM match_players s WHERE s.match_id = e.match_id AND s.side = e.side AND s.player_id = ${me})
      AND EXISTS (SELECT 1 FROM match_players o WHERE o.match_id = e.match_id AND o.side <> e.side AND o.player_id = ${opp})`);
  const [shotsA, shotsB] = await Promise.all([shotsOf(a, b), shotsOf(b, a)]);
  const pick = (rows: (H2HCount & { player_id: number })[], id: number): H2HCount[] =>
    rows.filter((r) => r.player_id === id).map(({ key, n, w, d }) => ({ key, n, w, d }));
  return {
    a: pa, b: pb, matches,
    sideA: side(a), sideB: side(b),
    teamsA: pick(teams, a), teamsB: pick(teams, b),
    schemesA: pick(schemes, a), schemesB: pick(schemes, b),
    shotsA, shotsB,
  };
}

export interface OpponentRow {
  id: number;
  name: string;
  tag: string | null;
  n: number;
  w: number;
  d: number;
  l: number;
  last: number;
}

/** Adversaires d'un joueur (avec un compte), du plus affronté au moins affronté. */
export async function getOpponents(id: number, limit = 8): Promise<OpponentRow[]> {
  const sql = db();
  return sql<OpponentRow[]>`
    SELECT o.player_id AS id, p.name, p.tag, count(*)::int AS n,
           sum((me.result = 'W')::int)::int AS w, sum((me.result = 'D')::int)::int AS d, sum((me.result = 'L')::int)::int AS l,
           extract(epoch FROM max(m.played_at))::float8 AS last
    FROM match_players me
    JOIN match_players o ON o.match_id = me.match_id AND o.side <> me.side
    JOIN matches m ON m.id = me.match_id
    JOIN players p ON p.id = o.player_id
    WHERE me.player_id = ${id} AND o.player_id IS NOT NULL AND o.player_id <> ${id}
    GROUP BY o.player_id, p.name, p.tag
    ORDER BY n DESC, last DESC LIMIT ${limit}`;
}

/** Buts de la tête d'un joueur (profil) : parmi les buts dont on sait s'ils sont de la tête (depuis la 3.1). */
export async function getPlayerHeaders(id: number): Promise<{ head: number; known: number }> {
  const sql = db();
  const [r] = await sql<{ head: number; known: number }[]>`
    SELECT count(*) FILTER (WHERE e.head)::int AS head, count(e.head)::int AS known
    FROM match_events e JOIN match_players mp ON mp.match_id = e.match_id AND mp.side = e.side
    WHERE mp.player_id = ${id} AND e.kind = 'goal'`;
  return r;
}
