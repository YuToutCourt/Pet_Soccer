// proxy.ts : la langue dans l'adresse. Sans langue, redirection vers le cookie, puis Accept-Language, puis le français.
// Une page de joueur, de match... absente de la base : réécrite vers la page introuvable (404), lib/exists.ts simulé.
import { NextRequest } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const pageExists = vi.hoisted(() => vi.fn<(segments: string[]) => Promise<boolean>>());
vi.mock("@/lib/exists", () => ({ pageExists }));

import { config, proxy } from "@/proxy";

const HTML = { accept: "text/html,application/xhtml+xml,*/*;q=0.8" };

beforeEach(() => {
  pageExists.mockReset();
  pageExists.mockResolvedValue(true);
});

function request(path: string, headers: Record<string, string> = {}) {
  return new NextRequest(new URL(path, "http://site.test"), { headers });
}

function redirectOf(res: Response) {
  expect(res.status).toBeGreaterThanOrEqual(300);
  expect(res.status).toBeLessThan(400);
  return new URL(res.headers.get("location")!).pathname + new URL(res.headers.get("location")!).search;
}

describe("redirection des adresses sans langue", () => {
  it.each([
    ["/", {}, "/fr"],
    ["/classement", {}, "/fr/classement"],
    ["/match/12?x=1", {}, "/fr/match/12?x=1"],
    ["/", { "accept-language": "en-US,en;q=0.9" }, "/en"],
    ["/meta", { "accept-language": "de-DE,pl;q=0.8,en;q=0.5" }, "/pl/meta"],
    ["/", { "accept-language": "pl;q=0, en;q=0.3" }, "/en"],
    ["/", { "accept-language": "de, it" }, "/fr"],
    ["/", { "accept-language": "en", cookie: "lang=pl" }, "/pl"],
    ["/records", { cookie: "lang=xx", "accept-language": "en" }, "/en/records"],
  ])("%s %j -> %s", async (path, headers, to) => {
    expect(redirectOf(await proxy(request(path, headers)))).toBe(to);
    expect(pageExists).not.toHaveBeenCalled();
  });
});

describe("adresse avec langue", () => {
  it("laisse passer et retient la langue dans un cookie d'un an", async () => {
    const res = await proxy(request("/en/classement"));
    expect(res.headers.get("location")).toBeNull();
    expect(res.headers.get("x-middleware-next")).toBe("1");
    const cookie = res.cookies.get("lang");
    expect(cookie).toMatchObject({ value: "en", path: "/", maxAge: 31536000, sameSite: "lax" });
  });

  it("cookie déjà bon : pas réécrit", async () => {
    const res = await proxy(request("/pl", { cookie: "lang=pl" }));
    expect(res.cookies.get("lang")).toBeUndefined();
  });
});

describe("page introuvable : 404 avant que la page commence", () => {
  it("page absente demandée par un navigateur : réécrite vers /<langue>/introuvable, adresse et cookie gardés", async () => {
    pageExists.mockResolvedValue(false);
    const res = await proxy(request("/en/player/999999", HTML));
    expect(pageExists).toHaveBeenCalledWith(["player", "999999"]);
    expect(new URL(res.headers.get("x-middleware-rewrite")!).pathname).toBe("/en/introuvable");
    expect(res.headers.get("location")).toBeNull();
    expect(res.cookies.get("lang")?.value).toBe("en");
  });

  it("page qui existe : laissée passer", async () => {
    const res = await proxy(request("/fr/match/12", HTML));
    expect(pageExists).toHaveBeenCalledWith(["match", "12"]);
    expect(res.headers.get("x-middleware-rewrite")).toBeNull();
    expect(res.headers.get("x-middleware-next")).toBe("1");
  });

  it("navigation dans le site ou préchargement (pas de text/html) : pas de requête à la base", async () => {
    pageExists.mockResolvedValue(false);
    const res = await proxy(request("/fr/player/999999", { accept: "*/*", rsc: "1" }));
    expect(pageExists).not.toHaveBeenCalled();
    expect(res.headers.get("x-middleware-rewrite")).toBeNull();
  });

  it("autre méthode que GET : pas vérifiée", async () => {
    pageExists.mockResolvedValue(false);
    const res = await proxy(new NextRequest(new URL("/fr/player/999999", "http://site.test"), { method: "HEAD", headers: HTML }));
    expect(pageExists).not.toHaveBeenCalled();
    expect(res.headers.get("x-middleware-rewrite")).toBeNull();
  });

  it("base injoignable : la page décide, comme avant", async () => {
    pageExists.mockRejectedValue(new Error("connexion refusée"));
    const res = await proxy(request("/pl/ligues/4", HTML));
    expect(res.headers.get("x-middleware-rewrite")).toBeNull();
    expect(res.headers.get("x-middleware-next")).toBe("1");
  });
});

describe("matcher : ni l'API, ni les fichiers, ni _next", () => {
  const re = new RegExp(`^${config.matcher[0]}$`);
  it.each([
    ["/", true], ["/classement", true], ["/fr/match/3", true], ["/api/players", false], ["/_next/static/x.js", false],
    ["/img/logo.png", false], ["/robots.txt", false], ["/icon.png", false],
  ])("%s : %s", (path, matched) => {
    expect(re.test(path)).toBe(matched);
  });
});
