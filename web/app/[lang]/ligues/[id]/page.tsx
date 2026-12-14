import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { LeagueBracket } from "@/components/LeagueBracket";
import { LT, leagueStatus, StatusChip } from "@/components/LeagueBits";
import { Empty, PageSkeleton, SectionTitle, TeamLogo } from "@/components/ui";
import { fmtDate, team } from "@/lib/game";
import { dict, href, type Lang } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import {
  bracket, bracketTree, fixturesByRound, membersByTeam, PHASE_LEAGUE, standings,
  type LeagueMember, type LeagueState,
} from "@/lib/league";
import { getLeague } from "@/lib/queries";

const T = dict(
  {
    started: (d: string) => `Lancée le ${d}`,
    finished: (d: string) => `terminée le ${d}`,
    table: "Classement",
    tableSub: (q: number, w: number, d: number) =>
      `Les ${q} premiers vont en playoffs. Victoire : ${w} points, nul : ${d}. À égalité : différence de buts, buts marqués, victoires, puis tirage au sort.`,
    head: ["Équipe", "Joueur", "J", "G", "N", "P", "Buts", "Diff.", "Pts"],
    headTip: ["", "", "Joués", "Gagnés", "Nuls", "Perdus", "Marqués : encaissés", "Différence de buts", "Points"],
    calendar: "Calendrier",
    calendarSub: "Les matchs entre deux joueurs se jouent en ligne (cliquer pour la fiche du match) ; ceux contre l'IA se jouent en solo, et le serveur simule les matchs entre deux équipes de l'IA.",
    matchday: (n: number) => `Journée ${n}`,
    current: "en cours",
    bracket: "Playoffs",
    bracketSub: "Double élimination : une défaite envoie dans le tableau des perdants, une deuxième élimine. But en or en cas d'égalité.",
    tbd: "à venir",
    notStarted: "Les playoffs commencent après la dernière journée.",
  },
  {
    en: {
      started: (d) => `Started ${d}`,
      finished: (d) => `finished ${d}`,
      table: "Table",
      tableSub: (q, w, d) =>
        `The top ${q} go to the playoffs. Win: ${w} points, draw: ${d}. Ties: goal difference, goals scored, wins, then a draw of lots.`,
      head: ["Team", "Player", "P", "W", "D", "L", "Goals", "GD", "Pts"],
      headTip: ["", "", "Played", "Won", "Drawn", "Lost", "Scored : conceded", "Goal difference", "Points"],
      calendar: "Fixtures",
      calendarSub: "Matches between two players are played online (click for the match page); those against the AI are played solo, and the server simulates matches between two AI teams.",
      matchday: (n) => `Matchday ${n}`,
      current: "in progress",
      bracket: "Playoffs",
      bracketSub: "Double elimination: one loss sends a team to the losers' bracket, a second one knocks it out. Golden goal on a draw.",
      tbd: "to be decided",
      notStarted: "The playoffs start after the last matchday.",
    },
    pl: {
      started: (d) => `Start ${d}`,
      finished: (d) => `koniec ${d}`,
      table: "Tabela",
      tableSub: (q, w, d) =>
        `Pierwsze ${q} drużyn awansuje do play-offów. Zwycięstwo: ${w} pkt, remis: ${d}. Przy równej liczbie: różnica goli, gole strzelone, zwycięstwa, potem losowanie.`,
      head: ["Drużyna", "Gracz", "M", "Z", "R", "P", "Gole", "Różn.", "Pkt"],
      headTip: ["", "", "Mecze", "Zwycięstwa", "Remisy", "Porażki", "Strzelone : stracone", "Różnica goli", "Punkty"],
      calendar: "Terminarz",
      calendarSub: "Mecze między dwoma graczami odbywają się online (kliknij, aby zobaczyć mecz); mecze z SI gra się solo, a serwer symuluje mecze dwóch drużyn SI.",
      matchday: (n) => `Kolejka ${n}`,
      current: "w toku",
      bracket: "Play-offy",
      bracketSub: "Do dwóch porażek: pierwsza porażka spycha do drabinki przegranych, druga eliminuje. Przy remisie złoty gol.",
      tbd: "do ustalenia",
      notStarted: "Play-offy zaczną się po ostatniej kolejce.",
    },
  },
);

