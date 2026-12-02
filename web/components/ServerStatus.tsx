import Link from "next/link";
import { connection } from "next/server";
import { dict, href } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { getServerStatus } from "@/lib/queries";

const T = dict(
  {
    offline: "Serveur hors ligne",
    tip: (q: number) => `${q} en file d'attente · matchs en direct`,
    status: (online: number, live: number) => `${online} en ligne · ${live} en match`,
  },
  {
    en: {
      offline: "Server offline",
      tip: (q) => `${q} in queue · live matches`,
      status: (online, live) => `${online} online · ${live} in a match`,
    },
    pl: {
      offline: "Serwer offline",
      tip: (q) => `${q} w kolejce · mecze na żywo`,
      status: (online, live) => `${online} online · ${live} w meczu`,
    },
  },
);

/** Pastille « serveur en ligne » (table server_status, réécrite toutes les 10 s par le serveur de jeu). */
export default async function ServerStatus({ big = false }: { big?: boolean }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const s = await getServerStatus();
  if (!s) {
    return (
      <span className={`inline-flex items-center gap-2 whitespace-nowrap ${big ? "text-sm" : "text-xs"} font-bold text-ink-muted`}>
        <span className="size-2 rounded-full bg-ink-muted" /> {t.offline}
      </span>
    );
  }
  return (
    <Link href={href(lang, "/direct")} className={`inline-flex items-center gap-2 whitespace-nowrap ${big ? "text-sm" : "text-xs"} font-bold text-win hover:underline`} title={t.tip(s.queued)}>
      <span className="anim-pulse size-2 rounded-full bg-win shadow-[0_0_8px_var(--win)]" />
      {t.status(s.online, s.live_matches)}
    </Link>
  );
}
