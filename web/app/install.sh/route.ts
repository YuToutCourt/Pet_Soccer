// Le patcheur Linux (install.sh), servi depuis le dépôt lui-même : le fichier vit dans mods/installer/ et le
// conteneur le voit par le volume ./mods/installer:/app/installer:ro (docker-compose.yml). Rien à recopier sur le
// serveur : un git pull suffit, et la route relit le fichier à chaque requête.
//
// Servi par une route et non par public/ parce que public/downloads est un volume monté à part (l'exe et l'archive
// du jeu, trop gros pour git) : un fichier du dépôt n'y arriverait qu'en le recopiant à la main.
import { promises as fs } from "node:fs";
import path from "node:path";
import { connection } from "next/server";
import { LINUX_NAME } from "@/lib/download";

const INSTALLER_DIR = process.env.INSTALLER_DIR ?? path.join(process.cwd(), "mods", "installer");

// chemin de fichier lu, mais rien à tracer au build : le contenu vient du volume au moment de la requête
const installerPath = () => path.join(/*turbopackIgnore: true*/ INSTALLER_DIR, LINUX_NAME);

export async function GET() {
  // cacheComponents (next.config) refuse `export const dynamic` : connection() marque la route comme dynamique,
  // sans quoi Next servirait la réponse figée au build et donc un install.sh périmé après chaque git pull
  await connection();
  try {
    const body = await fs.readFile(installerPath());
    return new Response(new Uint8Array(body), {
      headers: {
        "Content-Type": "application/x-sh; charset=utf-8",
        "Content-Disposition": `attachment; filename="${LINUX_NAME}"`,
        "Cache-Control": "no-store",
      },
    });
  } catch {
    // pas de dossier monté (site de développement) : le bouton Linux mène ici, autant le dire clairement
    return new Response("install.sh n'est pas disponible sur ce serveur\n", {
      status: 404,
      headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" },
    });
  }
}

export async function HEAD() {
  await connection();
  try {
    const st = await fs.stat(installerPath());
    return new Response(null, {
      headers: { "Content-Type": "application/x-sh; charset=utf-8", "Content-Length": String(st.size) },
    });
  } catch {
    return new Response(null, { status: 404 });
  }
}
