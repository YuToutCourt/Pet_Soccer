// lib/queries.ts sur la base de test remplie par tests/fixtures/fill_db.py (voir les matchs qui y sont écrits).
import { describe, expect, it } from "vitest";
import * as q from "@/lib/queries";
import { standings } from "@/lib/league";
import { fx, noDb } from "./fixture";

const name = (n: string, tag: string) => `${n}#${tag}`;

describe.skipIf(noDb)("joueurs et classement", () => {
  it("totaux : joueurs classés, matchs, buts", async () => {
    expect(await q.getTotals()).toEqual({ players: 3, matches: 7, goals: 2 + 1 + 0 + 4 + 1 + 1 + 1 + 5 + 3 });
  });

  it("classement : Elo puis matchs, place gardée quand on filtre", async () => {
    const all = await q.getLeaderboard("");
    expect(all.map((r) => r.id)).toEqual([fx.players.yu.id, fx.players.bob.id, fx.players.chloe.id]);
    expect(all.map((r) => r.pos)).toEqual([1, 2, 3]);
    const yu = all[0];
    expect(yu).toMatchObject({ name: "yu", tag: fx.players.yu.tag, elo: fx.players.yu.elo, games: 5, team: 7, alt_elo: 700, alt_games: 5 });
    expect(all[1].alt_elo).toBeNull();
    expect(yu.streak).toBe(0); // le dernier match classé (ligue) est une défaite
    const filtered = await q.getLeaderboard("bob");
    expect(filtered.map((r) => [r.id, r.pos])).toEqual([[fx.players.bob.id, 2]]);
    expect((await q.getLeaderboard("", [0, 390])).map((r) => r.id)).toEqual([fx.players.chloe.id]);
    expect(await q.getLeaderboard("", null, 1)).toHaveLength(1);
  });

  it("classement solo : Elo solo, l'Elo en ligne en petit", async () => {
    const solo = await q.getLeaderboard("", null, 200, true);
    expect(solo.map((r) => [r.id, r.elo, r.alt_elo])).toEqual([
      [fx.players.lonely.id, 1300, null],
      [fx.players.yu.id, 700, fx.players.yu.elo],
    ]);
    expect(solo[1]).toMatchObject({ games: 5, wins: 3, peak: 750, streak: 0 });
  });

  it("nombre de joueurs par rang", async () => {
    expect(await q.getRankCounts()).toMatchObject({ Bronze: 3, Bois: 0, Challenger: 0 });
    expect(await q.getRankCounts(true)).toMatchObject({ Platine: 1, Argent: 1 });
  });

  it.each([
    ["yu#a3f9", { name: "yu", tag: "a3f9" }], ["yu#A3", { name: "yu", tag: "a3" }], ["yu", { name: "yu", tag: null }],
    ["a#b#12", { name: "a#b", tag: "12" }], ["x#zz", { name: "x#zz", tag: null }], ["yu#", { name: "yu", tag: "" }],
  ])("splitTag(%s)", (text, out) => {
    expect(q.splitTag(text)).toEqual(out);
  });

  it("recherche : commence par la saisie d'abord, % et _ pris à la lettre", async () => {
    const hits = await q.searchPlayers("yu");
    expect(hits.map((h) => h.id)).toEqual([fx.players.yu.id, fx.players.yu2.id]);
    expect(hits[1].team).toBe(12);
    expect((await q.searchPlayers("%")).map((h) => h.id)).toEqual([fx.players.bob.id]);
    expect(await q.searchPlayers("y_")).toEqual([]);
    expect(await q.searchPlayers("   ")).toEqual([]);
    expect((await q.searchPlayers(name("YU", fx.players.yu2.tag.slice(0, 2)))).map((h) => h.id)).toEqual([fx.players.yu2.id]);
    expect((await q.searchPlayers("cla")).map((h) => h.id)).toEqual([fx.players.lonely.id]);
    expect(await q.searchPlayers("a", 1)).toHaveLength(1);
  });

  it("joueur par son nom : tag exact, sinon le plus de matchs, sinon sans majuscules", async () => {
    expect(await q.findPlayerByName(name("Yu", fx.players.yu2.tag))).toBe(fx.players.yu2.id);
    expect(await q.findPlayerByName("Yu")).toBe(fx.players.yu2.id);
    expect(await q.findPlayerByName("YU")).toBe(fx.players.yu.id);
    expect(await q.findPlayerByName("chloé")).toBe(fx.players.chloe.id);
    expect(await q.findPlayerByName("personne")).toBeNull();
  });
});

