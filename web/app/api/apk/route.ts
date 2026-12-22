// Bouton Android : GET /api/apk renvoie vers l'asset .apk de la dernière Release du jeu (dépôt privé, donc lisible
// seulement avec GITHUB_TOKEN côté serveur).
//
// On ne fait pas passer les 28 Mo par ce serveur : l'API GitHub répond 302 vers objects.githubusercontent.com (adresse
// signée, valable quelques minutes, sans jeton), que le navigateur suit tout seul. Le lecteur qui n'a pas le jeton côté
// serveur (site de développement) est renvoyé vers la page de la Release.
import { connection } from "next/server";
import { ANDROID_RELEASES_URL, ANDROID_REPO, getApkRelease, githubToken } from "@/lib/release";

function redirect(to: string): Response {
  // adresse relative ou absolue : juste derrière le reverse proxy, l'URL vue par Next n'est pas celle du joueur
  return new Response(null, { status: 302, headers: { Location: to, "Cache-Control": "no-store" } });
}

async function target(): Promise<string> {
  const apk = await getApkRelease();
  if (!apk) return ANDROID_RELEASES_URL;
  const token = githubToken();
  if (!token) return apk.pageUrl;
  try {
    const res = await fetch(`https://api.github.com/repos/${ANDROID_REPO}/releases/assets/${apk.assetId}`, {
      headers: { Accept: "application/octet-stream", Authorization: `Bearer ${token}`, "User-Agent": "pet-soccer-web" },
      redirect: "manual",
      signal: AbortSignal.timeout(4000),
    });
    const location = res.headers.get("location");
    if (location && res.status >= 300 && res.status < 400) return location;
  } catch {
    // GitHub muet : on renvoie vers la page de la Release
  }
  return apk.pageUrl;
}

export async function GET() {
  // cacheComponents (next.config) refuse `export const dynamic` : connection() marque la route comme dynamique, sans
  // quoi Next servirait au build une réponse figée (et sans jeton, puisque le Dockerfile n'en a pas)
  await connection();
  return redirect(await target());
}

export async function HEAD() {
  await connection();
  return redirect(await target());
}
