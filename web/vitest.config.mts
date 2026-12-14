// Tests du site (voir notes/testing.md) :
//   npm test                   unitaires (lib/, proxy.ts), sans base
//   npm run test:integration   requêtes (lib/queries.ts) et routes /api sur la base de test (TEST_DATABASE_URL),
//                              remplie par tests/fixtures/fill_db.py (Python, code du serveur de jeu)
//   npm run test:e2e           navigateur (Playwright, playwright.config.ts)
import path from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: { alias: { "@": path.resolve(import.meta.dirname) } },
  test: {
    projects: [
      { extends: true, test: { name: "unit", include: ["tests/unit/**/*.test.ts"], environment: "node" } },
      {
        extends: true,
        test: {
          name: "integration",
          include: ["tests/integration/**/*.test.ts"],
          environment: "node",
          globalSetup: ["tests/integration/global-setup.ts"],
          setupFiles: ["tests/integration/setup.ts"],
          // une seule base pour tous les fichiers : la remplir une fois, la lire de partout
          fileParallelism: false,
          testTimeout: 20_000,
        },
      },
    ],
  },
});