describe.skipIf(noDb)("matchs", () => {
  it("liste paginée, filtre par type", async () => {
    const page = await q.getMatches(null, 1, 3);
    expect([page.total, page.pages, page.page]).toEqual([7, 3, 1]);
    expect(page.rows.map((r) => r.id)).toEqual([fx.matches.league, fx.matches.comeback, fx.matches.private]);
    expect((await q.getMatches(null, 99, 3)).page).toBe(3);
    expect((await q.getMatches(null, -1, 3)).page).toBe(1);
    expect((await q.getMatches("private", 1)).rows.map((r) => r.id)).toEqual([fx.matches.private]);
    expect((await q.getMatches("league", 1)).total).toBe(1);
    const empty = await q.getMatches("nope", 1);
    expect([empty.total, empty.pages, empty.rows.length]).toEqual([0, 1, 0]);
  });

  it("une ligne de match : joueurs, tags, Elo, forfait", async () => {
    const { rows } = await q.getMatches("ranked", 1);
    const forfeit = rows.find((r) => r.id === fx.matches.forfeit)!;
    expect(forfeit).toMatchObject({ forfeit: true, forfeit_side: 0, outcome: "forfeit", score_host: 1, score_guest: 1 });
    expect(forfeit.delta_host).toBeLessThan(0);
    const priv = (await q.getMatches("private", 1)).rows[0];
    expect(priv).toMatchObject({ guest_id: null, guest_name: "Copain", guest_tag: null, rated: false, delta_host: 0 });
  });

  it("détail : côtés, footballeurs, fil du match", async () => {
    const d = (await q.getMatch(fx.matches.first))!;
    expect(d.m).toMatchObject({ room_code: "ABCD", stadium: 2, has_stats: true, golden_goal: false, scheme_host: "BETON" });
    expect(d.sides.map((s) => [s.side, s.tag])).toEqual([[0, fx.players.yu.tag], [1, fx.players.bob.tag]]);
    expect(d.sides[0]).toMatchObject({ shots: 3, possession: 55, roles: ["LIBERO", "STOPPEUR", "DEFENSEUR", "DEFENSEUR", "MILIEU", "PIVOT"] });
    expect(d.sides[0].heatmap).toHaveLength(96);
    expect(d.footballers).toHaveLength(14);
    expect(d.footballers.find((f) => f.side === 0 && f.number === 5)).toMatchObject({ goals: 2, role: "MILIEU" });
    const goals = d.events.filter((e) => e.kind === "goal").map((e) => [e.minute, e.side]);
    expect(goals).toEqual([[10, 0], [30, 1], [60, 0]]);
    expect(d.events.filter((e) => e.kind === "shot")).toHaveLength(5);
    expect(await q.getMatch(999999)).toBeNull();
  });

  it("csc : compté pour l'équipe qui en profite, joueur de l'autre équipe", async () => {
    const d = (await q.getMatch(fx.matches.big_win))!;
    expect(d.events.filter((e) => e.kind === "own_goal").map((e) => [e.side, e.number])).toEqual([[0, 4]]);
    expect(d.footballers.find((f) => f.side === 1 && f.number === 4)!.own_goals).toBe(1);
  });
});

