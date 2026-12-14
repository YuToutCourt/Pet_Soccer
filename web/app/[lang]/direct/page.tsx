import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import AutoRefresh from "@/components/AutoRefresh";
import { LiveCard } from "@/components/Live";
import { Empty, PageSkeleton } from "@/components/ui";
import { dict, href } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { getLiveMatches } from "@/lib/queries";

const T = dict(
  {
    title: "En direct",
    sub: "Les matchs en ligne en train de se jouer : score, minute et actions, mis à jour toutes les quelques secondes.",
    current: "Matchs en cours",
    none: (link: React.ReactNode) => <>Aucun match en cours pour le moment. Les derniers matchs joués sont dans {link}.</>,
    matches: "Matchs",
    justEnded: "Matchs qui viennent de finir",
    ended: "Viennent de finir",
  },
  {
    en: {
      title: "Live",
      sub: "Online matches being played right now: score, minute and actions, updated every few seconds.",
      current: "Matches in progress",
      none: (link) => <>No match in progress right now. The latest matches played are in {link}.</>,
      matches: "Matches",
      justEnded: "Matches that just ended",
      ended: "Just ended",
    },
    pl: {
      title: "Na żywo",
      sub: "Trwające mecze online: wynik, minuta i akcje, odświeżane co kilka sekund.",
      current: "Trwające mecze",
      none: (link) => <>Teraz nie trwa żaden mecz. Ostatnio rozegrane mecze znajdziesz w zakładce {link}.</>,
      matches: "Mecze",
      justEnded: "Mecze, które właśnie się skończyły",
      ended: "Właśnie zakończone",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/direct", { title: T[lang].title, description: DESC[lang].direct });
}

export default async function Page() {
  const t = T[await getLang()];
  return (
    <div className="space-y-6">
      <div>
        <h1 className="title-game text-4xl">{t.title}</h1>
        <p className="mt-1 text-ink-dim">{t.sub}</p>
      </div>
      <Suspense fallback={<PageSkeleton />}>
        <LiveList />
      </Suspense>
      <AutoRefresh every={5000} />
    </div>
  );
}

async function LiveList() {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const rows = await getLiveMatches();
  const live = rows.filter((m) => !m.ended);
  const ended = rows.filter((m) => m.ended);
  return (
    <>
      <section className="card p-4 sm:p-5" aria-label={t.current}>
        {live.length === 0 ? (
          <Empty>
            {t.none(<Link href={href(lang, "/matches")} className="font-bold text-gold-300 hover:underline">{t.matches}</Link>)}
          </Empty>
        ) : (
          <div className="space-y-2.5">
            {live.map((m) => <LiveCard key={m.key} m={m} />)}
          </div>
        )}
      </section>
      {ended.length > 0 && (
        <section aria-label={t.justEnded}>
          <h2 className="mb-3 font-display text-lg text-gold-100">{t.ended}</h2>
          <div className="space-y-2.5">
            {ended.map((m) => <LiveCard key={m.key} m={m} />)}
          </div>
        </section>
      )}
    </>
  );
}
