// Tests e2e du site dans un vrai navigateur, sur le build de production (voir notes/testing.md) :
//   npm run build && npm run test:e2e
// La base E2E_DATABASE_URL est remplie par e2e/seed.py (server/seed_demo.py, avec ses tournois, + deux ligues) avant les tests, puis
// e2e/seed.py --live y fait tourner de faux matchs en direct pendant les tests (e2e/global-setup.ts).
import path from "node:path";
import { defineConfig, devices } from "@playwright/test";
import { E2E_DATABASE_URL } from "./e2e/env";

const PORT = Number(process.env.E2E_PORT ?? 3100);

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : [["list"], ["html", { open: "never" }]],
  globalSetup: "./e2e/global-setup.ts",
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    locale: "fr-FR",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 7"] }, testMatch: /responsive\.spec\.ts/ },
  ],
  webServer: {
    // le serveur « standalone » de l'image Docker (output: "standalone"), pas next start
    command: "node e2e/serve.mjs",
    url: `http://127.0.0.1:${PORT}/fr`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
    // INSTALLER_DIR : mods/installer du dépôt, comme le volume ./mods/installer de docker-compose.yml (/install.sh)
    env: { PORT: String(PORT), HOSTNAME: "127.0.0.1", DATABASE_URL: E2E_DATABASE_URL, INSTALLER_DIR: path.join(__dirname, "..", "mods", "installer") },
    stdout: "pipe",
  },
});
