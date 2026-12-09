import type { Metadata } from "next";
import Link from "next/link";
import { Tagged } from "@/components/Tagged";
import { notFound, redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import BarList from "@/components/BarList";
import EloChart from "@/components/charts/EloChart";
import ResultDonut from "@/components/charts/ResultDonut";
import { Delta, Empty, PageSkeleton, RankBadge, ResultTag, SectionTitle, SoloRank, StatTile, TeamLogo } from "@/components/ui";
import { fmtAgo, fmtDate, KINDS, nextTier, nowSec, pct, SCHEMES, team, tierOf } from "@/lib/game";
import { dict, href } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { findPlayerByName, getPlayer } from "@/lib/queries";

const T = dict(
  {
    meta: "Profil",
    of: (pos: number, total: number) => `#${pos} sur ${total}`,
    joined: (date: string, ago: string) => `Inscrit le ${date} · vu ${ago}`,
    peak: "pic à",
    next: (label: string, n: number) => `${label} dans ${n} Elo`,
    form: "Forme récente",
    tiles: ["Matchs classés", "Victoires", "Nuls", "Défaites"],
    lastRanked: (n: number) => `${n} derniers matchs classés`,
    elo: "Courbe Elo",
    notEnough: "Pas encore assez de matchs classés.",
    record: "Bilan",
    noRanked: "Aucun match classé.",
    avg: ["Buts / match", "Tirs / match", "Possession", "Précision passes", "Récupérations", "Record de buts"],
    teams: "Équipes jouées",
    noTeam: "Aucune équipe enregistrée.",
    schemes: "Schémas tactiques",
    noScheme: "Pas encore de tactique enregistrée.",
    latest: "Derniers matchs",
    noMatch: "Aucun match.",
    vs: "contre",
    forfeit: "forfait",
  },
  {
    en: {
      meta: "Profile",
      of: (pos, total) => `#${pos} of ${total}`,
      joined: (date, ago) => `Joined ${date} · seen ${ago}`,
      peak: "peak",
      next: (label, n) => `${label} in ${n} Elo`,
      form: "Recent form",
      tiles: ["Ranked matches", "Wins", "Draws", "Losses"],
      lastRanked: (n) => `Last ${n} ranked matches`,
      elo: "Elo history",
      notEnough: "Not enough ranked matches yet.",
      record: "Record",
      noRanked: "No ranked matches.",
      avg: ["Goals / match", "Shots / match", "Possession", "Pass accuracy", "Recoveries", "Most goals"],
      teams: "Teams played",
      noTeam: "No team recorded.",
      schemes: "Formations",
      noScheme: "No tactic recorded yet.",
      latest: "Latest matches",
      noMatch: "No matches.",
      vs: "vs",
      forfeit: "forfeit",
    },
    pl: {
      meta: "Profil",
      of: (pos, total) => `#${pos} z ${total}`,
      joined: (date, ago) => `Dołączył(a) ${date} · widziany(a) ${ago}`,
      peak: "szczyt",
      next: (label, n) => `${label} za ${n} Elo`,
      form: "Ostatnia forma",
      tiles: ["Mecze rankingowe", "Zwycięstwa", "Remisy", "Porażki"],
      lastRanked: (n) => `Ostatnie mecze rankingowe: ${n}`,
      elo: "Wykres Elo",
      notEnough: "Za mało meczów rankingowych.",
      record: "Bilans",
      noRanked: "Brak meczów rankingowych.",
      avg: ["Gole / mecz", "Strzały / mecz", "Posiadanie piłki", "Celność podań", "Odbiory", "Rekord goli"],
      teams: "Rozegrane drużyny",
      noTeam: "Brak zapisanej drużyny.",
      schemes: "Ustawienia taktyczne",
      noScheme: "Na razie brak zapisanej taktyki.",
      latest: "Ostatnie mecze",
      noMatch: "Brak meczów.",
      vs: "z",
      forfeit: "walkower",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  return { title: T[await getLang()].meta };
}

export default function Page({ params }: PageProps<"/[lang]/player/[key]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <Profile params={params} />
    </Suspense>
  );
}

async function Profile({ params }: { params: PageProps<"/[lang]/player/[key]">["params"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const { key } = await params;
  const raw = decodeURIComponent(key);
  if (!/^\d+$/.test(raw)) {
    // ancien lien /player/<pseudo>
    const id = await findPlayerByName(raw);
    if (id == null) notFound();
    redirect(href(lang, `/player/${id}`));
  }
  const data = await getPlayer(Number(raw));
  if (!data) notFound();
  const { p, matches, rankPos, totalPlayers, history, teams, schemes, averages, form } = data;
  const tier = tierOf(p.elo, lang);
  const r = tier.rank;
  const next = nextTier(p.elo, lang);
  const fav = teams[0]?.animal ?? null;
  const now = nowSec();

  return (
    <div className="space-y-6">
      {/* --- En-tête --- */}
      <section className="card relative overflow-hidden p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-20 -top-20 size-80 rounded-full blur-3xl" style={{ background: `${r.color}22` }} />
        <div className="relative flex flex-wrap items-center gap-6">
          <div className="relative">
            <RankBadge elo={p.elo} lang={lang} size={112} />
            {fav != null && (
              <span className="absolute -bottom-2 -right-3 rounded-full border-2 border-grass-900 bg-grass-850 p-1">
                <TeamLogo animal={fav} size={38} />
              </span>
            )}
          </div>
          <div className="min-w-0 flex-1">
            <h1 className="title-game truncate text-4xl sm:text-5xl"><Tagged name={p.name} tag={p.tag} /></h1>
            <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className="chip" style={{ color: r.color, background: `${r.color}1f`, border: `1px solid ${r.color}55` }}>{tier.label}</span>
              <span className="font-display text-2xl tabular">{p.elo} <span className="text-base text-ink-dim">Elo</span></span>
              <span className="text-sm text-ink-dim">{t.of(rankPos, totalPlayers)}</span>
              <span className="text-sm"><SoloRank elo={p.solo_elo} games={p.solo_games} lang={lang} size={22} withElo /></span>
            </div>
            <p className="mt-2 text-sm text-ink-muted">
              {t.joined(fmtDate(p.created, lang), fmtAgo(p.last_seen, now, lang))}
              {p.peak > p.elo && <> · {t.peak} <b className="text-gold-300">{p.peak}</b></>}
            </p>
            {next && (
              <div className="mt-3 max-w-sm">
                <div className="mb-1 flex justify-between text-xs font-bold text-ink-muted">
                  <span>{tier.label}</span>
                  <span>{t.next(next.label, next.min - p.elo)}</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-black/30">
                  <div className="h-full rounded-full" style={{ width: `${Math.max(4, ((p.elo - tier.min) / (next.min - tier.min)) * 100)}%`, background: `linear-gradient(90deg, ${r.color}, ${next.rank.color})` }} />
                </div>
              </div>
            )}
          </div>
          {form.length > 0 && (
            <div>
              <div className="label mb-2">{t.form}</div>
              <div className="flex flex-wrap gap-1.5">
                {[...form].reverse().map((f) => (
                  <Link key={f.id} href={href(lang, `/match/${f.id}`)}>
                    <ResultTag result={f.result} size={30} />
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>

      <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatTile label={t.tiles[0]} value={p.games} />
        <StatTile label={t.tiles[1]} value={p.wins} tone="win" hint={`${pct(p.wins, p.games)} %`} />
        <StatTile label={t.tiles[2]} value={p.draws} tone="draw" />
        <StatTile label={t.tiles[3]} value={p.losses} tone="loss" />
      </section>

      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <section className="card p-5">
          <SectionTitle sub={history.length > 1 ? t.lastRanked(history.filter((h) => h.result && h.result !== "X").length) : undefined}>{t.elo}</SectionTitle>
          {history.length > 1 ? <EloChart data={history} /> : <Empty>{t.notEnough}</Empty>}
        </section>
        <section className="card p-5">
          <SectionTitle>{t.record}</SectionTitle>
          {p.games > 0 ? <ResultDonut w={p.wins} d={p.draws} l={p.losses} /> : <Empty>{t.noRanked}</Empty>}
          {averages && averages.n > 0 && (
            <dl className="mt-5 grid grid-cols-2 gap-x-4 gap-y-2 border-t border-line pt-4 text-sm">
              <Avg label={t.avg[0]} v={averages.goals} digits={2} />
              <Avg label={t.avg[1]} v={averages.shots} digits={1} />
              <Avg label={t.avg[2]} v={averages.possession} digits={0} unit=" %" />
              <Avg label={t.avg[3]} v={pct(averages.passes_ok, averages.passes)} digits={0} unit=" %" />
              <Avg label={t.avg[4]} v={averages.recoveries} digits={1} />
              <Avg label={t.avg[5]} v={averages.max_goals} digits={0} />
            </dl>
          )}
        </section>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <section className="card p-5">
          <SectionTitle>{t.teams}</SectionTitle>
          {teams.length ? (
            <BarList items={teams.map((t) => ({ key: String(t.animal), n: t.n, w: t.w, label: <span className="inline-flex items-center gap-2"><TeamLogo animal={t.animal} size={22} />{team(t.animal).name}</span> }))} />
          ) : (
            <Empty>{t.noTeam}</Empty>
          )}
        </section>
        <section className="card p-5">
          <SectionTitle>{t.schemes}</SectionTitle>
          {schemes.length ? (
            <BarList items={schemes.map((s) => ({ key: s.scheme, n: s.n, w: s.w, label: SCHEMES[lang][s.scheme] ?? s.scheme }))} />
          ) : (
            <Empty>{t.noScheme}</Empty>
          )}
        </section>
      </div>

      <section className="card p-5">
        <SectionTitle>{t.latest}</SectionTitle>
        {matches.length === 0 ? (
          <Empty>{t.noMatch}</Empty>
        ) : (
          <ul className="divide-y divide-line">
            {matches.map((m) => {
              const isHost = m.host_id === p.id;
              const me = isHost ? { goals: m.score_host, animal: m.team_host, delta: m.delta_host } : { goals: m.score_guest, animal: m.team_guest, delta: m.delta_guest };
              const opp = isHost ? { id: m.guest_id, name: m.guest_name, tag: m.guest_tag, goals: m.score_guest, animal: m.team_guest } : { id: m.host_id, name: m.host_name, tag: m.host_tag, goals: m.score_host, animal: m.team_host };
              const result = me.goals > opp.goals ? "W" : me.goals < opp.goals ? "L" : "D";
              const forfeitLoss = m.forfeit && m.forfeit_side === (isHost ? 0 : 1);
              const res = m.forfeit ? (forfeitLoss ? "L" : "W") : result;
              return (
                <li key={m.id} className="relative flex items-center gap-3 py-3 transition hover:bg-white/[0.02]">
                  <ResultTag result={res} />
                  <TeamLogo animal={me.animal} size={30} />
                  <Link href={href(lang, `/match/${m.id}`)} className="font-display text-xl tabular after:absolute after:inset-0 after:content-['']">
                    {me.goals}–{opp.goals}
                  </Link>
                  <TeamLogo animal={opp.animal} size={30} />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm">
                      {t.vs}{" "}
                      {opp.id ? (
                        <Link href={href(lang, `/player/${opp.id}`)} className="relative z-10 font-bold hover:text-gold-300"><Tagged name={opp.name} tag={opp.tag} /></Link>
                      ) : (
                        <b><Tagged name={opp.name} tag={opp.tag} /></b>
                      )}
                    </div>
                    <div className="text-xs text-ink-muted">
                      {KINDS[lang][m.kind] ?? m.kind}
                      {m.forfeit && ` · ${t.forfeit}`} · {fmtAgo(m.played, now, lang)}
                    </div>
                  </div>
                  {m.rated && <span className="text-sm"><Delta value={me.delta} /></span>}
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}

function Avg({ label, v, digits, unit = "" }: { label: string; v: number | null; digits: number; unit?: string }) {
  return (
    <>
      <dt className="text-ink-muted">{label}</dt>
      <dd className="text-right font-extrabold tabular">{v == null ? "—" : `${v.toFixed(digits)}${unit}`}</dd>
    </>
  );
}
