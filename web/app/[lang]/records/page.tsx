import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense, type ReactNode } from "react";
import { Tagged } from "@/components/Tagged";
import { Empty, KindTabs, MatchLine, PageSkeleton, SectionTitle, TeamLogo } from "@/components/ui";
import { fmtDay, footballerName, nowSec, parseKind } from "@/lib/game";
import { dict, href, num, type Lang } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { COMEBACK_MIN, getRecords, type RecordMatch, type RecordPlayer } from "@/lib/queries";

const T = dict(
  {
    title: "Records",
    sub: "Les exploits de Pet Soccer Online, du plus gros score à la plus longue série.",
    empty: "Aucun match enregistré pour le moment.",
    biggestWin: "Plus large victoire",
    mostGoals: "Plus de buts dans un match",
    goalsUnit: "buts",
    fastestGolden: "But en or le plus rapide",
    golden: (n: number) => `${n}ᵉ minute de prolongation`,
    streak: "Plus longue série",
    streakUnit: "victoires d'affilée en classé",
    peak: "Pic d'Elo",
    delta: "Plus gros gain d'Elo",
    deltaUnit: "Elo en un match",
    supers: "Plus de supers",
    supersUnit: "supers lancés en un match",
    distance: "Plus grande distance",
    distanceUnit: "mètres parcourus par un joueur",
    footballerGoals: "Plus de buts d'un joueur",
    footballerGoalsUnit: "buts en un match",
    comebacks: "Plus belles remontées",
    comebacksSub: (n: number) => `Matchs gagnés après avoir été mené d'au moins ${n} buts.`,
    down: (n: number) => `mené de ${n} buts`,
    noComeback: "Aucune remontée pour le moment.",
    by: "par",
    vs: "contre",
    none: "—",
  },
  {
    en: {
      title: "Records",
      sub: "The great feats of Pet Soccer Online, from the biggest score to the longest streak.",
      empty: "No matches recorded yet.",
      biggestWin: "Biggest win",
      mostGoals: "Most goals in a match",
      goalsUnit: "goals",
      fastestGolden: "Fastest golden goal",
      golden: (n) => `minute ${n} of extra time`,
      streak: "Longest streak",
      streakUnit: "ranked wins in a row",
      peak: "Peak Elo",
      delta: "Biggest Elo gain",
      deltaUnit: "Elo in one match",
      supers: "Most supers",
      supersUnit: "supers used in one match",
      distance: "Longest distance",
      distanceUnit: "metres run by one player",
      footballerGoals: "Most goals by a player",
      footballerGoalsUnit: "goals in one match",
      comebacks: "Greatest comebacks",
      comebacksSub: (n) => `Matches won after trailing by at least ${n} goals.`,
      down: (n) => `${n} goals down`,
      noComeback: "No comebacks yet.",
      by: "by",
      vs: "vs",
      none: "—",
    },
    pl: {
      title: "Rekordy",
      sub: "Największe wyczyny Pet Soccer Online, od najwyższego wyniku po najdłuższą serię.",
      empty: "Na razie brak zapisanych meczów.",
      biggestWin: "Najwyższe zwycięstwo",
      mostGoals: "Najwięcej goli w meczu",
      goalsUnit: "goli",
      fastestGolden: "Najszybszy złoty gol",
      golden: (n) => `${n}. minuta dogrywki`,
      streak: "Najdłuższa seria",
      streakUnit: "zwycięstw z rzędu w rankingu",
      peak: "Najwyższe Elo",
      delta: "Największy zysk Elo",
      deltaUnit: "Elo w jednym meczu",
      supers: "Najwięcej superów",
      supersUnit: "superów w jednym meczu",
      distance: "Najdłuższy dystans",
      distanceUnit: "metrów przebiegniętych przez zawodnika",
      footballerGoals: "Najwięcej goli zawodnika",
      footballerGoalsUnit: "goli w jednym meczu",
      comebacks: "Najpiękniejsze powroty",
      comebacksSub: (n) => `Mecze wygrane po przegrywaniu co najmniej ${n} golami.`,
      down: (n) => `przegrywał ${n} golami`,
      noComeback: "Na razie brak powrotów.",
      by: "·",
      vs: "–",
      none: "—",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/records", { title: T[lang].title, description: DESC[lang].records });
}

export default async function Page({ searchParams }: PageProps<"/[lang]/records">) {
  const t = T[await getLang()];
  return (
    <div className="space-y-6">
      <div>
        <h1 className="title-game text-4xl">{t.title}</h1>
        <p className="mt-1 text-ink-dim">{t.sub}</p>
      </div>
      <Suspense fallback={<PageSkeleton />}>
        <Records searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function Records({ searchParams }: { searchParams: PageProps<"/[lang]/records">["searchParams"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const kind = parseKind((await searchParams).kind);
  const r = await getRecords(kind);
  const now = nowSec();
  const any = r.mostGoals != null;

  return (
    <>
      <KindTabs base="/records" kind={kind} />
      {!any ? (
        <div className="card"><Empty>{t.empty}</Empty></div>
      ) : (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {r.biggestWin && (
              <Card icon="💥" label={t.biggestWin} value={`${Math.max(r.biggestWin.score_host, r.biggestWin.score_guest)}–${Math.min(r.biggestWin.score_host, r.biggestWin.score_guest)}`} lang={lang} matchId={r.biggestWin.id} played={r.biggestWin.played}>
                <Winner m={r.biggestWin} lang={lang} />
              </Card>
            )}
            {r.mostGoals && (
              <Card icon="⚽" label={t.mostGoals} value={r.mostGoals.value} unit={t.goalsUnit} lang={lang} matchId={r.mostGoals.id} played={r.mostGoals.played}>
                <Both m={r.mostGoals} lang={lang} />
              </Card>
            )}
            {r.fastestGolden && (
              <Card icon="🥇" label={t.fastestGolden} value={`+${r.fastestGolden.value}'`} unit={t.golden(r.fastestGolden.value)} lang={lang} matchId={r.fastestGolden.id} played={r.fastestGolden.played}>
                <Winner m={r.fastestGolden} lang={lang} />
              </Card>
            )}
            {r.streak && (
              <Card icon="🔥" label={t.streak} value={r.streak.value} unit={t.streakUnit} lang={lang} matchId={r.streak.match_id} played={r.streak.played}>
                <Who p={r.streak} lang={lang} />
              </Card>
            )}
            {r.peak && (
              <Card icon="📈" label={t.peak} value={num(lang, r.peak.value)} unit="Elo" lang={lang}>
                <Who p={r.peak} lang={lang} />
              </Card>
            )}
            {r.delta && r.delta.value > 0 && (
              <Card icon="🚀" label={t.delta} value={`+${r.delta.value}`} unit={t.deltaUnit} lang={lang} matchId={r.delta.match_id} played={r.delta.played}>
                <Who p={r.delta} lang={lang} />
              </Card>
            )}
            {r.supers && r.supers.value > 0 && (
              <Card icon="✨" label={t.supers} value={r.supers.value} unit={t.supersUnit} lang={lang} matchId={r.supers.match_id} played={r.supers.played}>
                <Who p={r.supers} lang={lang} />
              </Card>
            )}
            {r.distance && r.distance.value > 0 && (
              <Card icon="🏃" label={t.distance} value={num(lang, r.distance.value)} unit={t.distanceUnit} lang={lang} matchId={r.distance.match_id} played={r.distance.played}>
                <Who p={r.distance} lang={lang} footballer />
              </Card>
            )}
            {r.footballerGoals && (
              <Card icon="🎯" label={t.footballerGoals} value={r.footballerGoals.value} unit={t.footballerGoalsUnit} lang={lang} matchId={r.footballerGoals.match_id} played={r.footballerGoals.played}>
                <Who p={r.footballerGoals} lang={lang} footballer />
              </Card>
            )}
          </section>

          <section className="card p-5">
            <SectionTitle sub={t.comebacksSub(COMEBACK_MIN)}>{t.comebacks}</SectionTitle>
            {r.comebacks.length ? (
              <ol className="space-y-2">
                {r.comebacks.map((m, i) => (
                  <li key={m.id} className="flex items-center gap-3">
                    <span className={`w-6 shrink-0 text-center font-display text-lg ${i < 3 ? "text-gold-300" : "text-ink-muted"}`}>{i + 1}</span>
                    <div className="min-w-0 flex-1">
                      <MatchLine m={m} now={now} />
                    </div>
                    <span className="hidden w-32 shrink-0 text-right text-sm font-extrabold text-sky-300 sm:block">🔄 {t.down(m.value)}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <Empty>{t.noComeback}</Empty>
            )}
          </section>
        </>
      )}
    </>
  );
}

function Card({
  icon, label, value, unit, lang, matchId, played, children,
}: {
  icon: string; label: string; value: ReactNode; unit?: string; lang: Lang; matchId?: number | null; played?: number | null; children: ReactNode;
}) {
  return (
    <div className="card relative flex flex-col gap-2 p-5">
      <div className="flex items-center gap-2">
        <span className="text-2xl" aria-hidden>{icon}</span>
        <h2 className="label">{label}</h2>
      </div>
      <div className="flex flex-wrap items-baseline gap-x-2">
        <span className="font-display text-4xl tabular text-gold-100">{value}</span>
        {unit && <span className="text-sm text-ink-dim">{unit}</span>}
      </div>
      <div className="min-w-0 text-sm">{children}</div>
      {matchId != null && (
        <Link href={href(lang, `/match/${matchId}`)} className="mt-auto self-start text-xs font-bold text-ink-muted hover:text-gold-300">
          {played ? `${fmtDay(played, lang)} →` : "→"}
        </Link>
      )}
    </div>
  );
}

function PlayerLink({ id, name, tag, lang }: { id: number | null; name: string; tag: string | null; lang: Lang }) {
  return id ? (
    <Link href={href(lang, `/player/${id}`)} className="font-bold text-ink hover:text-gold-300"><Tagged name={name} tag={tag} /></Link>
  ) : (
    <b className="text-ink"><Tagged name={name} tag={tag} /></b>
  );
}

/** Le vainqueur d'un match (côté m.side) et son adversaire. */
function Winner({ m, lang }: { m: RecordMatch; lang: Lang }) {
  const t = T[lang];
  const host = { id: m.host_id, name: m.host_name, tag: m.host_tag, animal: m.team_host };
  const guest = { id: m.guest_id, name: m.guest_name, tag: m.guest_tag, animal: m.team_guest };
  const [w, l] = m.side === 1 ? [guest, host] : [host, guest];
  return (
    <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
      <TeamLogo animal={w.animal} size={22} />
      <PlayerLink id={w.id} name={w.name} tag={w.tag} lang={lang} />
      <span className="text-ink-muted">{t.vs}</span>
      <TeamLogo animal={l.animal} size={22} />
      <PlayerLink id={l.id} name={l.name} tag={l.tag} lang={lang} />
    </div>
  );
}

function Both({ m, lang }: { m: RecordMatch; lang: Lang }) {
  const t = T[lang];
  return (
    <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
      <TeamLogo animal={m.team_host} size={22} />
      <PlayerLink id={m.host_id} name={m.host_name} tag={m.host_tag} lang={lang} />
      <span className="text-ink-muted">{t.vs}</span>
      <TeamLogo animal={m.team_guest} size={22} />
      <PlayerLink id={m.guest_id} name={m.guest_name} tag={m.guest_tag} lang={lang} />
    </div>
  );
}

/** Le joueur du record ; footballer : le footballeur d'abord, puis le joueur qui le dirigeait. */
function Who({ p, lang, footballer = false }: { p: RecordPlayer; lang: Lang; footballer?: boolean }) {
  const t = T[lang];
  return (
    <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
      {p.animal != null && <TeamLogo animal={p.animal} size={22} />}
      {footballer && <b className="text-ink">{footballerName(p.animal, p.number)}</b>}
      {footballer && <span className="text-ink-muted">{t.by}</span>}
      <PlayerLink id={p.player_id} name={p.name} tag={p.tag} lang={lang} />
    </div>
  );
}
