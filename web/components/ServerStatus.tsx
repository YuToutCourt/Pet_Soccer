import { connection } from "next/server";
import { dict, href } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { getServerStatus } from "@/lib/queries";
import ServerStatusLive from "@/components/ServerStatusLive";

// Modèles de texte (pas de fonctions : ils passent au composant client) : {q}, {online}, {live}
const T = dict(
  {
    offline: "Serveur hors ligne",
    tip: "{q} en file d'attente · matchs en direct",
    status: "{online} en ligne · {live} en match",
  },
  {
    en: {
      offline: "Server offline",
      tip: "{q} in queue · live matches",
      status: "{online} online · {live} in a match",
    },
    pl: {
      offline: "Serwer offline",
      tip: "{q} w kolejce · mecze na żywo",
      status: "{online} online · {live} w meczu",
    },
  },
);

/** Pastille « serveur en ligne » (table server_status, réécrite toutes les 10 s par le serveur de jeu) ; se met à jour
 *  seule dans la page via ServerStatusLive. */
export default async function ServerStatus({ big = false }: { big?: boolean }) {
  await connection();
  const lang = await getLang();
  const s = await getServerStatus();
  return (
    <ServerStatusLive
      initial={s && { online: s.online, queued: s.queued, live_matches: s.live_matches }}
      big={big}
      directHref={href(lang, "/direct")}
      texts={T[lang]}
    />
  );
}
