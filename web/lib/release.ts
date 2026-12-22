// Dernière version du mod et APK Android, lues sur les Releases GitHub (gardées 1 h en mémoire).
import { getSetup, SETUP_URL } from "@/lib/download";
import type { Lang } from "@/lib/i18n";

export const REPO = "YuToutCourt/Pet_Soccer";
export const RELEASES_URL = `https://github.com/${REPO}/releases/latest`;

// Le jeu Android a son propre dépôt (privé) et sa propre numérotation (0.1.0.3, pas 3.5.2).
export const ANDROID_REPO = "PetSoccerOnline/game";
export const ANDROID_RELEASES_URL = `https://github.com/${ANDROID_REPO}/releases/latest`;
// Le bouton Android passe par ce site (app/api/apk/route.ts) : le dépôt étant privé, un asset n'est lisible qu'avec le jeton.
export const APK_DOWNLOAD_URL = "/api/apk";

/**
 * Jeton GitHub (variable GITHUB_TOKEN, jamais NEXT_PUBLIC_ : il ne sort pas du serveur). Sans lui, le dépôt du jeu
 * reste illisible et le bouton Android retombe sur le fichier déposé dans downloads/.
 * Accès par crochets : Next ne remplace que `process.env.NOM` par la valeur du build, or le Dockerfile n'a pas de jeton.
 */
export function githubToken(): string {
  const env = process.env as Record<string, string | undefined>;
  return env["GITHUB_TOKEN"] ?? "";
}

function githubHeaders(token = ""): Record<string, string> {
  return {
    Accept: "application/vnd.github+json",
    "User-Agent": "pet-soccer-web",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

export interface Release {
  tag: string;
  name: string;
  downloadUrl: string;
  pageUrl: string;
  publishedAt: number | null;
  size: number | null;
  downloads: number | null;
}

const FALLBACK: Release = {
  tag: "", name: "", downloadUrl: RELEASES_URL, pageUrl: RELEASES_URL, publishedAt: null, size: null, downloads: null,
};

interface GhAsset {
  name: string;
  id: number;
  size: number;
  download_count: number;
  browser_download_url: string;
}

/** APK Android : asset d'une Release de PetSoccerOnline/game (version à part de celle du mod, dépôt privé). */
export interface ApkRelease {
  tag: string;
  name: string; // nom du fichier, ex. furball-cup-0.1.0.3-debug.apk
  assetId: number; // pour /repos/…/releases/assets/<id> (app/api/apk/route.ts)
  pageUrl: string;
  size: number | null;
  publishedAt: number | null;
  downloads: number | null;
}

let cached: { at: number; value: Release } | null = null;
const TTL = 3600_000;

/** Version et notes : dernière Release GitHub. Le fichier : l'installeur servi par ce site s'il est en place. */
export async function getRelease(): Promise<Release> {
  const [gh, setup] = await Promise.all([getGithubRelease(), getSetup()]);
  if (!setup) return gh;
  return { ...gh, downloadUrl: SETUP_URL, size: setup.size, downloads: setup.downloads };
}

async function getGithubRelease(): Promise<Release> {
  if (cached && Date.now() - cached.at < TTL) return cached.value;
  let value = FALLBACK;
  try {
    const res = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`, {
      headers: githubHeaders(),
      signal: AbortSignal.timeout(4000),
    });
    if (res.ok) {
      const data = await res.json();
      const assets: GhAsset[] = data.assets ?? [];
      // l'installeur en un seul fichier d'abord, sinon le zip du mod
      const setup = assets.find((a) => a.name === "PetSoccerOnline-Setup.exe");
      const zip =
        setup ??
        assets.find((a) => a.name === "PetSoccerMod.zip") ??
        assets.find((a) => a.name.endsWith(".zip"));
      value = {
        tag: data.tag_name ?? "",
        name: data.name ?? data.tag_name ?? "",
        downloadUrl: zip?.browser_download_url ?? data.html_url ?? RELEASES_URL,
        pageUrl: data.html_url ?? RELEASES_URL,
        publishedAt: data.published_at ? Date.parse(data.published_at) / 1000 : null,
        size: zip?.size ?? null,
        // avec l'installeur, seuls ses téléchargements comptent : PetSoccerMod-update.zip est surtout
        // téléchargé par le lanceur des joueurs déjà installés, à chaque mise à jour
        downloads: setup ? setup.download_count : assets.reduce((n, a) => n + (a.download_count ?? 0), 0),
      };
    }
  } catch {
    // GitHub injoignable : lien vers la page des releases
  }
  // en cas d'échec, on réessaie dans 5 min plutôt que dans 1 h
  cached = { at: value === FALLBACK ? Date.now() - TTL + 300_000 : Date.now(), value };
  return value;
}

let apkCached: { at: number; value: ApkRelease | null } | null = null;

/**
 * APK Android : le fichier .apk de la dernière Release de PetSoccerOnline/game (dépôt privé : il faut GITHUB_TOKEN).
 * null = pas de jeton, pas d'APK publié ou GitHub injoignable : le bouton retombe alors sur downloads/PetSoccer.apk.
 */
export async function getApkRelease(): Promise<ApkRelease | null> {
  if (apkCached && Date.now() - apkCached.at < TTL) return apkCached.value;
  const token = githubToken();
  let value: ApkRelease | null = null;
  if (token) {
    try {
      const res = await fetch(`https://api.github.com/repos/${ANDROID_REPO}/releases/latest`, {
        headers: githubHeaders(token),
        signal: AbortSignal.timeout(4000),
      });
      if (res.ok) {
        const data = await res.json();
        const assets: GhAsset[] = data.assets ?? [];
        const apk = assets.find((a) => a.name.endsWith(".apk"));
        if (apk) {
          value = {
            tag: data.tag_name ?? "",
            name: apk.name,
            assetId: apk.id,
            pageUrl: data.html_url ?? ANDROID_RELEASES_URL,
            size: apk.size ?? null,
            publishedAt: data.published_at ? Date.parse(data.published_at) / 1000 : null,
            downloads: apk.download_count ?? null,
          };
        }
      }
    } catch {
      // GitHub injoignable : le bouton retombe sur le fichier déposé dans downloads/
    }
  }
  // en cas d'échec, on réessaie dans 5 min plutôt que dans 1 h
  apkCached = { at: value ? Date.now() : Date.now() - TTL + 300_000, value };
  return value;
}

const UNITS: Record<Lang, [string, string]> = { fr: ["Mo", "Ko"], en: ["MB", "KB"], pl: ["MB", "KB"] };

export function fmtSize(bytes: number | null, lang: Lang): string {
  if (!bytes) return "";
  const [mb, kb] = UNITS[lang];
  return bytes >= 1e6 ? `${(bytes / 1e6).toFixed(0)} ${mb}` : `${Math.round(bytes / 1e3)} ${kb}`;
}
