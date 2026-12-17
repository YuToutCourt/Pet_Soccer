// lib/exists.ts : ce que proxy.ts demande avant une page de joueur, de match, de ligue... (404 si absente), sur la
// base de test remplie par tests/fixtures/fill_db.py.
import { describe, expect, it } from "vitest";
import { pageExists } from "@/lib/exists";
import { fx, noDb } from "./fixture";

describe("sans base : adresses mal formées ou pages à ne pas vérifier", () => {
  it.each([
    [[], true], [["classement"], true], [["records"], true], [["player"], true], [["match"], true],
    [["player", "1", "x", "y"], true], // Next répond déjà 404
    [["match", "abc"], false], [["match", "0"], false], [["match", "-3"], false], [["match", "99999999999"], false],
    [["ligues", "x"], false], [["tournois", "1e3"], false], [["h2h", "1", "deux"], false],
    [["meta", "7"], true], [["meta", "99"], false], [["meta", "abc"], false], [["meta"], true],
    [["player", "%E0%A4%A"], false], // encodage cassé
  ] as [string[], boolean][])("%j -> %s", async (segments, expected) => {
    expect(await pageExists(segments)).toBe(expected);
  });
});

describe.skipIf(noDb)("avec la base de test", () => {
  it("joueur : par numéro et par ancien lien /player/<pseudo>", async () => {
    expect(await pageExists(["player", String(fx.players.yu.id)])).toBe(true);
    expect(await pageExists(["player", "999999"])).toBe(false);
    expect(await pageExists(["player", "Bob_%25"])).toBe(true);
    expect(await pageExists(["player", "personne-ici"])).toBe(false);
  });

  it("match", async () => {
    expect(await pageExists(["match", String(fx.matches.first)])).toBe(true);
    expect(await pageExists(["match", "999999"])).toBe(false);
  });

  it("ligue : lancée oui, encore en inscription (pas de ligue) ou inconnue non", async () => {
    expect(await pageExists(["ligues", "1"])).toBe(true);
    expect(await pageExists(["ligues", "2"])).toBe(true);
    expect(await pageExists(["ligues", "3"])).toBe(false);
    expect(await pageExists(["ligues", "99"])).toBe(false);
  });

  it("face-à-face : les deux joueurs doivent exister ; le même joueur deux fois renvoie au profil", async () => {
    const { yu, bob } = fx.players;
    expect(await pageExists(["h2h", String(yu.id), String(bob.id)])).toBe(true);
    expect(await pageExists(["h2h", String(yu.id), "999999"])).toBe(false);
    expect(await pageExists(["h2h", String(yu.id), String(yu.id)])).toBe(true);
    expect(await pageExists(["h2h", String(yu.id)])).toBe(true);
  });
});
