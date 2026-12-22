// Remplit la base des tests e2e (e2e/seed.py), puis lance e2e/seed.py --live (faux matchs en direct, serveur de
// jeu « en ligne ») pour toute la durée des tests ; la fonction renvoyée l'arrête.
import { execFileSync, spawn } from "node:child_process";
import path from "node:path";
import { E2E_DATABASE_URL } from "./env";

export default async function globalSetup() {
  const python = process.env.PYTHON ?? (process.platform === "win32" ? "python" : "python3");
  const seed = path.join(__dirname, "seed.py");
  const env = { ...process.env, E2E_DATABASE_URL };
  if (!process.env.E2E_NO_SEED) execFileSync(python, [seed], { env, stdio: "inherit" });
  const live = spawn(python, [seed, "--live"], { env, stdio: "ignore" });
  // premier passage du direct écrit avant le premier test
  await new Promise((r) => setTimeout(r, 2500));
  return async () => {
    live.kill("SIGINT");
  };
}
