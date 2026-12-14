// lib/download.ts (installeur servi par le site, compteur de clics) et lib/release.ts (dernière Release GitHub).
// Les deux lisent leur configuration au chargement : chaque test recharge les modules avec un dossier temporaire
// et un faux fetch (aucun appel réseau).
import { promises as fs } from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let dir: string;

beforeEach(async () => {
  dir = await fs.mkdtemp(path.join(os.tmpdir(), "pet-soccer-web-"));
  vi.stubEnv("DOWNLOAD_DIR", path.join(dir, "downloads"));
  vi.stubEnv("DATA_DIR", path.join(dir, "data"));
  vi.resetModules();
  vi.spyOn(console, "log").mockImplementation(() => {});
});

afterEach(async () => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  await fs.rm(dir, { recursive: true, force: true });
});

async function putSetup(bytes = 1234) {
  await fs.mkdir(path.join(dir, "downloads"), { recursive: true });
  await fs.writeFile(path.join(dir, "downloads", "PetSoccerOnline-Setup.exe"), Buffer.alloc(bytes));
}

/** Lignes du journal des téléchargements, une fois qu'il y en a n (les écritures se font en tâche de fond). */
async function logLines(n: number): Promise<Record<string, string>[]> {
  let lines: string[] = [];
  await vi.waitFor(async () => {
    lines = (await fs.readFile(path.join(dir, "data", "downloads.log"), "utf8").catch(() => "")).trim().split("\n").filter(Boolean);
    expect(lines).toHaveLength(n);
  }, { timeout: 5000, interval: 25 });
  return lines.map((l) => JSON.parse(l));
}

describe("installeur et compteur", () => {
  it("pas d'exe : null", async () => {
    const { getSetup } = await import("@/lib/download");
    expect(await getSetup()).toBeNull();
  });

  it("exe en place : taille, date, compteur à 0", async () => {
    await putSetup(4321);
    const { getSetup, setupPath } = await import("@/lib/download");
    expect(setupPath()).toBe(path.join(dir, "downloads", "PetSoccerOnline-Setup.exe"));
    const s = await getSetup();
    expect(s).toMatchObject({ size: 4321, downloads: 0 });
    expect(Math.abs(s!.updatedAt - Date.now() / 1000)).toBeLessThan(60);
  });

  it("un dossier à la place de l'exe ne compte pas", async () => {
    await fs.mkdir(path.join(dir, "downloads", "PetSoccerOnline-Setup.exe"), { recursive: true });
    const { getSetup } = await import("@/lib/download");
    expect(await getSetup()).toBeNull();
  });

  it("clics simultanés : aucun perdu, une ligne de journal par clic", async () => {
    await putSetup();
    const { countDownload, getSetup } = await import("@/lib/download");
    for (let i = 0; i < 20; i++) countDownload({ ip: `10.0.0.${i}`, ua: "test", lang: "fr", referer: "" });
    // écritures en tâche de fond : on attend qu'elles soient toutes faites (une machine de CI peut être lente)
    await vi.waitFor(async () => expect((await getSetup())!.downloads).toBe(20), { timeout: 5000, interval: 50 });
    const log = await logLines(20);
    expect(log[0]).toMatchObject({ ip: "10.0.0.0", ua: "test", lang: "fr" });
  });

  it("compteur illisible : repart de 0", async () => {
    await putSetup();
    await fs.mkdir(path.join(dir, "data"), { recursive: true });
    await fs.writeFile(path.join(dir, "data", "downloads.json"), "pas du json");
    const { getSetup } = await import("@/lib/download");
    expect((await getSetup())!.downloads).toBe(0);
  });
});

function gh(body: object, ok = true) {
  return vi.fn(async () => ({ ok, json: async () => body }) as Response);
}

