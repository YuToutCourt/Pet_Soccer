// proxy.ts : la langue dans l'adresse. Sans langue, redirection vers le cookie, puis Accept-Language, puis le français.
import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";
import { config, proxy } from "@/proxy";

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
  ])("%s %j -> %s", (path, headers, to) => {
    expect(redirectOf(proxy(request(path, headers)))).toBe(to);
  });
});

describe("adresse avec langue", () => {
  it("laisse passer et retient la langue dans un cookie d'un an", () => {
    const res = proxy(request("/en/classement"));
    expect(res.headers.get("location")).toBeNull();
    expect(res.headers.get("x-middleware-next")).toBe("1");
    const cookie = res.cookies.get("lang");
    expect(cookie).toMatchObject({ value: "en", path: "/", maxAge: 31536000, sameSite: "lax" });
  });

  it("cookie déjà bon : pas réécrit", () => {
    const res = proxy(request("/pl", { cookie: "lang=pl" }));
    expect(res.cookies.get("lang")).toBeUndefined();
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
