// lib/league.ts recalcule le classement des ligues comme server/league.py : comparaison sur des ligues jouées par le
// serveur lui-même (tests/fixtures/leagues.py), à toutes les étapes, plus quelques cas écrits à la main.
import { execFileSync } from "node:child_process";
import path from "node:path";
import { describe, expect, it } from "vitest";
import {
  bracket, bracketTree, fixturesByRound, GF, GF2, KEY_PLAYOFFS, LB, type LeagueData, type LeagueState, membersByTeam,
  PHASE_LEAGUE, PHASE_OVER, PHASE_PLAYOFFS, standings, WB,
} from "@/lib/league";

interface Snapshot {
  state: LeagueState & { f_round: number[]; b_src_a: number[] };
  ranking: number[];
  stats: number[][]; // joués, gagnés, nuls, perdus, pour, contre, points
}

const python = process.env.PYTHON ?? (process.platform === "win32" ? "python" : "python3");
const script = path.join(import.meta.dirname, "..", "fixtures", "leagues.py");
const snapshots: Snapshot[] = JSON.parse(execFileSync(python, [script, "80"], { encoding: "utf8", maxBuffer: 64 << 20 }));

describe("ligues jouées par server/league.py", () => {
  it("couvrent les trois phases", () => {
    const phases = new Set(snapshots.map((s) => s.state.phase));
    expect([...phases].sort()).toEqual([PHASE_LEAGUE, PHASE_PLAYOFFS, PHASE_OVER]);
  });

  it("standings = League.ranking() et League.stats()", () => {
    for (const { state, ranking, stats } of snapshots) {
      const rows = standings(state);
      expect(rows.map((r) => r.team)).toEqual(ranking);
      for (const r of rows) {
        expect([r.played, r.w, r.d, r.l, r.gf, r.ga, r.pts]).toEqual(stats[r.team]);
        expect(r.animal).toBe(state.teams[r.team]);
      }
    }
  });

  it("fixturesByRound : chaque match une fois, dans sa journée", () => {
    for (const { state } of snapshots) {
      const rounds = fixturesByRound(state);
      expect(rounds).toHaveLength(state.rounds);
      const all = rounds.flat();
      expect(all.map((f) => f.key).sort((a, b) => a - b)).toEqual([...state.f_round.keys()]);
      rounds.forEach((fs, r) => fs.forEach((f) => expect(f.round).toBe(r)));
      const n = state.teams.length;
      expect(all).toHaveLength((n * (n - 1)) / 2);
    }
  });

  it("bracket : les matchs actifs du tableau, clés de playoffs", () => {
    for (const { state } of snapshots) {
      const b = bracket(state);
      const active = (state.b_active ?? []).filter(Boolean).length;
      expect(b).toHaveLength(active);
      for (const m of b) {
        expect(m.key).toBeGreaterThanOrEqual(KEY_PLAYOFFS);
        expect([WB, LB, GF, GF2]).toContain(m.type);
        if (m.played) expect(m.ga).not.toBe(m.gb);
      }
    }
  });

  it("bracketTree : chaque match placé une fois, liaisons entre matchs placés", () => {
    let trees = 0;
    for (const { state } of snapshots) {
      const tree = bracketTree(state);
      if (!state.b_type?.length) {
        expect(tree).toBeNull();
        continue;
      }
      trees++;
      const t = tree!;
      const placed = [...t.wb, ...t.lb, ...t.final].map((n) => n.m);
      expect(new Set(placed).size).toBe(placed.length);
      expect(placed.sort((a, b) => a - b)).toEqual(bracket(state).map((b) => b.key - KEY_PLAYOFFS).sort((a, b) => a - b));
      for (const [from, to] of t.links) {
        expect(placed).toContain(from);
        expect(placed).toContain(to);
      }
      for (const n of t.final) expect(n.col).toBe(Math.max(t.wbCols, t.lbCols));
      expect(t.final.map((n) => n.match.type)).toEqual(t.final.length === 2 ? [GF, GF2] : t.final.length ? [GF] : []);
      for (const n of t.wb) expect(n.y).toBeLessThan(t.wbRows);
    }
    expect(trees).toBeGreaterThan(10);
  });
});

function state(over: Partial<LeagueState>): LeagueState {
  return {
    points_win: 3, points_draw: 1, qualifiers: 2, reset: false, teams: [], lots: [], humans: [], phase: PHASE_LEAGUE,
    rounds: 1, round: 0, f_round: [], f_host: [], f_guest: [], f_gh: [], f_gg: [], f_played: [], seed: [], day: 0,
    champion: -1, ...over,
  };
}

describe("cas écrits à la main", () => {
  it("départage : points, différence, buts marqués, victoires, puis tirage au sort", () => {
    // 0 bat 1 2-0, 2 bat 0 1-0, 1 bat 2 3-2 : trois équipes à 3 points
    const lg = state({
      teams: [7, 3, 12], lots: [2, 0, 1], rounds: 3,
      f_round: [0, 1, 2], f_host: [0, 2, 1], f_guest: [1, 0, 2], f_gh: [2, 1, 3], f_gg: [0, 0, 2], f_played: [true, true, true],
    });
    const rows = standings(lg);
    expect(rows.map((r) => r.team)).toEqual([0, 2, 1]); // +1 (2-1), 0 (3-3), -1 (3-4)
    expect(rows.map((r) => r.pts)).toEqual([3, 3, 3]);
    const tie = state({ teams: [1, 2], lots: [1, 0], f_round: [0], f_host: [0], f_guest: [1], f_gh: [1], f_gg: [1], f_played: [true] });
    expect(standings(tie).map((r) => r.team)).toEqual([1, 0]); // tout égal : le plus petit lot d'abord
    expect(standings(tie)[0]).toMatchObject({ played: 1, d: 1, pts: 1, gf: 1, ga: 1 });
  });

  it("matchs pas encore joués ignorés", () => {
    const lg = state({ teams: [1, 2], lots: [0, 1], f_round: [0], f_host: [0], f_guest: [1], f_gh: [0], f_gg: [5], f_played: [false] });
    expect(standings(lg).every((r) => r.played === 0 && r.pts === 0)).toBe(true);
  });

  it("membersByTeam : l'équipe de chaque humain, le membre encore là d'abord", () => {
    const data: LeagueData = {
      owner: 1, created: 0, over_at: 0,
      league: state({ teams: [7, 3, 12] }),
      members: [
        { player_id: 1, name: "a", animal: 3, left: false },
        { player_id: 2, name: "b", animal: 12, left: false },
        { player_id: 3, name: "c", animal: 12, left: true },
        { player_id: 4, name: "d", animal: 5, left: false },
      ],
    };
    const m = membersByTeam(data);
    expect([...m.keys()].sort()).toEqual([1, 2]);
    expect(m.get(1)?.player_id).toBe(1);
    expect(m.get(2)?.player_id).toBe(2);
    expect(membersByTeam({ ...data, league: null }).size).toBe(0);
  });
});