const RELEASE = {
  tag_name: "v2.10", name: "Version 2.10", html_url: "https://github.com/YuToutCourt/Pet_Soccer/releases/tag/v2.10",
  published_at: "2026-12-01T12:00:00Z",
  assets: [
    { name: "PetSoccerMod-update.zip", size: 5_000_000, download_count: 900, browser_download_url: "https://x/update.zip" },
    { name: "PetSoccerMod.zip", size: 80_000_000, download_count: 40, browser_download_url: "https://x/mod.zip" },
  ],
};

describe("dernière version (GitHub)", () => {
  it("le zip du mod, et tous les téléchargements", async () => {
    vi.stubGlobal("fetch", gh(RELEASE));
    const { getRelease } = await import("@/lib/release");
    expect(await getRelease()).toEqual({
      tag: "v2.10", name: "Version 2.10", downloadUrl: "https://x/mod.zip", pageUrl: RELEASE.html_url,
      publishedAt: Date.UTC(2026, 11, 1, 12) / 1000, size: 80_000_000, downloads: 940,
    });
  });

  it("l'installeur d'abord : seuls ses téléchargements comptent", async () => {
    const setup = { name: "PetSoccerOnline-Setup.exe", size: 90_000_000, download_count: 12, browser_download_url: "https://x/setup.exe" };
    vi.stubGlobal("fetch", gh({ ...RELEASE, assets: [...RELEASE.assets, setup] }));
    const { getRelease } = await import("@/lib/release");
    expect(await getRelease()).toMatchObject({ downloadUrl: "https://x/setup.exe", size: 90_000_000, downloads: 12 });
  });

  it("gardée en mémoire : un seul appel à GitHub", async () => {
    const fetch = gh(RELEASE);
    vi.stubGlobal("fetch", fetch);
    const { getRelease } = await import("@/lib/release");
    await getRelease();
    await getRelease();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fetch.mock.calls[0]).toEqual([
      "https://api.github.com/repos/YuToutCourt/Pet_Soccer/releases/latest",
      expect.objectContaining({ headers: expect.objectContaining({ "User-Agent": "pet-soccer-web" }) }),
    ]);
  });

  it.each([
    ["réponse en erreur", gh({}, false)],
    ["GitHub injoignable", vi.fn(async () => Promise.reject(new Error("réseau")))],
  ])("%s : lien vers la page des releases", async (_, fetch) => {
    vi.stubGlobal("fetch", fetch);
    const { getRelease, RELEASES_URL } = await import("@/lib/release");
    expect(await getRelease()).toEqual({
      tag: "", name: "", downloadUrl: RELEASES_URL, pageUrl: RELEASES_URL, publishedAt: null, size: null, downloads: null,
    });
  });

  it("exe servi par le site : le bouton passe par /api/download", async () => {
    await putSetup(2_500_000);
    vi.stubGlobal("fetch", gh(RELEASE));
    const { getRelease } = await import("@/lib/release");
    expect(await getRelease()).toMatchObject({ tag: "v2.10", downloadUrl: "/api/download", size: 2_500_000, downloads: 0 });
  });

  it("tailles", async () => {
    const { fmtSize } = await import("@/lib/release");
    expect(fmtSize(80_000_000, "fr")).toBe("80 Mo");
    expect(fmtSize(80_000_000, "en")).toBe("80 MB");
    expect(fmtSize(512_000, "pl")).toBe("512 KB");
    expect(fmtSize(null, "fr")).toBe("");
    expect(fmtSize(0, "fr")).toBe("");
  });
});

