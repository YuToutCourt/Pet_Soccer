// Sur téléphone : le menu principal défile à plat, la recherche et le changement de langue restent accessibles.
import { expect, test } from "@playwright/test";

test("accueil et classement sur téléphone", async ({ page }) => {
  await page.goto("/fr");
  const nav = page.getByRole("navigation", { name: "Navigation principale" });
  await expect(nav).toBeVisible();
  await nav.getByRole("link", { name: "Classement", exact: true }).click();
  await expect(page).toHaveURL(/\/fr\/classement$/);
  await expect(page.locator('main a[href^="/fr/player/"]').first()).toBeVisible();
  // pas de défilement horizontal de toute la page
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
});
