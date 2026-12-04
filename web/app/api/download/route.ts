// Bouton de téléchargement de l'installeur : GET /api/download compte le clic (lib/download.ts), puis renvoie vers
// le fichier, servi par Next comme fichier statique de public/ (taille annoncée et reprise, ce qu'une route ne
// sait pas faire : Next 16 retire son Content-Length).
import { countDownload, getSetup, SETUP_FILE_URL } from "@/lib/download";
import { RELEASES_URL } from "@/lib/release";

async function target(): Promise<string | null> {
  return (await getSetup()) ? SETUP_FILE_URL : null;
}

function redirect(to: string): Response {
  // adresse relative : juste derrière le reverse proxy, l'URL vue par Next n'est pas celle du joueur
  return new Response(null, { status: 302, headers: { Location: to, "Cache-Control": "no-store" } });
}

// IP du joueur : le site est derrière le reverse proxy, qui la transmet dans X-Forwarded-For / X-Real-IP
function clientIp(h: Headers): string {
  return h.get("x-forwarded-for")?.split(",")[0].trim() || h.get("x-real-ip") || "?";
}

export async function GET(request: Request) {
  const to = await target();
  if (!to) return redirect(RELEASES_URL); // pas d'exe sur ce serveur (site de développement)
  const h = request.headers;
  countDownload({
    ip: clientIp(h),
    ua: h.get("user-agent") ?? "",
    lang: h.get("accept-language")?.split(",")[0] ?? "",
    referer: h.get("referer") ?? "",
  });
  return redirect(to);
}

export async function HEAD() {
  return redirect((await target()) ?? RELEASES_URL);
}
