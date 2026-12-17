import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { Tagged } from "@/components/Tagged";
import { connection } from "next/server";
import { Suspense } from "react";
import AutoRefresh from "@/components/AutoRefresh";
import Comparison from "@/components/Comparison";
import { actionColor, actionText, liveActions, LiveBadge } from "@/components/Live";
import { Empty, PageSkeleton, RankBadge, SectionTitle, TeamLogo } from "@/components/ui";
import { fmtAgo, fmtName, KINDS, nowSec, team } from "@/lib/game";
import { count, dict, href, type Lang, type PluralForms } from "@/lib/i18n";
import { pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { getLiveMatch } from "@/lib/queries";

const T = dict(
  {
    meta: "Match en direct",
    overTitle: "Ce direct est fini",
    overText: "Le match n'est plus en cours. Retrouve-le dans la liste des matchs joués.",
    matches: "Matchs",
    others: "Autres directs",
    score: (a: number, b: number) => `Score : ${a} à ${b}`,
    started: "commencé",
    half: (m: number) => `mi-temps de ${m} min`,
    stadium: (n: string) => `stade de ${n}`,
    spectators: { one: "spectateur dans le jeu", other: "spectateurs dans le jeu" } as PluralForms,
    void: "Match annulé : il n'est pas compté.",
    forfeit: "Match fini par forfait.",
    ended: "Match terminé.",
    sheet: "Voir la fiche du match",
    saving: "Enregistrement du match…",
    newest: "Le plus récent en haut.",
    feed: "Le fil du match",
    noFeed: "Le jeu de l'hôte n'envoie que le score : il lui faut la dernière version du mod pour le fil du match.",
    noAction: "Pas encore d'action.",
    stats: "Statistiques en direct",
    noStats: "Pas encore de statistiques pour ce match.",
  },
  {
    en: {
      meta: "Live match",
      overTitle: "This live match is over",
      overText: "The match is no longer in progress. Find it in the list of played matches.",
      matches: "Matches",
      others: "Other live matches",
      score: (a, b) => `Score: ${a} to ${b}`,
      started: "started",
      half: (m) => `${m}-minute halves`,
      stadium: (n: string) => `${n} stadium`,
      spectators: { one: "spectator in game", other: "spectators in game" } as PluralForms,
      void: "Match void: it doesn't count.",
      forfeit: "Match ended by forfeit.",
      ended: "Full time.",
      sheet: "See the match report",
      saving: "Saving the match…",
      newest: "Most recent first.",
      feed: "Match feed",
      noFeed: "The host's game only sends the score: it needs the latest version of the mod for the match feed.",
      noAction: "No action yet.",
      stats: "Live statistics",
      noStats: "No statistics for this match yet.",
    },
    pl: {
      meta: "Mecz na żywo",
      overTitle: "Ta transmisja się skończyła",
      overText: "Mecz już nie trwa. Znajdziesz go na liście rozegranych meczów.",
      matches: "Mecze",
      others: "Inne mecze na żywo",
      score: (a, b) => `Wynik: ${a}:${b}`,
      started: "rozpoczęty",
      half: (m) => `połowy po ${m} min`,
      stadium: (n: string) => `stadion ${n}`,
      spectators: { one: "widz w grze", few: "widzów w grze", many: "widzów w grze", other: "widza w grze" },
      void: "Mecz anulowany: nie jest liczony.",
      forfeit: "Mecz zakończony walkowerem.",
      ended: "Koniec meczu.",
      sheet: "Zobacz kartę meczu",
      saving: "Zapisywanie meczu…",
      newest: "Najnowsze na górze.",
      feed: "Przebieg meczu",
      noFeed: "Gra gospodarza wysyła tylko wynik: do przebiegu meczu potrzebna jest najnowsza wersja moda.",
      noAction: "Na razie brak akcji.",
      stats: "Statystyki na żywo",
      noStats: "Na razie brak statystyk tego meczu.",
    },
  },
);

export async function generateMetadata({ params }: PageProps<"/[lang]/direct/[key]">): Promise<Metadata> {
  const lang = await getLang();
  const { key } = await params;
  // match éphémère : pas d'intérêt à l'indexer
  return { ...pageMeta(lang, `/direct/${key}`, { title: T[lang].meta }), robots: { index: false, follow: true } };
}

export default function Page({ params }: PageProps<"/[lang]/direct/[key]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <LiveDetail params={params} />
    </Suspense>
  );
}