describe("route /api/download", () => {
  it("sans exe : vers les Releases GitHub, sans compter", async () => {
    const { GET, HEAD } = await import("@/app/api/download/route");
    const res = await GET(new Request("http://site/api/download"));
    expect(res.status).toBe(302);
    expect(res.headers.get("location")).toBe("https://github.com/YuToutCourt/Pet_Soccer/releases/latest");
    expect((await HEAD()).headers.get("location")).toBe(res.headers.get("location"));
  });

  it("avec exe : vers le fichier, et le clic est compté avec l'IP du reverse proxy", async () => {
    await putSetup();
    const { GET, HEAD } = await import("@/app/api/download/route");
    const res = await GET(new Request("http://site/api/download", {
      headers: { "x-forwarded-for": "203.0.113.7, 10.0.0.1", "accept-language": "pl-PL,pl;q=0.9", "user-agent": "Firefox" },
    }));
    expect(res.status).toBe(302);
    expect(res.headers.get("location")).toBe("/downloads/PetSoccerOnline-Setup.exe");
    expect(res.headers.get("cache-control")).toBe("no-store");
    expect((await HEAD()).headers.get("location")).toBe("/downloads/PetSoccerOnline-Setup.exe");
    const [line] = await logLines(1);
    expect(line).toMatchObject({ ip: "203.0.113.7", lang: "pl-PL", ua: "Firefox" });
    const { getSetup } = await import("@/lib/download");
    await vi.waitFor(async () => expect((await getSetup())!.downloads).toBe(1), { timeout: 5000, interval: 25 });
  });

  it("IP par X-Real-IP, sinon « ? »", async () => {
    await putSetup();
    const { GET } = await import("@/app/api/download/route");
    await GET(new Request("http://site/api/download", { headers: { "x-real-ip": "198.51.100.2" } }));
    await GET(new Request("http://site/api/download"));
    expect((await logLines(2)).map((l) => l.ip)).toEqual(["198.51.100.2", "?"]);
  });
});

describe("Linux : install.sh (3.0)", () => {
  // connection() n'a de sens que dans une requête servie par Next : ici, la route est appelée directement
  beforeEach(() => {
    vi.doMock("next/server", async (orig) => ({ ...(await orig<typeof import("next/server")>()), connection: async () => {} }));
  });
  afterEach(() => {
    vi.doUnmock("next/server");
  });

  it("adresses : le patcheur servi par le site, l'archive du jeu dans downloads/", async () => {
    const d = await import("@/lib/download");
    expect(d.LINUX_NAME).toBe("install.sh");
    expect(d.LINUX_FILE_URL).toBe("/install.sh");
    expect(d.GAME_FILE_URL).toBe(`/downloads/${d.GAME_NAME}`);
  });

  it("route /install.sh : le fichier de mods/installer, relu à chaque requête", async () => {
    vi.stubEnv("INSTALLER_DIR", dir);
    await fs.writeFile(path.join(dir, "install.sh"), "#!/usr/bin/env bash\necho v1\n");
    const { GET, HEAD } = await import("@/app/install.sh/route");
    let res = await GET();
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toBe("application/x-sh; charset=utf-8");
    expect(res.headers.get("content-disposition")).toBe('attachment; filename="install.sh"');
    expect(res.headers.get("cache-control")).toBe("no-store");
    expect(await res.text()).toBe("#!/usr/bin/env bash\necho v1\n");
    const head = await HEAD();
    expect(head.status).toBe(200);
    expect(head.headers.get("content-length")).toBe("28");
    // un git pull change le fichier : la route sert la nouvelle version sans rebuild
    await fs.writeFile(path.join(dir, "install.sh"), "echo v2\n");
    res = await GET();
    expect(await res.text()).toBe("echo v2\n");
  });

  it("route /install.sh : 404 lisible sans dossier monté", async () => {
    vi.stubEnv("INSTALLER_DIR", path.join(dir, "absent"));
    const { GET, HEAD } = await import("@/app/install.sh/route");
    const res = await GET();
    expect(res.status).toBe(404);
    expect(await res.text()).toContain("install.sh n'est pas disponible");
    expect((await HEAD()).status).toBe(404);
  });

  it("le dépôt contient bien le install.sh servi en production", async () => {
    vi.stubEnv("INSTALLER_DIR", path.join(import.meta.dirname, "..", "..", "..", "mods", "installer"));
    const { GET } = await import("@/app/install.sh/route");
    const res = await GET();
    expect(res.status).toBe(200);
    expect(await res.text()).toMatch(/^#!\/usr\/bin\/env bash\n/);
  });
});
