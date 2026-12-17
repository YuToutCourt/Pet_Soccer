// Tournois (3.0) : lib/queries.ts sur la base à part des tournois (tests/fixtures/fill_db.py, fill_cups), écrite
// par server/cups.py. À part pour que leurs matchs ne changent pas les totaux vérifiés dans queries.test.ts.
import { describe, expect, it } from "vitest";
import * as q from "@/lib/queries";
import { fx, noDb } from "./fixture";

// setup.ts a pointé DATABASE_URL vers la base principale ; lib/db.ts ne la lit qu'à la première requête
if (!noDb) process.env.DATABASE_URL = fx.cup.url;

describe.skipIf(noDb)("tournois", () => {
  it("lancés ou en inscription, les plus récents d'abord ; pas ceux fermés avant le départ", async () => {
    const cups = await q.getCups();
    expect(cups.map((c) => c.id)).toEqual([2, 1]);
    expect(cups[0].data.cup).toBeNull(); // en inscription
    expect(cups[0].data.settings).toEqual({ delay: 30, half: 5 });
    expect(cups[1].closed).toBe(true);
    expect(await q.getCups(1)).toHaveLength(1);
  });

  it("un tournoi fini : état, classement de la poule, matchs liés (le dernier d'une finale rejouée)", async () => {
    const c = (await q.getCup(1))!;
    expect(c.code).toBe(fx.cup.code);
    const state = c.data.cup!;
    expect(state.over).toBe(true);
    expect(c.data.members[state.champion].player_id).toBe(fx.cup.champion);
    expect(c.data.table).toHaveLength(1);
    expect(c.data.table![0].map((r) => r.played)).toEqual([3, 3, 3, 3]);
    expect(c.data.table![0].map((r) => r.pts)).toEqual([...c.data.table![0].map((r) => r.pts)].sort((x, y) => y - x));
    expect(state.matches).toHaveLength(fx.cup.keys);
    expect(fx.cup.replayed).toBe(1);
    expect(Object.fromEntries([...c.games.entries()].map(([k, g]) => [String(k), g.id]))).toEqual(fx.cup.games);
    for (const g of c.games.values()) expect([g.a, g.b]).toEqual([14, 15]); // Pingouin contre Éléphant
  });

  it("tournoi inconnu, ou en inscription sans match", async () => {
    expect(await q.getCup(42)).toBeNull();
    expect((await q.getCup(2))!.games.size).toBe(0);
  });
});
