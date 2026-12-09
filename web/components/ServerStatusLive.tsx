"use client";

// Contenu de la pastille « serveur en ligne » : part de l'état rendu par le serveur (ServerStatus.tsx), puis relit
// /api/status toutes les 10 s (le rythme d'écriture du serveur de jeu) tant que l'onglet est visible.
import Link from "next/link";
import { useEffect, useState } from "react";

export interface LiveStatus {
  online: number;
  queued: number;
  live_matches: number;
}

interface Texts {
  offline: string;
  tip: string; // {q} = joueurs en file
  status: string; // {online}, {live}
}

export default function ServerStatusLive({
  initial,
  big,
  directHref,
  texts,
}: {
  initial: LiveStatus | null;
  big: boolean;
  directHref: string;
  texts: Texts;
}) {
  const [s, setS] = useState(initial);

  useEffect(() => {
    let stop = false;
    const tick = async () => {
      if (document.visibilityState !== "visible") return;
      try {
        const r = await fetch("/api/status", { cache: "no-store" });
        if (r.ok && !stop) setS(await r.json());
      } catch {
        // réseau coupé : on garde le dernier état
      }
    };
    const id = setInterval(tick, 10000);
    document.addEventListener("visibilitychange", tick);
    return () => {
      stop = true;
      clearInterval(id);
      document.removeEventListener("visibilitychange", tick);
    };
  }, []);

  const size = big ? "text-sm" : "text-xs";
  if (!s) {
    return (
      <span className={`inline-flex items-center gap-2 whitespace-nowrap ${size} font-bold text-ink-muted`}>
        <span className="size-2 rounded-full bg-ink-muted" /> {texts.offline}
      </span>
    );
  }
  return (
    <Link
      href={directHref}
      className={`inline-flex items-center gap-2 whitespace-nowrap ${size} font-bold text-win hover:underline`}
      title={texts.tip.replace("{q}", String(s.queued))}
    >
      <span className="anim-pulse size-2 rounded-full bg-win shadow-[0_0_8px_var(--win)]" />
      {texts.status.replace("{online}", String(s.online)).replace("{live}", String(s.live_matches))}
    </Link>
  );
}
