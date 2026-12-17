// Routes /api/players et /api/status sur la base de test.
import { afterAll, describe, expect, it } from "vitest";
import postgres from "postgres";
import { GET as players } from "@/app/api/players/route";
import { GET as status } from "@/app/api/status/route";
import { fx, noDb } from "./fixture";

describe.skipIf(noDb)("/api/players", () => {
  const get = (q: string) => players(new Request(`http://site/api/players?q=${encodeURIComponent(q)}`));

  it("suggestions, sans cache", async () => {
    const res = await get("yu");
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toBe("no-store");
    const body = await res.json();
    expect(body.map((p: { id: number }) => p.id)).toEqual([fx.players.yu.id, fx.players.yu2.id]);
    expect(body[0]).toEqual({ id: fx.players.yu.id, name: "yu", tag: fx.players.yu.tag, elo: fx.players.yu.elo, games: 5, team: 7 });
  });

  it("sans saisie, saisie trop longue coupée à 32 caractères", async () => {
    expect(await (await players(new Request("http://site/api/players"))).json()).toEqual([]);
    expect(await (await get("x".repeat(500))).json()).toEqual([]);
  });
});

describe.skipIf(noDb)("/api/status", () => {
  const sql = noDb ? null : postgres(fx.url, { onnotice: () => {} });
  afterAll(async () => {
    await sql?.end();
  });

  it("serveur en ligne", async () => {
    const res = await status();
    expect(res.headers.get("cache-control")).toBe("no-store");
    expect(await res.json()).toEqual({ online: 7, queued: 2, live_matches: 1 });
  });

  it("statut de plus d'une minute : serveur arrêté (null)", async () => {
    await sql!`UPDATE server_status SET updated = now() - interval '2 minutes'`;
    try {
      expect(await (await status()).json()).toBeNull();
    } finally {
      await sql!`UPDATE server_status SET updated = now()`;
    }
  });
});
