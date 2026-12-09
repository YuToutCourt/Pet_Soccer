// Ligues en ligne (table leagues : l'état complet de server/leagues.py en JSON). Le classement n'y est pas stocké :
// il est recalculé ici comme le fait server/league.py (League.stats, before, ranking), tirage au sort compris.

export const PHASE_LEAGUE = 0;
export const PHASE_PLAYOFFS = 1;
export const PHASE_OVER = 2;
/** Types de match du tableau à double élimination (league.py : WB, LB, GF, GF2). */
export const WB = 0;
export const LB = 1;
export const GF = 2;
export const GF2 = 3;
/** Clé d'un match de playoffs dans matches.league_key : KEY_PLAYOFFS + numéro du match du tableau. */
export const KEY_PLAYOFFS = 10000;

/** league.League.to_dict() : seuls les champs lus par le site. Les équipes sont des index locaux (teams[i] = animal). */
export interface LeagueState {
  points_win: number;
  points_draw: number;
  qualifiers: number;
  reset: boolean;
  teams: number[];
  lots: number[];
  humans: number[];
  phase: number;
  rounds: number;
  round: number;
  f_round: number[];
  f_host: number[];
  f_guest: number[];
  f_gh: number[];
  f_gg: number[];
  f_played: boolean[];
  seed: number[];
  b_type?: number[];
  b_round?: number[];
  b_index?: number[];
  b_src_a?: number[];
  b_src_b?: number[];
  b_day?: number[];
  b_a?: number[];
  b_b?: number[];
  b_ga?: number[];
  b_gb?: number[];
  b_host_a?: boolean[];
  b_played?: boolean[];
  b_active?: boolean[];
  day: number;
  champion: number;
}

export interface LeagueMember {
  player_id: number;
  name: string;
  animal: number;
  left: boolean;
}

/** leagues.OnlineLeague.to_dict(). */
export interface LeagueData {
  owner: number;
  members: LeagueMember[];
  created: number;
  over_at: number;
  league: LeagueState | null;
}

export interface StandingRow {
  team: number; // index local
  animal: number;
  played: number;
  w: number;
  d: number;
  l: number;
  gf: number;
  ga: number;
  pts: number;
}

/** Classement de la phase de ligue (league.py : stats, before, ranking par insertion). */
export function standings(lg: LeagueState): StandingRow[] {
  const st: StandingRow[] = lg.teams.map((animal, team) => ({ team, animal, played: 0, w: 0, d: 0, l: 0, gf: 0, ga: 0, pts: 0 }));
  const add = (s: StandingRow, gf: number, ga: number) => {
    s.played++;
    if (gf > ga) {
      s.w++;
      s.pts += lg.points_win;
    } else if (gf === ga) {
      s.d++;
      s.pts += lg.points_draw;
    } else s.l++;
    s.gf += gf;
    s.ga += ga;
  };
  for (let f = 0; f < lg.f_round.length; f++) {
    if (!lg.f_played[f]) continue;
    add(st[lg.f_host[f]], lg.f_gh[f], lg.f_gg[f]);
    add(st[lg.f_guest[f]], lg.f_gg[f], lg.f_gh[f]);
  }
  const before = (a: number, b: number) => {
    const x = st[a];
    const y = st[b];
    if (x.pts !== y.pts) return x.pts > y.pts;
    if (x.gf - x.ga !== y.gf - y.ga) return x.gf - x.ga > y.gf - y.ga;
    if (x.gf !== y.gf) return x.gf > y.gf;
    if (x.w !== y.w) return x.w > y.w;
    return (lg.lots[a] ?? 0) < (lg.lots[b] ?? 0);
  };
  const order = st.map((s) => s.team);
  for (let i = 1; i < order.length; i++) {
    const v = order[i];
    let j = i - 1;
    while (j >= 0 && before(v, order[j])) {
      order[j + 1] = order[j];
      j--;
    }
    order[j + 1] = v;
  }
  return order.map((t) => st[t]);
}

export interface Fixture {
  key: number; // matches.league_key
  round: number;
  host: number;
  guest: number;
  gh: number;
  gg: number;
  played: boolean;
}

/** Matchs de la phase de ligue, par journée. */
export function fixturesByRound(lg: LeagueState): Fixture[][] {
  const out: Fixture[][] = Array.from({ length: lg.rounds }, () => []);
  for (let f = 0; f < lg.f_round.length; f++) {
    out[lg.f_round[f]]?.push({
      key: f, round: lg.f_round[f], host: lg.f_host[f], guest: lg.f_guest[f], gh: lg.f_gh[f], gg: lg.f_gg[f], played: lg.f_played[f],
    });
  }
  return out;
}

export interface BracketMatch {
  key: number; // matches.league_key
  type: number;
  round: number;
  index: number;
  day: number;
  a: number; // -1 : pas encore connu
  b: number;
  ga: number;
  gb: number;
  played: boolean;
  /** équipe qui reçoit : a ou b */
  hostA: boolean;
}

