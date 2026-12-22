import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import {
  divisionLines, DIVISIONS, fmtAgo, fmtDate, fmtDay, fmtDelta, fmtName, footballerName, FOOTBALLERS, KIND_KEYS, KINDS,
  nextTier, parseKind, pct, RANK_NAMES, rankImg, rankName, rankOf, RANKS, ROLES, SCHEMES, score, SHOT_LABELS, SHOT_RESULTS, SUPERS,
  KEEPER_STAT_LABEL, KEEPER_STATS, team, TEAM_STAT_LABELS, TEAM_STATS, TEAMS, tierOf,
} from "@/lib/game";
import { LANGS } from "@/lib/i18n";

describe("équipes", () => {
  it("16 équipes (Pingouin et Éléphant depuis la 3.0), chacune avec stats, gardien, logo et 7 joueurs", () => {
    expect(Object.keys(TEAMS).map(Number)).toEqual([...Array(16).keys()]);
    for (let i = 0; i < 16; i++) {
      expect(KEEPER_STATS[i]).toBeGreaterThan(0);
      expect(TEAMS[i].logo).toMatch(/^T_Logo_\w+\.png$/);
      expect(TEAMS[i].color).toMatch(/^#[0-9A-F]{6}$/i);
      expect(TEAM_STATS[i]).toHaveLength(3);
      expect(FOOTBALLERS[i]).toHaveLength(7);
    }
  });

  it("équipe inconnue", () => {
    expect(team(7).name).toBe("Lyon Lions");
    expect(team(null).name).toBe("?");
    expect(team(undefined).emoji).toBe("❓");
    expect(team(42).name).toBe("#42");
  });

  it("nom des footballeurs : 0 = gardien", () => {
    expect(footballerName(7, 0)).toBe("Pupet");
    expect(footballerName(11, 6)).toBe("R4");
    expect(footballerName(7, 9)).toBe("?");
    expect(footballerName(null, 1)).toBe("?");
    expect(footballerName(3, undefined)).toBe("?");
  });
});

describe("vocabulaire dans les trois langues", () => {
  it.each([
    ["ROLES", ROLES], ["SCHEMES", SCHEMES], ["SUPERS", SUPERS], ["KINDS", KINDS], ["SHOT_LABELS", SHOT_LABELS],
    ["RANK_NAMES", RANK_NAMES], ["TEAM_STAT_LABELS", TEAM_STAT_LABELS],
  ] as const)("%s : mêmes clés partout", (_, table) => {
    const t = table as Record<string, object>;
    for (const l of LANGS) {
      expect(Object.keys(t[l]).sort()).toEqual(Object.keys(t.fr).sort());
      for (const v of Object.values(t[l])) expect(v).toBeTruthy();
    }
  });

  it("types de match et résultats de tir", () => {
    expect(Object.keys(KINDS.fr)).toEqual([...KIND_KEYS]);
    expect(Object.keys(SHOT_LABELS.en).sort()).toEqual(Object.keys(SHOT_RESULTS).sort());
    expect(Object.keys(SUPERS.fr)).toHaveLength(8);
    expect(RANKS.map((r) => r.name).sort()).toEqual(Object.keys(RANK_NAMES.fr).sort());
  });

  it.each([["ranked", "ranked"], ["league", "league"], ["private", "private"], ["cup", "cup"], ["solo", null], [3, null], [null, null]])(
    "parseKind(%j) = %j",
    (v, out) => {
      expect(parseKind(v)).toBe(out);
    },
  );
});

describe("rangs", () => {
  it("du plus haut au plus bas, à partir de 0", () => {
    const mins = RANKS.map((r) => r.min);
    expect([...mins].sort((a, b) => b - a)).toEqual(mins);
    expect(mins.at(-1)).toBe(0);
  });

  it.each([
    [0, "Bois"], [299, "Bois"], [300, "Bronze"], [899, "Argent"], [900, "Or"], [1799, "Diamant"], [1800, "Challenger"],
    [9999, "Challenger"], [-5, "Bois"],
  ])("rankOf(%i) = %s", (elo, name) => {
    expect(rankOf(elo).name).toBe(name);
  });

  it.each([
    [0, "Bois 3", 0, 100, "T_Rank_Bois_3.png"], [150, "Bois 2", 100, 200, "T_Rank_Bois_2.png"],
    [299, "Bois 1", 200, 300, "T_Rank_Bois_1.png"], [950, "Or 3", 900, 1000, "T_Rank_Or_3.png"],
    [1799, "Diamant 1", 1700, 1800, "T_Rank_Diamant_1.png"],
  ])("tierOf(%i) = %s", (elo, label, min, max, badge) => {
    const t = tierOf(elo, "fr");
    expect([t.label, t.min, t.max, t.badge]).toEqual([label, min, max, badge]);
    expect(t.division).toBeGreaterThanOrEqual(1);
    expect(t.division).toBeLessThanOrEqual(DIVISIONS);
  });

  it("Challenger : pas de division ni de palier suivant", () => {
    const t = tierOf(2500, "en");
    expect([t.label, t.division, t.max, t.badge]).toEqual(["Challenger", 0, Infinity, "T_Rank_Challenger.png"]);
    expect(nextTier(2500, "en")).toBeNull();
  });

  it("palier suivant et noms traduits", () => {
    expect(nextTier(950, "en")?.label).toBe("Gold 2");
    expect(nextTier(1790, "pl")?.label).toBe("Challenger");
    expect(tierOf(450, "pl").label).toBe("Brąz 2");
    expect(rankName(rankOf(1000), "en")).toBe("Gold");
  });

  it("badge dans la langue de la page : le français à la racine, les autres dans leur dossier", () => {
    expect(rankImg("T_Rank_Or_3.png", "fr")).toBe("/img/ranks/T_Rank_Or_3.png");
    expect(rankImg("T_Rank_Or_3.png", "en")).toBe("/img/ranks/en/T_Rank_Or_3.png");
    expect(rankImg("T_Rank_Challenger.png", "pl")).toBe("/img/ranks/pl/T_Rank_Challenger.png");
  });

  it("chaque badge existe dans chaque langue", () => {
    const pub = path.join(import.meta.dirname, "..", "..", "public");
    for (const lang of LANGS) {
      for (const elo of [0, 150, 299, 450, 950, 1350, 1750, 2500]) {
        const file = path.join(pub, rankImg(tierOf(elo, lang).badge, lang));
        expect(fs.existsSync(file), file).toBe(true);
      }
    }
  });

  it("traits de division : deux par rang sous Challenger", () => {
    const lines = divisionLines();
    expect(lines).toHaveLength((RANKS.length - 1) * (DIVISIONS - 1));
    expect(lines).toContain(100);
    expect(lines).toContain(1700);
    expect(lines).not.toContain(300);
  });
});

describe("formats", () => {
  it("pourcentages et score", () => {
    expect(pct(1, 3)).toBe(33);
    expect(pct(5, 0)).toBe(0);
    expect(pct(null, 4)).toBe(0);
    expect(score(2, 2, 4)).toBe(75);
    expect(score(0, 0, 0)).toBe(0);
  });

  it("dates à l'heure de Paris", () => {
    const ts = Date.UTC(2026, 6, 14, 20, 5) / 1000; // 22 h 05 à Paris (heure d'été)
    expect(fmtDate(ts, "fr")).toBe("14/07/2026 22:05");
    expect(fmtDate(ts, "en")).toBe("14/07/2026, 22:05");
    expect(fmtDate(null, "fr")).toBe("?");
    expect(fmtDay(ts, "fr")).toBe("14 juil.");
    expect(fmtDay(ts, "en")).toBe("14 Jul");
    expect(fmtDay(0, "pl")).toBe("?");
  });

  it.each([
    [10, "il y a 10 s", "10 s ago", "10 s temu"],
    [-3, "il y a 0 s", "0 s ago", "0 s temu"],
    [150, "il y a 2 min", "2 min ago", "2 min temu"],
    [7200, "il y a 2 h", "2 h ago", "2 godz. temu"],
    [86400, "il y a 1 j", "1 d ago", "1 dzień temu"],
    [5 * 86400, "il y a 5 j", "5 d ago", "5 dni temu"],
  ])("fmtAgo(%i s)", (d, fr, en, pl) => {
    const now = 1_000_000;
    expect([fmtAgo(now - d, now, "fr"), fmtAgo(now - d, now, "en"), fmtAgo(now - d, now, "pl")]).toEqual([fr, en, pl]);
  });

  it("fmtAgo sans date, fmtDelta, fmtName", () => {
    expect(fmtAgo(null, 5, "fr")).toBe("?");
    expect([fmtDelta(0), fmtDelta(null), fmtDelta(12), fmtDelta(-7)]).toEqual(["±0", "±0", "+12", "-7"]);
    expect(fmtName("yu", "a3f9")).toBe("yu#a3f9");
    expect(fmtName("Invité", null)).toBe("Invité");
  });
});

describe("accord avec le jeu", () => {
  it("TEAM_STATS et KEEPER_STATS = mods/data/Data/team_stats.scr (stats en vigueur)", async () => {
    const { readFileSync } = await import("node:fs");
    const path = await import("node:path");
    const src = readFileSync(path.join(import.meta.dirname, "..", "..", "..", "mods", "data", "Data", "team_stats.scr"), "latin1");
    const order = ["Bear", "Bull", "Chicken", "Dino", "Frog", "Giraffe", "Gorilla", "Lion", "Panther", "Shark", "Turtle", "Robo", "Panda", "Tiger", "Penguin", "Elephant"];
    const file: Record<string, number[]> = {};
    for (const m of src.matchAll(/^Team\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+)\)/gm)) file[m[1]] = [+m[2], +m[3], +m[4]];
    expect(Object.keys(file).sort()).toEqual([...order].sort());
    expect(order.map((a) => file[a])).toEqual(order.map((_, i) => TEAM_STATS[i]));
    const keepers: Record<string, number> = {};
    for (const m of src.matchAll(/^Keeper\("(\w+)",\s*(\d+)\)/gm)) keepers[m[1]] = +m[2];
    expect(order.map((a) => keepers[a])).toEqual(order.map((_, i) => KEEPER_STATS[i]));
  });

  it("libellé de la stat Gardien dans chaque langue", () => {
    expect(KEEPER_STAT_LABEL).toEqual({ fr: "Gardien", en: "Keeper", pl: "Bramkarz" });
  });
});