describe.skipIf(noDb)("profil", () => {
  it("bilan, place, courbe d'Elo avec le dodge", async () => {
    const p = (await q.getPlayer(fx.players.bob.id))!;
    expect(p.p).toMatchObject({ name: "Bob_%", elo: fx.players.bob.elo, games: 6, wins: 2, draws: 1, losses: 3 });
    expect([p.rankPos, p.totalPlayers]).toEqual([2, 3]);
    expect(p.matches).toHaveLength(6);
    // 2-1, 0-0, 4-0, forfait de Chloé, remontée de yu, match de ligue gagné, puis le dodge (le plus récent)
    expect(p.history.map((h) => h.result)).toEqual([null, "L", "D", "L", "W", "L", "W", "X"]);
    expect(p.history.at(-1)!.elo).toBe(fx.players.bob.elo);
    expect(p.forfeits).toBe(0);
    expect(p.bestStreak).toBe(1);
  });

  it("équipes, schémas, moyennes, remontées", async () => {
    const p = (await q.getPlayer(fx.players.yu.id))!;
    expect(p.teams).toEqual([{ animal: 7, n: 5, w: 3, d: 1 }]);
    expect(p.schemes).toEqual([{ scheme: "BETON", n: 4, w: 3, d: 1 }]);
    expect(p.averages.n).toBe(4);
    expect(p.averages.max_goals).toBe(4);
    expect(p.comebacks).toMatchObject({ n: 1, max: 2, id: fx.matches.comeback });
    expect(p.form.map((f) => f.result)).toEqual(["L", "W", "W", "D", "W"]);
    expect(p.p.solo_elo).toBe(700);
  });

  it("forfaits et joueur sans match", async () => {
    expect((await q.getPlayer(fx.players.chloe.id))!.forfeits).toBe(1);
    const lonely = (await q.getPlayer(fx.players.lonely.id))!;
    expect([lonely.matches.length, lonely.history.length, lonely.averages.n, lonely.bestStreak]).toEqual([0, 0, 0, 0]);
    expect(await q.getPlayer(999999)).toBeNull();
  });

  it("tirs du joueur", async () => {
    const shots = await q.getPlayerShots(fx.players.yu.id);
    const total = shots.zones.reduce((n, z) => n + z.shots, 0);
    expect(total).toBe(4);
    expect(shots.zones.find((z) => z.zone === "box")).toMatchObject({ shots: 2, goals: 2 });
  });
});

describe.skipIf(noDb)("méta, tirs, records", () => {
  it("méta : équipes, matchups, forfaits à part", async () => {
    const m = await q.getMeta("ranked");
    expect(m.total).toBe(4); // le forfait n'est pas un match joué
    const lions = m.teams.find((t) => t.animal === 7)!;
    expect(lions).toMatchObject({ n: 4, w: 3, d: 1 });
    expect(m.matchups.find((x) => x.a === 7 && x.b === 3)).toMatchObject({ n: 4, w: 3, d: 1 });
    expect(m.forfeits).toEqual({ 12: 1 });
    expect(m.schemes.find((s) => s.scheme === "BETON")).toMatchObject({ n: 4 });
    expect(m.roles.find((r) => r.role === "LIBERO")).toMatchObject({ n: 4 });
    expect(m.scorers[0]).toMatchObject({ animal: 7, number: 5 });
    expect((await q.getMeta(null)).total).toBe(6);
  });

  it("supers : utilisations et buts dans les 10 s", async () => {
    const m = await q.getMeta(null);
    const shot = m.supers.find((s) => s.super_type === 0)!;
    // super à la 58e, but à la 60e : 2 minutes de 240 s / 45, plus de 10 s plus tard
    expect(shot).toMatchObject({ uses: 1, goals: 0, n: 1, w: 1 });
    expect(m.supers.find((s) => s.super_type === 4)).toMatchObject({ uses: 1, goals: 1 });
    expect(m.superBase).toBeGreaterThan(0);
  });

  it("carte des tirs : cases et zones", async () => {
    const all = await q.getShotMap(null);
    expect(all.zones.reduce((n, z) => n + z.shots, 0)).toBe(6);
    expect(all.zones.map((z) => z.zone)).toEqual(["box", "front", "far"]);
    for (const c of all.cells) {
      expect(c.d).toBeGreaterThanOrEqual(0);
      expect(c.d).toBeLessThan(q.SHOT_D);
      expect(c.l).toBeLessThan(q.SHOT_L);
    }
    const bob = await q.getShotMap(null, 3);
    const against = await q.getShotMap(null, 3, true);
    expect(bob.zones.reduce((n, z) => n + z.shots, 0)).toBe(2);
    expect(against.zones.reduce((n, z) => n + z.shots, 0)).toBe(4);
  });

  it("records", async () => {
    const r = await q.getRecords(null);
    expect(r.biggestWin).toMatchObject({ id: fx.matches.big_win, value: 4, side: 0 });
    expect(r.mostGoals).toMatchObject({ id: fx.matches.comeback, value: 5 });
    expect(r.fastestGolden).toMatchObject({ id: fx.matches.comeback, value: 4, side: 1 });
    expect(r.comebacks.map((c) => [c.id, c.value, c.side])).toEqual([[fx.matches.comeback, 2, 1]]);
    expect(r.streak).toMatchObject({ player_id: fx.players.yu.id, value: 2, match_id: fx.matches.comeback });
    expect(r.peak).toMatchObject({ player_id: fx.players.yu.id, value: fx.players.yu.peak });
    expect(r.delta!.value).toBeGreaterThan(0);
    expect(r.supers).toMatchObject({ value: 1 });
    expect(r.distance).toMatchObject({ number: 6, value: 1600 });
    expect(r.footballerGoals).toMatchObject({ number: 5, value: 3, animal: 7 });
    const priv = await q.getRecords("private");
    expect([priv.biggestWin?.id, priv.mostGoals?.id]).toEqual([fx.matches.private, fx.matches.private]);
  });

  it("fiche d'équipe", async () => {
    const t = (await q.getTeamMeta(7, null))!;
    expect(t.total).toBe(6);
    expect(t.avg).toMatchObject({ n: 5, w: 3, d: 1, l: 1, max_goals: 4, clean: 2, best_diff: 4 });
    expect(t.opponents.find((o) => o.animal === 3)).toMatchObject({ n: 5 });
    expect(t.footballers).toHaveLength(7);
    expect(t.heatGrid).toHaveLength(12);
    expect(t.heatGrid!.flat()).toHaveLength(96);
    expect(Math.max(...t.heatGrid!.flat())).toBe(255);
    expect([t.rankPos, t.teamsRanked]).toEqual([2, 4]); // Real Pandrid devant : 1 match, 1 victoire
    expect(t.recent.map((m) => m.id)).toEqual([fx.matches.league, fx.matches.comeback, fx.matches.big_win, fx.matches.draw, fx.matches.first]);
    expect(t.forfeits).toBe(0);
    expect(t.minutes.reduce((n, p) => n + p.scored, 0)).toBe(9);
    // Real Pandrid : un match privé joué, et le forfait de Chloé en classé (compté quel que soit le type demandé)
    expect((await q.getTeamMeta(12, null))!.forfeits).toBe(1);
    expect(await q.getTeamMeta(12, "ranked")).toBeNull(); // aucun match classé joué
    expect(await q.getTeamMeta(0, null)).toBeNull();
  });
});