async function LiveDetail({ params }: { params: PageProps<"/[lang]/direct/[key]">["params"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const { key } = await params;
  const m = await getLiveMatch(decodeURIComponent(key));
  if (!m) {
    return (
      <div className="card px-6 py-12 text-center">
        <h1 className="title-game text-3xl">{t.overTitle}</h1>
        <p className="mt-2 text-ink-dim">{t.overText}</p>
        <div className="mt-5 flex justify-center gap-3">
          <Link href={href(lang, "/matches")} className="btn-pill h-10 px-5 text-base">{t.matches}</Link>
          <Link href={href(lang, "/direct")} className="inline-flex h-10 items-center rounded-full border border-line px-5 font-bold text-ink-dim hover:text-ink">{t.others}</Link>
        </div>
      </div>
    );
  }
  const now = nowSec();
  const actions = liveActions(m);
  const names = [fmtName(m.host_name, m.host_tag), fmtName(m.guest_name, m.guest_tag)];
  const host = m.stats?.teams[0];
  const guest = m.stats?.teams[1];
  // fini et enregistré (ou annulé) : plus rien ne changera
  const done = m.ended && (m.match_id != null || m.outcome === "void");

  return (
    <div className="space-y-6">
      <div className="card relative overflow-hidden px-4 py-7 sm:px-8">
        <div className="pointer-events-none absolute inset-0 opacity-40" style={{ background: `radial-gradient(circle at 15% 50%, ${team(m.host_animal).color}33, transparent 45%), radial-gradient(circle at 85% 50%, ${team(m.guest_animal).color}33, transparent 45%)` }} />
        <div className="relative grid grid-cols-[1fr_auto_1fr] items-center gap-3 text-center sm:gap-6">
          <Side id={m.host_id} name={m.host_name} tag={m.host_tag} animal={m.host_animal} elo={m.host_elo} lang={lang} />
          <div className="flex flex-col items-center gap-3">
            <div className="font-display text-5xl tabular sm:text-7xl" aria-live="polite" aria-label={t.score(m.score_host, m.score_guest)}>
              <span className="text-ball">{m.score_host}</span>
              <span className="mx-2 text-ink-muted">–</span>
              <span className="text-ball">{m.score_guest}</span>
            </div>
            <LiveBadge m={m} big />
          </div>
          <Side id={m.guest_id} name={m.guest_name} tag={m.guest_tag} animal={m.guest_animal} elo={m.guest_elo} lang={lang} />
        </div>
        <div className="relative mt-5 flex flex-wrap justify-center gap-x-3 gap-y-1 text-sm text-ink-dim">
          <span className="chip border border-line-strong text-gold-100">{KINDS[lang][m.kind] ?? m.kind}</span>
          {m.started && <span>{t.started} {fmtAgo(m.started, now, lang)}</span>}
          {m.half_seconds != null && <span>· {t.half(Math.round(m.half_seconds / 60))}</span>}
          {m.stadium != null && <span>· {t.stadium(team(m.stadium).name)}</span>}
          {m.spectators > 0 && <span>· {count(lang, m.spectators, t.spectators)}</span>}
        </div>
      </div>

      {m.ended && (
        <div className="card flex flex-wrap items-center justify-between gap-3 px-5 py-4">
          <p className="font-bold">
            {m.outcome === "void" ? t.void : m.outcome === "forfeit" ? t.forfeit : t.ended}
          </p>
          {m.match_id != null ? (
            <Link href={href(lang, `/match/${m.match_id}`)} className="btn-pill h-10 px-5 text-base">{t.sheet}</Link>
          ) : (
            m.outcome !== "void" && <span className="text-sm text-ink-muted">{t.saving}</span>
          )}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_1.15fr]">
        <div className="card p-5">
          <SectionTitle sub={m.ended ? undefined : t.newest}>{t.feed}</SectionTitle>
          {m.stats == null ? (
            <Empty>{t.noFeed}</Empty>
          ) : actions.length === 0 ? (
            <Empty>{t.noAction}</Empty>
          ) : (
            <ol className="space-y-1.5">
              {actions.map((a) => {
                const goal = a.kind === "goal" || a.kind === "own_goal";
                return (
                  <li key={a.id} className={`flex items-center gap-3 rounded-xl px-2.5 py-1.5 ${goal ? "bg-white/[0.06]" : ""}`}>
                    <span className={`grid h-7 min-w-11 place-items-center rounded-full px-1.5 font-display tabular ${goal ? "btn-pill text-sm" : "border border-line bg-grass-900 text-xs text-ink-dim"}`}>
                      {a.minute}&apos;
                    </span>
                    <TeamLogo animal={a.side === 0 ? m.host_animal : m.guest_animal} size={22} className="shrink-0" />
                    <span className="inline-block size-2.5 shrink-0 rounded-full" style={{ background: actionColor(a) }} aria-hidden />
                    <span className={`min-w-0 flex-1 text-sm ${goal ? "font-extrabold text-ink" : "text-ink-dim"}`}>
                      {actionText(a, names[a.side], lang)}
                      <span className="ml-1.5 text-xs font-normal text-ink-muted">{names[a.side]}</span>
                    </span>
                    {a.kind === "super" && a.superType != null && (
                      <Image src={`/img/supers/super_${a.superType}.png`} alt="" width={48} height={19} className="shrink-0" unoptimized />
                    )}
                  </li>
                );
              })}
            </ol>
          )}
        </div>
        {host && guest ? (
          <Comparison title={t.stats} host={{ ...host, name: names[0] }} guest={{ ...guest, name: names[1] }} />
        ) : (
          <div className="card p-5">
            <SectionTitle>{t.stats}</SectionTitle>
            <Empty>{t.noStats}</Empty>
          </div>
        )}
      </div>
      {!done && <AutoRefresh every={4000} />}
    </div>
  );
}

function Side({ id, name, tag, animal, elo, lang }: { id: number | null; name: string; tag: string | null; animal: number | null; elo: number | null; lang: Lang }) {
  return (
    <div className="flex min-w-0 flex-col items-center gap-1.5">
      <TeamLogo animal={animal} size={84} className="drop-shadow-[0_6px_12px_rgba(0,0,0,0.5)]" />
      {id ? (
        <Link href={href(lang, `/player/${id}`)} className="max-w-full truncate font-display text-xl hover:text-gold-300 sm:text-2xl"><Tagged name={name} tag={tag} /></Link>
      ) : (
        <span className="max-w-full truncate font-display text-xl sm:text-2xl"><Tagged name={name} tag={tag} /></span>
      )}
      <span className="hidden text-sm text-ink-dim sm:block">{team(animal).name}</span>
      {elo != null && (
        <span className="flex items-center gap-1.5 text-sm text-ink-dim">
          <RankBadge elo={elo} lang={lang} size={20} /> {elo} Elo
        </span>
      )}
    </div>
  );
}
