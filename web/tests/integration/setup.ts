// Le site lit DATABASE_URL à sa première requête (lib/db.ts) : la base de test remplie par global-setup.ts.
import { afterAll, inject } from "vitest";
import { db } from "@/lib/db";

const fixture = inject("fixture");
if (fixture) process.env.DATABASE_URL = fixture.url;

afterAll(async () => {
  if (!fixture) return;
  await db().end({ timeout: 1 });
  delete (globalThis as { __petSoccerSql?: unknown }).__petSoccerSql; // lib/db.ts en refait une au besoin
});
