// Remplit la base de test une fois pour tous les tests d'intégration (tests/fixtures/fill_db.py) et passe aux tests
// ce qu'ils doivent y retrouver. Sans Postgres joignable : tests sautés, sauf avec REQUIRE_DB=1 (la CI).
import { execFileSync } from "node:child_process";
import path from "node:path";
import type { TestProject } from "vitest/node";
import type { Fixture } from "./fixture";

export default function setup(project: TestProject) {
  const python = process.env.PYTHON ?? (process.platform === "win32" ? "python" : "python3");
  const script = path.join(import.meta.dirname, "..", "fixtures", "fill_db.py");
  let fixture: Fixture | null = null;
  try {
    fixture = JSON.parse(execFileSync(python, [script], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }));
  } catch (e) {
    const err = e as { status?: number; stderr?: string; message: string };
    const why = `base de test non remplie (${python} ${script}) : ${err.stderr || err.message}`;
    if (process.env.REQUIRE_DB || err.status !== 3) throw new Error(why);
    console.warn(`${why}\ntests d'intégration sautés`);
  }
  project.provide("fixture", fixture);
}
