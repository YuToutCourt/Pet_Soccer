// Chaque page du site dans les trois langues : réponse, titre traduit, langue du document, pas d'erreur JavaScript.
import { expect, test } from "@playwright/test";

const LANGS = ["fr", "en", "pl"] as const;
type Lang = (typeof LANGS)[number];

// titre de l'onglet (metadata) de chaque page, suivi de « · Pet Soccer Online » ; null : le titre complet de l'accueil
const HOME: Record<Lang, string> = {
  fr: "Pet Soccer Online : le mod multijoueur en ligne de Pet Soccer",
  en: "Pet Soccer Online: the online multiplayer mod for Pet Soccer",
  pl: "Pet Soccer Online: mod do gry wieloosobowej online w Pet Soccer",
};
const PAGES: { path: string; title: Record<Lang, string | null> }[] = [
  { path: "", title: { fr: null, en: null, pl: null } },
  { path: "/classement", title: { fr: "Classement Elo", en: "Elo ladder", pl: "Ranking Elo" } },
  { path: "/classement?mode=solo", title: { fr: "Classement Elo", en: "Elo ladder", pl: "Ranking Elo" } },
  { path: "/matches", title: { fr: "Matchs", en: "Matches", pl: "Mecze" } },
  { path: "/match/1", title: { fr: "Match #1", en: "Match #1", pl: "Mecz #1" } },
  { path: "/player/1", title: { fr: "Wapzi · Profil", en: "Wapzi · Profile", pl: "Wapzi · Profil" } },
  { path: "/meta", title: { fr: "Méta", en: "Meta", pl: "Meta" } },
  { path: "/meta/3", title: { fr: "Dynamo Tiranosaurus", en: "Dynamo Tiranosaurus", pl: "Dynamo Tiranosaurus" } },
  { path: "/records", title: { fr: "Records", en: "Records", pl: "Rekordy" } },
  { path: "/ligues", title: { fr: "Ligues", en: "Leagues", pl: "Ligi" } },
  { path: "/ligues/1", title: { fr: "Ligue n° 1", en: "League #1", pl: "Liga nr 1" } },
  { path: "/tournois", title: { fr: "Tournois", en: "Tournaments", pl: "Turnieje" } },
  { path: "/meta/14", title: { fr: "Pingu Saint-Germain", en: "Pingu Saint-Germain", pl: "Pingu Saint-Germain" } },
  { path: "/direct", title: { fr: "En direct", en: "Live", pl: "Na żywo" } },
  { path: "/patch", title: { fr: "Notes de patch", en: "Patch notes", pl: "Informacje o patchu" } },
];

for (const lang of LANGS) {
  test.describe(`/${lang}`, () => {
    for (const { path, title } of PAGES) {
      test(`${path || "/"}`, async ({ page }) => {
        const errors: string[] = [];
        page.on("pageerror", (e) => errors.push(e.message));
        const res = await page.goto(`/${lang}${path}`);
        expect(res?.status()).toBe(200);
        await expect(page).toHaveTitle(title[lang] ? `${title[lang]} · Pet Soccer Online` : HOME[lang]);
        await expect(page.locator("html")).toHaveAttribute("lang", lang);
        await expect(page.locator('meta[property="og:locale"]')).toHaveAttribute("content", { fr: "fr_FR", en: "en_GB", pl: "pl_PL" }[lang]);
        await expect(page.locator("main")).toBeVisible();
        // ni la page « introuvable » (titre h1), ni l'écran d'erreur de Next
        await expect(page.getByRole("heading", { level: 1, name: /^(Hors-jeu|Offside|Spalony)/ })).toHaveCount(0);
        await expect(page.getByText("Application error")).toHaveCount(0);
        await page.waitForLoadState("networkidle");
        expect(errors).toEqual([]);
      });
    }
  });
}
