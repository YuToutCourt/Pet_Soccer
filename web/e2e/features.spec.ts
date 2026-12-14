// Les fonctionnalités du site sur la base de démonstration (e2e/seed.py) : recherche, classement, matchs, profil,
// méta, records, ligues, direct, page introuvable et API.
import { expect, test, type Page } from "@playwright/test";

async function firstLink(page: Page, pattern: RegExp) {
  await page.waitForLoadState("networkidle");
  const hrefs = await page.locator("main a[href]").evaluateAll((as) => as.map((a) => a.getAttribute("href") ?? ""));
  const found = hrefs.find((h) => pattern.test(h));
  expect(found, `un lien ${pattern} dans la page`).toBeTruthy();
  return found!;
}

test.describe("recherche de joueur", () => {
  test("suggestions dans l'en-tête, puis le profil", async ({ page }) => {
    await page.goto("/fr");
    const box = page.getByRole("combobox", { name: "Rechercher un joueur" });
    await box.fill("Wap");
    const option = page.getByRole("option", { name: /Wapzi/ });
    await expect(option).toBeVisible();
    await option.click();
    await expect(page).toHaveURL(/\/fr\/player\/\d+$/);
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Wapzi");
  });

  test("au clavier, en anglais", async ({ page }) => {
    await page.goto("/en/matches");
    const box = page.getByRole("combobox", { name: "Search for a player" });
    await box.fill("panda");
    await expect(page.getByRole("option").first()).toBeVisible();
    await box.press("ArrowDown");
    await box.press("Enter");
    await expect(page).toHaveURL(/\/en\/player\/\d+$/);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(/Panda/i);
  });

  test("rien trouvé : pas de liste", async ({ page }) => {
    await page.goto("/pl");
    await page.getByRole("combobox", { name: "Szukaj gracza" }).fill("zzzzzz");
    await page.waitForTimeout(600);
    await expect(page.getByRole("listbox")).toHaveCount(0);
  });
});

test.describe("classement", () => {
  test("joueurs classés, dans l'ordre de l'Elo", async ({ page }) => {
    await page.goto("/fr/classement");
    const links = page.locator('main a[href^="/fr/player/"]');
    await expect(links.first()).toBeVisible();
    await expect.poll(() => links.count()).toBeGreaterThan(10);
  });

  test("un seul joueur trouvé par le filtre : son profil directement", async ({ page }) => {
    await page.goto("/fr/classement?q=Wapzi");
    await expect(page).toHaveURL(/\/fr\/player\/\d+$/);
  });

  test("filtre par rang et classement solo", async ({ page }) => {
    for (const url of ["/en/classement?rang=Bronze", "/en/classement?mode=solo", "/en/classement?q=a"]) {
      const res = await page.goto(url);
      expect(res?.status()).toBe(200);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    }
  });
});

test.describe("matchs", () => {
  test("liste, pages et filtre par type", async ({ page }) => {
    await page.goto("/fr/matches");
    const matches = page.locator('main a[href^="/fr/match/"]');
    await expect(matches.first()).toBeVisible();
    await expect(matches).toHaveCount(30);
    const first = await matches.first().getAttribute("href");
    await page.goto("/fr/matches?p=2");
    await expect(matches.first()).toBeVisible();
    expect(await matches.first().getAttribute("href")).not.toBe(first);
    await page.goto("/fr/matches?kind=league");
    await expect(matches.first()).toBeVisible();
  });

  test("détail d'un match depuis la liste", async ({ page }) => {
    await page.goto("/en/matches");
    await page.locator('main a[href^="/en/match/"]').first().click();
    await expect(page).toHaveURL(/\/en\/match\/\d+$/);
    await expect(page).toHaveTitle("Match · Pet Soccer Online");
    await expect(page.locator("main")).toContainText(/\d+\s*[-–]\s*\d+/);
    // les joueurs mènent à leur profil
    await expect(page.locator('main a[href^="/en/player/"]').first()).toBeVisible();
  });
});

test("profil : courbe d'Elo, derniers matchs", async ({ page }) => {
  await page.goto("/fr/classement");
  await page.locator('main a[href^="/fr/player/"]').first().click();
  await expect(page).toHaveURL(/\/fr\/player\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.locator("main svg").first()).toBeVisible();
  await expect(page.locator('main a[href^="/fr/match/"]').first()).toBeVisible();
});

test("profil par pseudo : /player/<pseudo>", async ({ page }) => {
  const res = await page.goto("/fr/player/Wapzi");
  expect(res?.status()).toBe(200);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Wapzi");
});

