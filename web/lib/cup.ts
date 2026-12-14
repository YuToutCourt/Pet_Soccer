// Tournois en ligne (table cups : l'état complet de server/cups.py en JSON). Le serveur y ajoute le classement de
// chaque poule déjà départagé (table), pour ne pas refaire ici les critères de server/cup.py.

/** État d'un match (cup.py). */
export const PENDING = 0;
export const PLAYED = 1;
export const FORFEIT_A = 2; // A forfait : B gagne 3-0
export const FORFEIT_B = 3;
export const DOUBLE = 4; // forfait des deux (dans le tableau, winner dit qui passe)
export const GROUP_ROUNDS = 3;
export const QUALIFIERS = 2; // par poule

export interface CupMember {
  player_id: number;
  name: string;
  elo: number;
  left: boolean;
}

/** cup.Match.to_list() : [a, b, ga, gb, state, round, group, winner] ; -1 : pas connu, group -1 : tableau. */
export type CupMatchList = [number, number, number, number, number, number, number, number];

export interface CupState {
  n: number;
  groups: number[][];
  matches: CupMatchList[];
  round: number;
  left: number[];
  over: boolean;
  champion: number;
}

export interface TableRow {
  player: number;
  played: number;
  won: number;
  drawn: number;
  lost: number;
  gf: number;
  ga: number;
  pts: number;
}

/** cups.OnlineCup.to_dict() + table. */
export interface CupData {
  code: string;
  owner: number;
  settings: { delay: number; half: number };
  size: number;
  members: CupMember[];
  created: number;
  deadline: number;
  over_at: number;
  cup: CupState | null;
  table?: TableRow[][];
}

export interface CupMatch {
  key: number; // matches.league_key
  a: number;
  b: number;
  ga: number;
  gb: number;
  state: number;
  round: number;
  group: number;
  winner: number;
}

export function cupMatches(c: CupState): CupMatch[] {
  return c.matches.map(([a, b, ga, gb, state, round, group, winner], key) => ({ key, a, b, ga, gb, state, round, group, winner }));
}

/** Nombre de tours : 3 de poule, puis le tableau (2 qualifiés par poule). */
export function cupRounds(c: CupState): number {
  let ko = 0;
  while (1 << ko < QUALIFIERS * c.groups.length) ko++;
  return GROUP_ROUNDS + ko;
}

/** Vainqueur d'un match tranché du tableau, -1 sinon. */
export function koWinner(m: CupMatch): number {
  if (m.state === PENDING) return -1;
  if (m.state === DOUBLE) return m.winner;
  if (m.state === FORFEIT_A) return m.b;
  if (m.state === FORFEIT_B) return m.a;
  return m.ga > m.gb ? m.a : m.b;
}

export const groupLetter = (g: number) => String.fromCharCode(65 + g);
