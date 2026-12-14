import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { LT, leagueStatus, StatusChip } from "@/components/LeagueBits";
import { Empty, PageSkeleton, TeamLogo } from "@/components/ui";
import { fmtAgo, nowSec, team } from "@/lib/game";
import { count, dict, href, type PluralForms } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { membersByTeam, standings } from "@/lib/league";
import { getLeagues } from "@/lib/queries";

const T = dict(
  {
    sub: "Les ligues en ligne : jusqu'à 16 joueurs, les autres équipes sont jouées par l'IA, puis des playoffs à double élimination.",
    empty: "Aucune ligue lancée pour le moment. Crée-en une dans le jeu et invite tes amis avec son code.",
    players: { one: "joueur", other: "joueurs" } as PluralForms,
    leader: "En tête",
    updated: "mise à jour",
  },
  {
    en: {
      sub: "Online leagues: up to 16 players, the other teams are played by the AI, then double-elimination playoffs.",
      empty: "No league started yet. Create one in the game and invite your friends with its code.",
      players: { one: "player", other: "players" } as PluralForms,
      leader: "Leader",
      updated: "updated",
    },
    pl: {
      sub: "Ligi online: do 16 graczy, pozostałymi drużynami gra SI, potem play-offy do dwóch porażek.",
      empty: "Na razie żadna liga nie wystartowała. Utwórz ją w grze i zaproś znajomych jej kodem.",
      players: { one: "gracz", few: "graczy", many: "graczy", other: "gracza" },
      leader: "Prowadzi",
      updated: "aktualizacja",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/ligues", { title: LT[lang].title, description: DESC[lang].ligues });
}

export default async function Page() {
  const lang = await getLang();
  return (
    <div className="space-y-6">
      <div>
        <h1 className="title-game text-4xl">{LT[lang].title}</h1>
        <p className="mt-1 text-ink-dim">{T[lang].sub}</p>
      </div>
      <Suspense fallback={<PageSkeleton />}>
        <List />
      </Suspense>
    </div>
  );
}

async function List() {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const lt = LT[lang];
  const leagues = await getLeagues();
  const now = nowSec();
  if (!leagues.length) return <div className="card"><Empty>{t.empty}</Empty></div>;
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {leagues.map((row) => {
        const lg = row.data.league!;
        const status = leagueStatus(lg, row.closed, lang);
        const members = membersByTeam(row.data);
        const champion = lg.champion >= 0 ? lg.champion : null;
        const top = champion ?? standings(lg)[0]?.team ?? null;
        const topMember = top != null ? members.get(top) : undefined;
        return (
          <Link key={row.id} href={href(lang, `/ligues/${row.id}`)} className="card group flex flex-col gap-3 p-5 transition hover:-translate-y-0.5 hover:border-line-strong">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-display text-2xl group-hover:text-gold-100">{lt.league(row.id)}</h2>
              <StatusChip status={status} />
            </div>
            {top != null && (
              <div className="flex items-center gap-3 rounded-xl bg-black/20 px-3 py-2">
                <span className="text-xl" aria-hidden>{champion != null ? "🏆" : "🥇"}</span>
                <TeamLogo animal={lg.teams[top]} size={30} />
                <div className="min-w-0">
                  <div className="label">{champion != null ? lt.champion : t.leader}</div>
                  <div className="truncate font-bold">
                    {team(lg.teams[top]).name}
                    <span className="font-normal text-ink-dim"> · {topMember ? topMember.name : lt.ai}</span>
                  </div>
                </div>
              </div>
            )}
            <div className="flex flex-wrap items-center gap-1.5">
              {[...members.values()].map((m) => (
                <span key={m.player_id} className={`inline-flex items-center gap-1 rounded-full border border-line bg-black/20 py-0.5 pl-0.5 pr-2 text-xs font-bold ${m.left ? "opacity-50 line-through" : ""}`}>
                  <TeamLogo animal={m.animal} size={18} />
                  {m.name}
                </span>
              ))}
            </div>
            <div className="mt-auto text-xs text-ink-muted">
              {count(lang, members.size, t.players)} · {t.updated} {fmtAgo(row.updated, now, lang)}
            </div>
          </Link>
        );
      })}
    </div>
  );
}
