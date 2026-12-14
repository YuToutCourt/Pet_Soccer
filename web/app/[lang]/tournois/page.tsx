import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import AutoRefresh from "@/components/AutoRefresh";
import { CT, cupStatus } from "@/components/CupBits";
import { StatusChip } from "@/components/LeagueBits";
import { Empty, PageSkeleton } from "@/components/ui";
import { fmtAgo, nowSec } from "@/lib/game";
import { count, dict, href, type PluralForms } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { DESC, pageMeta } from "@/lib/seo";
import { getCups } from "@/lib/queries";

const T = dict(
  {
    sub: "Les tournois en ligne : 16 joueurs, 4 poules de 4, puis quarts, demies et finale. Pas d'IA, et une nouvelle équipe à chaque match.",
    empty: "Aucun tournoi pour le moment. Crée-en un dans le jeu (En ligne › Tournoi) et partage son code.",
    players: { one: "joueur", other: "joueurs" } as PluralForms,
    leader: (g: string) => `En tête de la poule ${g}`,
    updated: "mise à jour",
  },
  {
    en: {
      sub: "Online tournaments: 16 players, 4 groups of 4, then quarter-finals, semi-finals and final. No AI, and a new team every match.",
      empty: "No tournament yet. Create one in the game (Online › Tournament) and share its code.",
      players: { one: "player", other: "players" } as PluralForms,
      leader: (g) => `Leading group ${g}`,
      updated: "updated",
    },
    pl: {
      sub: "Turnieje online: 16 graczy, 4 grupy po 4, potem ćwierćfinały, półfinały i finał. Bez SI, nowa drużyna w każdym meczu.",
      empty: "Na razie nie ma turnieju. Utwórz go w grze (Online › Turniej) i podaj jego kod.",
      players: { one: "gracz", few: "graczy", many: "graczy", other: "gracza" },
      leader: (g) => `Prowadzi w grupie ${g}`,
      updated: "aktualizacja",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/tournois", { title: CT[lang].title, description: DESC[lang].tournois });
}

export default async function Page() {
  const lang = await getLang();
  return (
    <div className="space-y-6">
      <div>
        <h1 className="title-game text-4xl">{CT[lang].title}</h1>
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
  const ct = CT[lang];
  const cups = await getCups();
  const now = nowSec();
  if (!cups.length) return <div className="card"><Empty>{t.empty}</Empty></div>;
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <AutoRefresh every={30000} />
      {cups.map((row) => {
        const d = row.data;
        const c = d.cup;
        const status = cupStatus(d, row.closed, lang);
        const champion = c && c.champion >= 0 ? d.members[c.champion] : null;
        return (
          <Link key={row.id} href={href(lang, `/tournois/${row.id}`)} className="card group flex flex-col gap-3 p-5 transition hover:-translate-y-0.5 hover:border-line-strong">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-display text-2xl group-hover:text-gold-100">{ct.cup(row.code)}</h2>
              <StatusChip status={status} />
            </div>
            {champion && (
              <div className="flex items-center gap-3 rounded-xl bg-black/20 px-3 py-2">
                <span className="text-xl" aria-hidden>🏆</span>
                <div className="min-w-0">
                  <div className="label">{ct.champion}</div>
                  <div className="truncate font-bold">{champion.name}</div>
                </div>
              </div>
            )}
            {!champion && d.table && (
              <div className="grid grid-cols-2 gap-1.5">
                {d.table.map((rows, g) => {
                  const top = rows[0];
                  return (
                    <div key={g} className="min-w-0 rounded-xl bg-black/20 px-3 py-1.5">
                      <div className="label">{t.leader(String.fromCharCode(65 + g))}</div>
                      <div className="truncate text-sm font-bold">
                        {d.members[top.player]?.name}
                        <span className="font-normal text-ink-dim"> · {top.pts} pts</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
            {!c && (
              <div className="flex flex-wrap items-center gap-1.5">
                {d.members.map((m) => (
                  <span key={m.player_id} className="rounded-full border border-line bg-black/20 px-2 py-0.5 text-xs font-bold">{m.name}</span>
                ))}
              </div>
            )}
            <div className="mt-auto text-xs text-ink-muted">
              {count(lang, d.members.length, t.players)} · {t.updated} {fmtAgo(row.updated, now, lang)}
            </div>
          </Link>
        );
      })}
    </div>
  );
}
