// Dernière version du mod, lue sur les Releases GitHub (gardée 1 h en mémoire).
import { getSetup, SETUP_URL } from "@/lib/download";
import type { Lang } from "@/lib/i18n";

export const REPO = "YuToutCourt/Pet_Soccer";
export const RELEASES_URL = `https://github.com/${REPO}/releases/latest`;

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
  size: number;
  download_count: number;
  browser_download_url: string;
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
      headers: { Accept: "application/vnd.github+json", "User-Agent": "pet-soccer-web" },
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

const UNITS: Record<Lang, [string, string]> = { fr: ["Mo", "Ko"], en: ["MB", "KB"], pl: ["MB", "KB"] };

export function fmtSize(bytes: number | null, lang: Lang): string {
  if (!bytes) return "";
  const [mb, kb] = UNITS[lang];
  return bytes >= 1e6 ? `${(bytes / 1e6).toFixed(0)} ${mb}` : `${Math.round(bytes / 1e3)} ${kb}`;
}
