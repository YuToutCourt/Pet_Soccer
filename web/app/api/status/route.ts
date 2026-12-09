// Pastille « serveur en ligne » (components/ServerStatusLive.tsx) : GET /api/status, null si le serveur de jeu est arrêté
import { getServerStatus } from "@/lib/queries";

export async function GET() {
  const s = await getServerStatus();
  return Response.json(s && { online: s.online, queued: s.queued, live_matches: s.live_matches }, {
    headers: { "Cache-Control": "no-store" },
  });
}
