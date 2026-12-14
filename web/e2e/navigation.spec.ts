// Langue de l'adresse (proxy.ts), changement de langue et menu principal.
import { expect, test } from "@playwright/test";

test.describe("redirection des adresses sans langue", () => {
  const cases: [string, Record<string, string>, string][] = [
    ["/", {}, "/fr"],
    ["/", { "accept-language": "en-GB,en;q=0.9" }, "/en"],
    ["/classement", { "accept-language": "pl-PL,pl;q=0.9,en;q=0.5" }, "/pl/classement"],
    ["/matches", { "accept-language": "de-DE" }, "/fr/matches"],
    ["/meta", { "accept-language": "en", cookie: "lang=pl" }, "/pl/meta"],
  ];
  for (const [path, headers, to] of cases) {
    test(`${path} ${JSON.stringify(headers)} -> ${to}`, async ({ request }) => {
      const res = await request.get(path, { headers, maxRedirects: 0 });
      expect(res.status()).toBe(307);
      expect(new URL(res.headers()["location"], "http://x").pathname).toBe(to);
    });
  }

  test("ancienne recherche sur « / » : vers le classement (next.config.ts), puis le profil", async ({ request, page }) => {
    const res = await request.get("/?q=Wapzi", { maxRedirects: 0 });
    expect(res.status()).toBe(307);
    expect(res.headers()["location"]).toMatch(/\/classement\?q=Wapzi$/);
    await page.goto("/?q=Wapzi");
    await expect(page).toHaveURL(/\/fr\/player\/\d+$/);
  });
});

test("la langue choisie est retenue pour les liens sans langue", async ({ page }) => {
  await page.goto("/pl/records");
  await page.goto("/matches");
  await expect(page).toHaveURL(/\/pl\/matches$/);
  await expect(page.locator("html")).toHaveAttribute("lang", "pl");
});

test("changer de langue garde la page et ses paramètres", async ({ page }) => {
  await page.goto("/fr/matches?kind=ranked");
  await page.waitForLoadState("networkidle"); // le menu ne s'ouvre qu'une fois la page hydratée
  await page.getByRole("button", { name: "Langue : Français" }).click();
  await page.getByRole("link", { name: "English" }).click();
  await expect(page).toHaveURL(/\/en\/matches\?kind=ranked$/);
  await expect(page).toHaveTitle("Matches · Pet Soccer Online");
  await page.getByRole("button", { name: "Language : English" }).click();
  await page.getByRole("link", { name: "Polski" }).click();
  await expect(page).toHaveURL(/\/pl\/matches\?kind=ranked$/);
});

test("menu principal : chaque page, la page en cours marquée", async ({ page }) => {
  await page.goto("/fr");
  const nav = page.getByRole("navigation", { name: "Navigation principale" });
  for (const [label, path] of [["Classement", "/fr/classement"], ["En direct", "/fr/direct"], ["Matchs", "/fr/matches"]]) {
    await nav.getByRole("link", { name: label, exact: true }).click();
    await expect(page).toHaveURL(new RegExp(`${path}$`));
    await expect(nav.getByRole("link", { name: label, exact: true })).toHaveAttribute("aria-current", "page");
  }
  // 3.0 : ligues et tournois rangés dans le menu « Compétitions », qui prend le nom de la page en cours
  await nav.getByRole("button", { name: "Compétitions" }).click();
  await nav.getByRole("link", { name: /^Ligues/ }).click();
  await expect(page).toHaveURL(/\/fr\/ligues$/);
  await nav.getByRole("button", { name: "Ligues" }).click();
  await expect(nav.getByRole("link", { name: /^Ligues/ })).toHaveAttribute("aria-current", "page");
  await nav.getByRole("link", { name: /^Tournois/ }).click();
  await expect(page).toHaveURL(/\/fr\/tournois$/);
  await expect(nav.getByRole("button", { name: "Tournois" })).toBeVisible();
  await nav.getByRole("button", { name: "Stats" }).click();
  await nav.getByRole("link", { name: /^Records/ }).click();
  await expect(page).toHaveURL(/\/fr\/records$/);
});
