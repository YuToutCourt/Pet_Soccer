// L'installeur des nouveaux joueurs (PetSoccerOnline-Setup.exe), servi par le site depuis le VPS, et son compteur de
// téléchargements. Les Releases GitHub ne gardent que PetSoccerMod-update.zip, le paquet du lanceur des joueurs.
//
//   DOWNLOAD_DIR : dossier de l'exe, servi tel quel sous /downloads (docker-compose.yml : ./downloads du VPS monté
//                  dans public/downloads). Next liste public/ à son démarrage : la toute première fois que l'exe
//                  arrive, il faut redémarrer le site (package.ps1 -Vps le fait) ; le remplacer ensuite, non.
//   DATA_DIR     : dossier où le site écrit son compteur (volume Docker à lui)
import { promises as fs } from "node:fs";
import path from "node:path";

export const SETUP_NAME = "PetSoccerOnline-Setup.exe";
export const SETUP_URL = "/api/download";
export const SETUP_FILE_URL = `/downloads/${SETUP_NAME}`;

// Linux : install.sh est le pendant de l'exe (il applique le mod) et il télécharge
// lui-même l'archive du jeu, dont l'adresse est figée dans le script.
// Il n'est pas déposé sur le serveur : la route app/install.sh/route.ts le lit dans
// mods/installer/ (volume du compose), pour qu'un git pull le mette à jour.
export const LINUX_NAME = "install.sh";
export const LINUX_FILE_URL = `/${LINUX_NAME}`;
// L'archive du jeu, elle, est un binaire de 182 Mo hors git : déposée dans downloads/
export const GAME_NAME = "pet-soccer-game.tar.gz";
export const GAME_FILE_URL = `/downloads/${GAME_NAME}`;

const DOWNLOAD_DIR = process.env.DOWNLOAD_DIR ?? path.join(process.cwd(), "public", "downloads");
const DATA_DIR = process.env.DATA_DIR ?? path.join(process.cwd(), "data");
const COUNTER = path.join(DATA_DIR, "downloads.json");

export const setupPath = () => path.join(DOWNLOAD_DIR, SETUP_NAME);

const APK_NAME = "PetSoccer.apk";
export const APK_URL = `/downloads/${APK_NAME}`;

export async function getApkSize(): Promise<number | null> {
  try {
    const file = await fs.stat(path.join(DOWNLOAD_DIR, APK_NAME));
    return file.isFile() && file.size > 0 ? file.size : null;
  } catch {
    return null;
  }
}

export interface SetupInfo {
  size: number;
  updatedAt: number; // secondes
  downloads: number;
}

async function readCount(): Promise<number> {
  try {
    const n = JSON.parse(await fs.readFile(COUNTER, "utf8")).count;
    return Number.isFinite(n) ? n : 0;
  } catch {
    return 0;
  }
}

/** L'exe s'il est en place sur le serveur, sinon null (le bouton retombe alors sur GitHub). */
export async function getSetup(): Promise<SetupInfo | null> {
  try {
    const st = await fs.stat(setupPath());
    if (!st.isFile()) return null;
    return { size: st.size, updatedAt: Math.floor(st.mtimeMs / 1000), downloads: await readCount() };
  } catch {
    return null;
  }
}

// un seul écrivain à la fois : deux téléchargements simultanés ne perdent pas de clic
let queue: Promise<void> = Promise.resolve();

/** Qui a cliqué : une ligne JSON par clic dans DATA_DIR/downloads.log, et dans docker logs. */
export interface DownloadHit {
  ip: string;
  ua: string;
  lang: string;
  referer: string;
}

const LOG = path.join(DATA_DIR, "downloads.log");

export function countDownload(hit: DownloadHit): void {
  const line = JSON.stringify({ at: new Date().toISOString(), ...hit });
  console.log("download", line);
  queue = queue
    .then(async () => {
      const n = (await readCount()) + 1;
      await fs.mkdir(DATA_DIR, { recursive: true });
      const tmp = `${COUNTER}.tmp`;
      await fs.writeFile(tmp, JSON.stringify({ count: n }));
      await fs.rename(tmp, COUNTER);
      await fs.appendFile(LOG, line + "\n");
    })
    .catch((e) => console.error("compteur de téléchargements :", e));
}