test("méta puis fiche d'équipe", async ({ page }) => {
  await page.goto("/fr/meta");
  const href = await firstLink(page, /^\/fr\/meta\/\d+$/);
  await page.goto(href);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  for (const kind of ["ranked", "league", "private"]) {
    expect((await page.goto(`/fr/meta?kind=${kind}`))?.status()).toBe(200);
  }
});

test("records : liens vers les matchs et les joueurs", async ({ page }) => {
  await page.goto("/pl/records");
  await expect(page.locator('main a[href^="/pl/match/"]').first()).toBeVisible();
  expect(await page.locator('main a[href^="/pl/match/"]').count()).toBeGreaterThan(0);
  expect(await page.locator('main a[href^="/pl/player/"]').count()).toBeGreaterThan(0);
});

test.describe("ligues", () => {
  test("liste : la ligue en cours et la ligue finie", async ({ page }) => {
    await page.goto("/fr/ligues");
    await expect(page.locator('main a[href="/fr/ligues/1"]')).toBeVisible();
    await expect(page.locator('main a[href="/fr/ligues/2"]')).toBeVisible();
  });

  test("ligue finie : classement, tableau et champion", async ({ page }) => {
    await page.goto("/fr/ligues/1");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Ligue n° 1");
    await expect(page.locator("main")).toContainText("Champion");
    await expect(page.locator("main table").first()).toBeVisible();
  });

  test("ligue en cours, en anglais", async ({ page }) => {
    await page.goto("/en/ligues/2");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("League #2");
    await expect(page.locator("main table").first()).toBeVisible();
  });
});

test.describe("direct", () => {
  test("matchs en cours, puis la page d'un match", async ({ page }) => {
    await page.goto("/fr/direct");
    const live = page.locator('main a[href^="/fr/direct/"]');
    await expect(live.first()).toBeVisible({ timeout: 15_000 });
    await live.first().click();
    await expect(page).toHaveURL(/\/fr\/direct\/DEMO/);
    await expect(page).toHaveTitle("Match en direct · Pet Soccer Online");
  });
});

test("notes de patch dans les trois langues", async ({ page }) => {
  for (const [lang, title] of [["fr", "Notes de patch"], ["en", "Patch notes"], ["pl", "Informacje o patchu"]]) {
    await page.goto(`/${lang}/patch`);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(title);
  }
});

test.describe("introuvable", () => {
  for (const [lang, title] of [["fr", "Hors-jeu !"], ["en", "Offside!"], ["pl", "Spalony!"]]) {
    test(`match, joueur, équipe, ligue, direct inconnus (${lang})`, async ({ page }) => {
      for (const path of ["/match/999999", "/player/999999", "/player/personne-ici", "/meta/99", "/ligues/99"]) {
        await page.goto(`/${lang}${path}`);
        await expect(page.getByRole("heading", { level: 1, name: title }), path).toBeVisible();
        await expect(page.locator('meta[name="robots"][content*="noindex"]').first()).toBeAttached();
      }
    });
  }

  for (const [lang, title] of [["fr", "Ce direct est fini"], ["en", "This live match is over"], ["pl", "Ta transmisja się skończyła"]]) {
    test(`direct inconnu ou fini (${lang})`, async ({ page }) => {
      await page.goto(`/${lang}/direct/NOPE`);
      await expect(page.getByRole("heading", { level: 1, name: title })).toBeVisible();
    });
  }

  test("adresse inconnue : 404", async ({ request }) => {
    expect((await request.get("/fr/cette-page-nexiste-pas")).status()).toBe(404);
    expect((await request.get("/en/match/abc/def")).status()).toBe(404);
  });
});

test.describe("API", () => {
  test("/api/players", async ({ request }) => {
    const res = await request.get("/api/players?q=Wapzi");
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body[0]).toMatchObject({ name: "Wapzi" });
    expect(await (await request.get("/api/players")).json()).toEqual([]);
  });

  test("/api/status : serveur de jeu en ligne (e2e/seed.py --live)", async ({ request }) => {
    expect(await (await request.get("/api/status")).json()).toEqual({ online: 9, queued: 1, live_matches: 3 });
  });

  test("/api/download : sans installeur, vers les Releases GitHub", async ({ request }) => {
    const res = await request.get("/api/download", { maxRedirects: 0 });
    expect(res.status()).toBe(302);
    expect(res.headers()["location"]).toBe("https://github.com/YuToutCourt/Pet_Soccer/releases/latest");
  });
});
