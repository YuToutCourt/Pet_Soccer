import { describe, expect, it } from "vitest";
import { count, DEFAULT_LANG, dict, href, INTL, isLang, LANG_NAMES, LANGS, num, OG_LOCALE, plural, stripLang } from "@/lib/i18n";

describe("langues", () => {
  it("trois langues, le français par défaut", () => {
    expect(LANGS).toEqual(["fr", "en", "pl"]);
    expect(DEFAULT_LANG).toBe("fr");
    for (const l of LANGS) {
      expect(LANG_NAMES[l]).toBeTruthy();
      expect(INTL[l]).toMatch(/^[a-z]{2}-[A-Z]{2}$/);
      expect(OG_LOCALE[l]).toBe(INTL[l].replace("-", "_"));
    }
  });

  it.each([
    ["fr", true], ["en", true], ["pl", true], ["de", false], ["FR", false], ["", false], [null, false], [3, false],
  ])("isLang(%j) = %s", (v, ok) => {
    expect(isLang(v)).toBe(ok);
  });
});

describe("adresses", () => {
  it("href ajoute la langue", () => {
    expect(href("en", "/classement")).toBe("/en/classement");
    expect(href("pl", "meta/3")).toBe("/pl/meta/3");
    expect(href("fr", "/")).toBe("/fr");
    expect(href("fr", "")).toBe("/fr");
  });

  it.each([
    ["/pl/meta/3", "/meta/3"], ["/en", "/"], ["/fr/", "/"], ["/classement", "/classement"], ["/frites", "/frites"],
    ["/english/x", "/english/x"],
  ])("stripLang(%s) = %s", (path, out) => {
    expect(stripLang(path)).toBe(out);
  });

  it("href et stripLang sont réciproques", () => {
    for (const l of LANGS) for (const p of ["/", "/match/12", "/ligues/3"]) expect(stripLang(href(l, p))).toBe(p);
  });
});

describe("nombres et pluriels", () => {
  it("séparateur de milliers de chaque langue", () => {
    expect(num("en", 1234567)).toBe("1,234,567");
    expect(num("fr", 1234567).replace(/\s/g, " ")).toBe("1 234 567");
    expect(num("pl", 12345).replace(/\s/g, " ")).toBe("12 345");
    expect(num("fr", 2.5, 1)).toBe("2,5");
    expect(num("en", 2, 1)).toBe("2.0");
  });

  const MATCH = { one: "mecz", few: "mecze", many: "meczów", other: "meczu" };
  it.each([
    [1, "mecz"], [2, "mecze"], [4, "mecze"], [5, "meczów"], [12, "meczów"], [22, "mecze"], [25, "meczów"],
  ])("polonais : %i %s", (n, word) => {
    expect(plural("pl", n, MATCH)).toBe(word);
  });

  it("français et anglais", () => {
    const f = { one: "match", other: "matchs" };
    expect(count("fr", 0, f)).toBe("0 match");
    expect(count("fr", 1, f)).toBe("1 match");
    expect(count("fr", 2, f)).toBe("2 matchs");
    expect(count("en", 1, { one: "game", other: "games" })).toBe("1 game");
    expect(count("en", 0, { one: "game", other: "games" })).toBe("0 games");
    expect(plural("pl", 5, { one: "a", other: "b" })).toBe("b");
  });

  it("dict garde les trois langues", () => {
    const T = dict({ hi: "salut" }, { en: { hi: "hi" }, pl: { hi: "cześć" } });
    expect(Object.keys(T)).toEqual(["fr", "en", "pl"]);
    expect(T.pl.hi).toBe("cześć");
  });
});