describe.skipIf(noDb)("ligues", () => {
  it("seules les ligues lancées, les plus récentes d'abord", async () => {
    const leagues = await q.getLeagues();
    expect(leagues.map((l) => l.id)).toEqual([2, 1]);
    expect(await q.getLeagues(1)).toHaveLength(1);
  });

  it("une ligue : état complet, classement recalculé comme le serveur, matchs liés", async () => {
    const lg = (await q.getLeague(1))!;
    expect(lg.data.members.map((m) => m.animal)).toEqual([7, 3]);
    expect(lg.data.league!.phase).toBe(2);
    expect(lg.data.league!.champion).toBe(fx.league.champion);
    expect(standings(lg.data.league!).map((r) => r.team)).toEqual(fx.league.ranking);
    expect([...lg.matchByKey.entries()]).toEqual([[fx.league.played[0], fx.matches.league]]);
    expect(await q.getLeague(3)).toBeNull(); // encore en inscription
    expect(await q.getLeague(42)).toBeNull();
  });
});

describe.skipIf(noDb)("serveur de jeu et direct", () => {
  it("statut du serveur", async () => {
    expect(await q.getServerStatus()).toMatchObject({ online: 7, queued: 2, live_matches: 1 });
  });

  it("matchs en direct", async () => {
    const live = await q.getLiveMatches();
    expect(live.map((l) => l.key)).toEqual(["LIVE-1"]);
    expect(live[0]).toMatchObject({ host_name: "yu", host_tag: fx.players.yu.tag, minute: 33, score_host: 1, ended: false });
    expect((await q.getLiveMatch("LIVE-1"))!.guest_tag).toBe(fx.players.bob.tag);
    expect(await q.getLiveMatch("NOPE")).toBeNull();
  });
});