export async function generateMetadata({ params }: PageProps<"/[lang]/ligues/[id]">): Promise<Metadata> {
  const lang = await getLang();
  const { id } = await params;
  return pageMeta(lang, `/ligues/${id}`, {
    title: /^\d+$/.test(id) ? LT[lang].league(Number(id)) : LT[lang].title,
    description: DESC[lang].ligues,
  });
}

export default function Page({ params }: PageProps<"/[lang]/ligues/[id]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <Detail params={params} />
    </Suspense>
  );
}

async function Detail({ params }: { params: PageProps<"/[lang]/ligues/[id]">["params"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const lt = LT[lang];
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  const row = await getLeague(Number(id));
  if (!row) notFound();
  const lg = row.data.league!;
  const members = membersByTeam(row.data);
  const status = leagueStatus(lg, row.closed, lang);
  const table = standings(lg);
  const rounds = fixturesByRound(lg);
  const playoffs = bracket(lg);
  const tree = bracketTree(lg);
  const champion = lg.champion >= 0 ? lg.champion : null;
  const qualified = new Set(lg.phase === PHASE_LEAGUE ? table.slice(0, lg.qualifiers).map((s) => s.team) : lg.seed);
  const matchLink = (key: number) => row.matchByKey.get(key);

  return (
    <div className="space-y-6">
      <section className="card relative overflow-hidden p-6">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <h1 className="title-game text-4xl">{lt.league(row.id)}</h1>
          <StatusChip status={status} />
        </div>
        <p className="mt-1 text-sm text-ink-muted">
          {t.started(fmtDate(row.data.created, lang))}
          {row.data.over_at > 0 && <> · {t.finished(fmtDate(row.data.over_at, lang))}</>}
        </p>
        {champion != null && (
          <div className="mt-4 flex items-center gap-4 rounded-2xl border border-gold-300/40 bg-gold-300/10 px-4 py-3">
            <span className="text-4xl" aria-hidden>🏆</span>
            <TeamLogo animal={lg.teams[champion]} size={52} />
            <div>
              <div className="label">{lt.champion}</div>
              <div className="font-display text-2xl text-gold-100">{team(lg.teams[champion]).name}</div>
              <div className="text-sm"><Owner member={members.get(champion)} lang={lang} /></div>
            </div>
          </div>
        )}
      </section>

      <section className="card p-5">
        <SectionTitle sub={t.tableSub(lg.qualifiers, lg.points_win, lg.points_draw)}>{t.table}</SectionTitle>
        <div className="overflow-x-auto">
          <table className="data-table whitespace-nowrap">
            <thead>
              <tr>
                <th className="w-10 text-center">#</th>
                {t.head.map((h, i) => (
                  <th key={h} title={t.headTip[i] || undefined} className={i >= 2 ? "text-right" : i === 1 ? "hidden sm:table-cell" : ""}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.map((s, i) => {
                const human = members.get(s.team);
                const diff = s.gf - s.ga;
                return (
                  <tr key={s.team} className={human && !human.left ? "bg-gold-300/[0.06]" : undefined}>
                    <td className={`text-center font-display text-lg tabular ${qualified.has(s.team) ? "text-win" : "text-ink-muted"}`}>{i + 1}</td>
                    <td>
                      <span className="inline-flex items-center gap-2">
                        <TeamLogo animal={s.animal} size={24} />
                        <span className="font-bold">{team(s.animal).name}</span>
                        {champion === s.team && <span aria-hidden>🏆</span>}
                      </span>
                    </td>
                    <td className="hidden sm:table-cell"><Owner member={human} lang={lang} /></td>
                    <td className="text-right tabular">{s.played}</td>
                    <td className="text-right tabular">{s.w}</td>
                    <td className="text-right tabular">{s.d}</td>
                    <td className="text-right tabular">{s.l}</td>
                    <td className="text-right tabular">{s.gf}:{s.ga}</td>
                    <td className={`text-right tabular ${diff > 0 ? "text-win" : diff < 0 ? "text-loss" : "text-ink-muted"}`}>{diff > 0 ? `+${diff}` : diff}</td>
                    <td className="text-right font-display text-lg tabular text-gold-100">{s.pts}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card p-5">
        <SectionTitle sub={t.bracketSub}>{t.bracket}</SectionTitle>
        {tree && playoffs.length ? (
          <LeagueBracket tree={tree} lg={lg} members={members} lang={lang} matchLink={matchLink} />
        ) : (
          <Empty>{t.notStarted}</Empty>
        )}
      </section>

      <section className="card p-5">
        <SectionTitle sub={t.calendarSub}>{t.calendar}</SectionTitle>
        <div className="space-y-2">
          {rounds.map((fixtures, r) => {
            const now = lg.phase === PHASE_LEAGUE && r === lg.round;
            return (
              <details key={r} open={now} className="group rounded-2xl border border-line bg-black/15">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-2.5 font-bold">
                  <span>
                    {t.matchday(r + 1)}
                    {now && <span className="ml-2 text-xs font-bold text-win">{t.current}</span>}
                  </span>
                  <span className="text-ink-muted transition group-open:rotate-90" aria-hidden>›</span>
                </summary>
                <ul className="divide-y divide-line border-t border-line">
                  {fixtures.map((f) => (
                    <li key={f.key}>
                      <Fixture
                        lang={lang} lg={lg} members={members} matchId={matchLink(f.key)}
                        host={f.host} guest={f.guest} gh={f.gh} gg={f.gg} played={f.played}
                      />
                    </li>
                  ))}
                </ul>
              </details>
            );
          })}
        </div>
      </section>
    </div>
  );
}

function Owner({ member, lang }: { member: LeagueMember | undefined; lang: Lang }) {
  if (!member) return <span className="text-ink-muted">{LT[lang].ai}</span>;
  return (
    <Link href={href(lang, `/player/${member.player_id}`)} className={`font-bold hover:text-gold-300 ${member.left ? "text-ink-muted line-through" : "text-ink"}`}>
      {member.name}
    </Link>
  );
}

/** Une ligne de match : équipe qui reçoit, score, invitée. Un lien vers la fiche si le match a été joué en ligne. */
function Fixture({
  lang, lg, members, matchId, host, guest, gh, gg, played,
}: {
  lang: Lang; lg: LeagueState; members: Map<number, LeagueMember>; matchId: number | undefined;
  host: number; guest: number; gh: number; gg: number; played: boolean;
}) {
  const side = (tm: number, right: boolean, won: boolean) => {
    if (tm < 0) return <span className={`flex-1 text-ink-muted ${right ? "" : "text-right"}`}>{T[lang].tbd}</span>;
    const m = members.get(tm);
    return (
      <span className={`flex min-w-0 flex-1 items-center gap-2 ${right ? "" : "flex-row-reverse text-right"}`}>
        <TeamLogo animal={lg.teams[tm]} size={24} className="shrink-0" />
        <span className="min-w-0">
          <span className={`block truncate text-sm ${won ? "font-extrabold text-ink" : "text-ink-dim"}`}>{team(lg.teams[tm]).name}</span>
          {m && <span className="block truncate text-xs font-bold text-gold-300">{m.name}</span>}
        </span>
      </span>
    );
  };
  const score = played ? `${gh}–${gg}` : "–";
  return (
    <div className="flex items-center gap-3 px-4 py-2">
      {side(host, false, played && gh > gg)}
      {matchId != null ? (
        <Link href={href(lang, `/match/${matchId}`)} className="w-16 shrink-0 rounded-lg bg-black/25 py-0.5 text-center font-display text-lg tabular text-ball hover:text-gold-300">
          {score}
        </Link>
      ) : (
        <span className={`w-16 shrink-0 text-center font-display text-lg tabular ${played ? "" : "text-ink-muted"}`}>{score}</span>
      )}
      {side(guest, true, played && gg > gh)}
    </div>
  );
}