/** Matchs du tableau qui ont lieu (la finale « revanche » GF2 seulement si elle est activée). */
export function bracket(lg: LeagueState): BracketMatch[] {
  const n = lg.b_type?.length ?? 0;
  const out: BracketMatch[] = [];
  for (let m = 0; m < n; m++) {
    if (!lg.b_active![m]) continue;
    out.push({
      key: KEY_PLAYOFFS + m, type: lg.b_type![m], round: lg.b_round![m], index: lg.b_index![m], day: lg.b_day![m],
      a: lg.b_a![m], b: lg.b_b![m], ga: lg.b_ga![m], gb: lg.b_gb![m], played: lg.b_played![m], hostA: lg.b_host_a![m],
    });
  }
  return out;
}

/** Équipe locale -> membre humain (le plus récent s'il y en a eu plusieurs sur cette équipe). */
export function membersByTeam(data: LeagueData): Map<number, LeagueMember> {
  const out = new Map<number, LeagueMember>();
  const lg = data.league;
  if (!lg) return out;
  for (const m of data.members) {
    const team = lg.teams.indexOf(m.animal);
    if (team >= 0 && (!out.has(team) || !m.left)) out.set(team, m);
  }
  return out;
}

/** Source d'une place du tableau (league.py) : < SRC_WIN une tête de série, sinon vainqueur ou perdant du match src % 1000. */
export const SRC_WIN = 1000;
export const SRC_LOSE = 2000;

export interface TreeNode {
  match: BracketMatch;
  m: number; // numéro du match dans le tableau
  col: number;
  /** centre vertical, en hauteurs de case, depuis le haut de sa section */
  y: number;
  /** équipe pas encore connue : le match d'où elle viendra comme perdante (null : vainqueur ou tête de série) */
  dropA: number | null;
  dropB: number | null;
}

export interface BracketTree {
  wb: TreeNode[];
  lb: TreeNode[];
  final: TreeNode[]; // grande finale, puis la revanche si elle a lieu
  wbRows: number;
  lbRows: number;
  wbCols: number;
  lbCols: number;
  /** liaisons vainqueur -> match suivant, entre numéros de match */
  links: [number, number][];
}

/**
 * Disposition en arbre du tableau : chaque match est centré entre les deux matchs d'où viennent ses équipes (ou
 * aligné sur le seul qui est dans la même section). Les perdants qui tombent du tableau des gagnants ne sont pas
 * reliés par un trait : la case dit d'où ils viendront.
 */
export function bracketTree(lg: LeagueState): BracketTree | null {
  const n = lg.b_type?.length ?? 0;
  if (!n || !lg.b_src_a || !lg.b_src_b) return null;
  const all = bracket(lg);
  const byM = new Map(all.map((b) => [b.key - KEY_PLAYOFFS, b]));
  const nodes = new Map<number, TreeNode>();
  const links: [number, number][] = [];
  const srcs = (m: number) => [lg.b_src_a![m], lg.b_src_b![m]];
  const winFrom = (src: number) => (src >= SRC_WIN && src < SRC_LOSE ? src % 1000 : null);
  const loseFrom = (src: number) => (src >= SRC_LOSE ? src % 1000 : null);

  const place = (type: number) => {
    const ms = [...byM.entries()].filter(([, b]) => b.type === type).sort(([, x], [, y]) => x.round - y.round || x.index - y.index);
    const out: TreeNode[] = [];
    for (const [m, b] of ms) {
      const from = srcs(m).map(winFrom).filter((s): s is number => s != null && nodes.has(s) && byM.get(s)!.type === type);
      for (const s of from) links.push([s, m]);
      const y = from.length ? from.reduce((a, s) => a + nodes.get(s)!.y, 0) / from.length : b.index;
      const node: TreeNode = {
        match: b, m, col: b.round, y,
        dropA: b.a < 0 ? loseFrom(lg.b_src_a![m]) : null,
        dropB: b.b < 0 ? loseFrom(lg.b_src_b![m]) : null,
      };
      nodes.set(m, node);
      out.push(node);
    }
    return out;
  };
  const wb = place(WB);
  const lb = place(LB);
  const rows = (ns: TreeNode[]) => (ns.length ? Math.max(...ns.map((x) => x.y)) + 1 : 0);
  const cols = (ns: TreeNode[]) => (ns.length ? Math.max(...ns.map((x) => x.col)) + 1 : 0);
  const final: TreeNode[] = [];
  for (const [m, b] of [...byM.entries()].filter(([, b]) => b.type === GF || b.type === GF2).sort(([x], [y]) => x - y)) {
    if (b.type === GF) for (const s of srcs(m).map(winFrom)) if (s != null && nodes.has(s)) links.push([s, m]);
    const node: TreeNode = { match: b, m, col: Math.max(cols(wb), cols(lb)), y: final.length, dropA: null, dropB: null };
    nodes.set(m, node);
    final.push(node);
  }
  return { wb, lb, final, wbRows: rows(wb), lbRows: rows(lb), wbCols: cols(wb), lbCols: cols(lb), links };
}
