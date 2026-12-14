// Ce que tests/fixtures/fill_db.py a mis dans la base de test.
import { inject } from "vitest";

export interface FixturePlayer {
  id: number;
  tag: string;
  elo: number;
  games: number;
  wins: number;
  draws: number;
  losses: number;
  peak: number;
}

export interface Fixture {
  url: string;
  players: Record<"yu" | "bob" | "yu2" | "chloe" | "lonely", FixturePlayer>;
  matches: Record<"first" | "draw" | "big_win" | "forfeit" | "private" | "comeback" | "league", number>;
  league: { ranking: number[]; champion: number; teams: number[]; played: number[] };
}

declare module "vitest" {
  export interface ProvidedContext {
    fixture: Fixture | null;
  }
}

export const fx = inject("fixture") as Fixture;
/** Pas de base : chaque fichier fait describe.skipIf(noDb). */
export const noDb = inject("fixture") == null;
