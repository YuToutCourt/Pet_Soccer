// lib/cup.ts lit l'état des tournois écrit par server/cups.py : comparaison sur des tournois joués par
// server/cup.py lui-même (tests/fixtures/cup_snapshots.py), à toutes les étapes, plus quelques cas écrits à la main.
import { execFileSync } from "node:child_process";
import path from "node:path";
import { describe, expect, it } from "vitest";
import {
  type CupMatch, cupMatches, cupRounds, type CupState, DOUBLE, FORFEIT_A, FORFEIT_B, GROUP_ROUNDS, groupLetter, koWinner,
  PENDING, PLAYED, QUALIFIERS,
} from "@/lib/cup";

interface Snapshot {
  state: CupState;
  ko_winner: number[];
  last_round: number;
}

const python = process.env.PYTHON ?? (process.platform === "win32" ? "python" : "python3");
const script = path.join(import.meta.dirname, "..", "fixtures", "cup_snapshots.py");
const snapshots: Snapshot[] = JSON.parse(execFileSync(python, [script, "40"], { encoding: "utf8", maxBuffer: 64 << 20 }));

describe("tournois joués par server/cup.py", () => {
  it("couvrent 4, 8 et 16 joueurs, en cours et finis", () => {
    expect(new Set(snapshots.map((s) => s.state.n))).toEqual(new Set([4, 8, 16]));
    expect(snapshots.some((s) => s.state.over)).toBe(true);
    expect(snapshots.some((s) => !s.state.over)).toBe(true);
  });

  it("cupMatches relit Match.to_list() dans l'ordre des clés", () => {
    for (const { state } of snapshots) {
      const ms = cupMatches(state);
      expect(ms.map((m) => m.key)).toEqual(state.matches.map((_, k) => k));
      ms.forEach((m, k) => expect([m.a, m.b, m.ga, m.gb, m.state, m.round, m.group, m.winner]).toEqual(state.matches[k]));
    }
  });

  it("koWinner = Cup.ko_winner() pour chaque match du tableau", () => {
    let decided = 0;
    for (const { state, ko_winner } of snapshots) {
      for (const m of cupMatches(state)) {
        if (m.group !== -1) continue;
        expect(koWinner(m)).toBe(ko_winner[m.key]);
        if (m.state !== PENDING) decided++;
      }
    }
    expect(decided).toBeGreaterThan(50);
  });

  it("cupRounds : le dernier tour d'un tournoi fini est la finale", () => {
    for (const { state, last_round } of snapshots.filter((s) => s.state.over)) {
      expect(cupRounds(state)).toBe(last_round + 1);
      const final = cupMatches(state).filter((m) => m.round === last_round);
      expect(final).toHaveLength(1);
      expect(koWinner(final[0])).toBe(state.champion);
    }
  });
});

describe("cas écrits à la main", () => {
  const ko = (over: Partial<CupMatch>): CupMatch =>
    ({ key: 0, a: 1, b: 2, ga: -1, gb: -1, state: PENDING, round: GROUP_ROUNDS, group: -1, winner: -1, ...over });

  it("vainqueur selon l'état du match", () => {
    expect(koWinner(ko({}))).toBe(-1);
    expect(koWinner(ko({ state: PLAYED, ga: 2, gb: 1 }))).toBe(1);
    expect(koWinner(ko({ state: PLAYED, ga: 0, gb: 3 }))).toBe(2);
    expect(koWinner(ko({ state: FORFEIT_A }))).toBe(2);
    expect(koWinner(ko({ state: FORFEIT_B }))).toBe(1);
    expect(koWinner(ko({ state: DOUBLE, winner: 2 }))).toBe(2);
  });

  it("tours : 3 de poule puis le tableau (2 qualifiés par poule)", () => {
    const state = (groups: number): CupState =>
      ({ n: groups * 4, groups: Array.from({ length: groups }, () => [0, 1, 2, 3]), matches: [], round: 0, left: [],
        over: false, champion: -1 });
    expect(QUALIFIERS).toBe(2);
    expect(cupRounds(state(1))).toBe(GROUP_ROUNDS + 1); // finale directe
    expect(cupRounds(state(2))).toBe(GROUP_ROUNDS + 2); // demies, finale
    expect(cupRounds(state(4))).toBe(GROUP_ROUNDS + 3); // quarts, demies, finale
  });

  it("lettres des poules", () => {
    expect([0, 1, 2, 3].map(groupLetter)).toEqual(["A", "B", "C", "D"]);
  });
});
