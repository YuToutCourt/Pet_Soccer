// Face-à-face entre deux joueurs : bilan, Elo échangé, moyennes côte à côte, équipes et tactiques, tirs de chacun
// contre l'autre et liste de leurs matchs. Ouvert depuis le profil (section « Adversaires » ou « Comparer avec… »).
import type { Metadata } from "next";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense, type ReactNode } from "react";
import BarList from "@/components/BarList";
import { GoalMap, ZoneTable } from "@/components/Pitch";
import PlayerSearch from "@/components/PlayerSearch";
import { Tagged } from "@/components/Tagged";
import { Delta, Empty, PageSkeleton, RankBadge, ResultTag, SectionTitle, StatTile, TeamLogo, WLBar } from "@/components/ui";
import { fmtAgo, fmtName, KINDS, nowSec, pct, SCHEMES, team, tierOf } from "@/lib/game";
import { dict, href } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { getHeadToHead, getPlayerName, SHOT_D, SHOT_L, type H2HSide } from "@/lib/queries";
import { pageMeta } from "@/lib/seo";

const T = dict(
  {
    meta: "Face-à-face",
    vs: "contre",
    record: "Bilan",
    tiles: ["Matchs", "Classés", "Elo échangé", "Buts"],
    rankedHint: (w: number, d: number, l: number) => `${w} V · ${d} N · ${l} D pour lui`,
    eloHint: "gagné par lui en classé",
    goalsHint: (a: number, b: number) => `${a} pour lui, ${b} pour l'autre`,
    averages: "Moyennes par match",
    averagesSub: (n: number) => `Sur ${n} match${n > 1 ? "s" : ""} allé${n > 1 ? "s" : ""} au bout, avec statistiques`,
    rows: ["Buts", "Tirs", "Possession", "Précision des passes", "Récupérations", "Arrêts", "Supers", "Buts de la tête"],
    headHint: "part de ses buts marqués de la tête (enregistré depuis la 3.1)",
    biggest: "Plus large victoire",
    teams: "Équipes jouées l'un contre l'autre",
    schemes: "Tactiques",
    none: "—",
    shots: "Tirs de chacun contre l'autre",
    shotsSub: "Attaque vers la droite. Plus la zone est vive, plus il y tire ou y marque.",
    shooting: (name: string) => `Tirs de ${name}`,
    scoring: (name: string) => `Buts de ${name}`,
    noShot: "Aucun tir enregistré.",
    matches: "Leurs matchs",
    noMatch: "Ces deux joueurs ne se sont jamais affrontés.",
    forfeit: "forfait",
    swap: "Inverser",
    other: "Un autre adversaire",
    profile: "Profil",
  },
  {
    en: {
      meta: "Head-to-head",
      vs: "vs",
      record: "Record",
      tiles: ["Matches", "Ranked", "Elo exchanged", "Goals"],
      rankedHint: (w, d, l) => `${w} W · ${d} D · ${l} L for them`,
      eloHint: "won by them in ranked",
      goalsHint: (a, b) => `${a} for them, ${b} for the other`,
      averages: "Averages per match",
      averagesSub: (n) => `Over ${n} completed match${n === 1 ? "" : "es"} with stats`,
      rows: ["Goals", "Shots", "Possession", "Pass accuracy", "Recoveries", "Saves", "Supers", "Headed goals"],
      headHint: "share of their goals scored with a header (recorded since 3.1)",
      biggest: "Biggest win",
      teams: "Teams played against each other",
      schemes: "Tactics",
      none: "—",
      shots: "Each player's shots against the other",
      shotsSub: "Attacking to the right. The brighter the area, the more shots or goals from there.",
      shooting: (name) => `${name}'s shots`,
      scoring: (name) => `${name}'s goals`,
      noShot: "No shots recorded.",
      matches: "Their matches",
      noMatch: "These two players have never played each other.",
      forfeit: "forfeit",
      swap: "Swap",
      other: "Another opponent",
      profile: "Profile",
    },
    pl: {
      meta: "Bezpośrednie starcia",
      vs: "z",
      record: "Bilans",
      tiles: ["Mecze", "Rankingowe", "Wymienione Elo", "Gole"],
      rankedHint: (w, d, l) => `${w} Z · ${d} R · ${l} P dla niego`,
      eloHint: "zdobyte przez niego w rankingu",
      goalsHint: (a, b) => `${a} dla niego, ${b} dla rywala`,
      averages: "Średnie na mecz",
      averagesSub: (n) => `Z ${n} rozegranych meczów ze statystykami`,
      rows: ["Gole", "Strzały", "Posiadanie piłki", "Celność podań", "Odbiory", "Obrony", "Supery", "Gole głową"],
      headHint: "część jego goli strzelonych głową (zapisywane od 3.1)",
      biggest: "Najwyższe zwycięstwo",
      teams: "Drużyny w meczach ze sobą",
      schemes: "Taktyki",
      none: "—",
      shots: "Strzały każdego z nich przeciwko rywalowi",
      shotsSub: "Atak w prawo. Im jaśniejsza strefa, tym więcej strzałów lub goli z niej.",
      shooting: (name) => `Strzały: ${name}`,
      scoring: (name) => `Gole: ${name}`,
      noShot: "Brak zapisanych strzałów.",
      matches: "Ich mecze",
      noMatch: "Ci dwaj gracze jeszcze nigdy ze sobą nie grali.",
      forfeit: "walkower",
      swap: "Zamień",
      other: "Inny rywal",
      profile: "Profil",
    },
  },
);

type Params = PageProps<"/[lang]/h2h/[a]/[b]">["params"];

function ids(a: string, b: string): [number, number] | null {
  if (!/^\d+$/.test(a) || !/^\d+$/.test(b)) return null;
  return [Number(a), Number(b)];
}

export async function generateMetadata({ params }: PageProps<"/[lang]/h2h/[a]/[b]">): Promise<Metadata> {
  const lang = await getLang();
  const { a, b } = await params;
  const p = ids(a, b);
  const [na, nb] = p ? await Promise.all([getPlayerName(p[0]), getPlayerName(p[1])]).catch(() => [null, null]) : [null, null];
  const meta = pageMeta(lang, `/h2h/${a}/${b}`, {
    title: na && nb ? `${na} ${T[lang].vs} ${nb} · ${T[lang].meta}` : T[lang].meta,
  });
  // deux joueurs pris au hasard : pas une page à indexer
  return { ...meta, robots: { index: false, follow: true } };
}

export default function Page({ params }: PageProps<"/[lang]/h2h/[a]/[b]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <HeadToHead params={params} />
    </Suspense>
  );
}

async function HeadToHead({ params }: { params: Params }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const { a: ra, b: rb } = await params;
  const p = ids(ra, rb);
  if (!p) notFound();
  if (p[0] === p[1]) redirect(href(lang, `/player/${p[0]}`));
  const data = await getHeadToHead(p[0], p[1]);
  if (!data) notFound();
  const { a, b, matches, sideA, sideB, teamsA, teamsB, schemesA, schemesB, shotsA, shotsB } = data;
  const now = nowSec();
  const shotTotalA = shotsA.zones.reduce((s, z) => s + z.shots, 0);
  const shotTotalB = shotsB.zones.reduce((s, z) => s + z.shots, 0);

  const avg = (v: number | null, digits: number) => (v == null ? null : Number(v.toFixed(digits)));
  const headShare = (s: H2HSide) => (s.head_known > 0 ? pct(s.head_goals, s.head_known) : null);
  const rows: [string, number | null, number | null, string?, string?][] = [
    [t.rows[0], avg(sideA.avg_goals, 2), avg(sideB.avg_goals, 2)],
    [t.rows[1], avg(sideA.shots, 1), avg(sideB.shots, 1)],
    [t.rows[2], avg(sideA.possession, 0), avg(sideB.possession, 0), " %"],
    [t.rows[3], sideA.passes ? pct(sideA.passes_ok, sideA.passes) : null, sideB.passes ? pct(sideB.passes_ok, sideB.passes) : null, " %"],
    [t.rows[4], avg(sideA.recoveries, 1), avg(sideB.recoveries, 1)],
    [t.rows[5], avg(sideA.saves, 1), avg(sideB.saves, 1)],
    [t.rows[6], avg(sideA.supers, 1), avg(sideB.supers, 1)],
    [t.rows[7], headShare(sideA), headShare(sideB), " %", t.headHint],
  ];

  return (
    <div className="space-y-6">
      {/* --- En-tête : les deux joueurs et le bilan --- */}
      <section className="card relative overflow-hidden px-4 py-7 sm:px-8">
        <div className="relative grid grid-cols-[1fr_auto_1fr] items-center gap-3 text-center sm:gap-6">
          <PlayerHead id={a.id} name={a.name} tag={a.tag} elo={a.elo} lang={lang} />
          <div>
            <div className="label mb-1">{t.record}</div>
            <div className="font-display text-4xl tabular sm:text-6xl">
              <span className={sideA.w > sideB.w ? "title-gold" : "text-ball"}>{sideA.w}</span>
              <span className="mx-2 text-2xl text-draw sm:text-3xl">{sideA.d}</span>
              <span className={sideB.w > sideA.w ? "title-gold" : "text-ball"}>{sideB.w}</span>
            </div>
            <div className="mx-auto mt-2 flex w-fit justify-center"><WLBar w={sideA.w} d={sideA.d} l={sideA.l} /></div>
          </div>
          <PlayerHead id={b.id} name={b.name} tag={b.tag} elo={b.elo} lang={lang} />
        </div>
        <div className="relative mt-5 flex flex-wrap justify-center gap-2 text-sm">
          <Link href={href(lang, `/h2h/${b.id}/${a.id}`)} className="chip border border-line-strong text-gold-100 hover:border-gold-300">⇄ {t.swap}</Link>
          <div className="w-56"><PlayerSearch variant="filter" compareWith={a.id} /></div>
        </div>
      </section>

      {sideA.n === 0 ? (
        <div className="card"><Empty>{t.noMatch}</Empty></div>
      ) : (
        <>
          <section className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <StatTile label={t.tiles[0]} value={sideA.n} />
            <StatTile label={t.tiles[1]} value={sideA.ranked} hint={t.rankedHint(sideA.rw, sideA.rd, sideA.rl)} />
            <StatTile label={t.tiles[2]} value={<Delta value={sideA.elo} />} hint={`${fmtName(a.name, a.tag)} · ${t.eloHint}`} />
            <StatTile label={t.tiles[3]} value={`${sideA.goals}–${sideB.goals}`} hint={t.goalsHint(sideA.goals, sideB.goals)} />
            <StatTile
              label={t.biggest}
              value={
                <span className="flex gap-3 text-2xl">
                  <Biggest side={sideA} lang={lang} />
                  <span className="text-ink-muted">/</span>
                  <Biggest side={sideB} lang={lang} />
                </span>
              }
              hint={`${fmtName(a.name, a.tag)} / ${fmtName(b.name, b.tag)}`}
            />
          </section>

          <section className="card p-5">
            <SectionTitle sub={sideA.played > 0 ? t.averagesSub(sideA.played) : undefined}>{t.averages}</SectionTitle>
            <div className="mb-3 flex items-center justify-between text-sm font-bold">
              <span className="flex items-center gap-2"><i className="size-2.5 rounded-full bg-gold-300" /><Tagged name={a.name} tag={a.tag} /></span>
              <span className="flex items-center gap-2"><Tagged name={b.name} tag={b.tag} /><i className="size-2.5 rounded-full bg-diamant" /></span>
            </div>
            <div className="space-y-3.5">
              {rows.map(([label, va, vb, unit = "", hint]) => (
                <CompareRow key={label} label={label} a={va} b={vb} unit={unit} hint={hint} vs={t.vs} />
              ))}
            </div>
          </section>

          <div className="grid gap-6 md:grid-cols-2">
            <section className="card p-5">
              <SectionTitle>{t.teams}</SectionTitle>
              <div className="grid gap-5 sm:grid-cols-2">
                <Counts title={<Tagged name={a.name} tag={a.tag} />} empty={t.none} items={teamsA.map((x) => ({ ...x, label: <TeamLabel animal={Number(x.key)} /> }))} />
                <Counts title={<Tagged name={b.name} tag={b.tag} />} empty={t.none} items={teamsB.map((x) => ({ ...x, label: <TeamLabel animal={Number(x.key)} /> }))} />
              </div>
            </section>
            <section className="card p-5">
              <SectionTitle>{t.schemes}</SectionTitle>
              <div className="grid gap-5 sm:grid-cols-2">
                <Counts title={<Tagged name={a.name} tag={a.tag} />} empty={t.none} items={schemesA.map((x) => ({ ...x, label: SCHEMES[lang][x.key] ?? x.key }))} />
                <Counts title={<Tagged name={b.name} tag={b.tag} />} empty={t.none} items={schemesB.map((x) => ({ ...x, label: SCHEMES[lang][x.key] ?? x.key }))} />
              </div>
            </section>
          </div>

          <section className="card p-5">
            <SectionTitle sub={t.shotsSub}>{t.shots}</SectionTitle>
            <div className="grid gap-8 lg:grid-cols-2">
              {([[a, shotsA, shotTotalA], [b, shotsB, shotTotalB]] as const).map(([pl, map, total]) => (
                <div key={pl.id}>
                  <h3 className="mb-3 font-display text-xl"><Tagged name={pl.name} tag={pl.tag} /> <span className="text-sm text-ink-muted">· {total}</span></h3>
                  {total > 0 ? (
                    <div className="space-y-4">
                      <div className="grid gap-4 sm:grid-cols-2">
                        {(["shots", "goals"] as const).map((m) => (
                          <figure key={m}>
                            <figcaption className="mb-2 text-sm font-bold text-ink-dim">{m === "shots" ? t.shooting(pl.name) : t.scoring(pl.name)}</figcaption>
                            <GoalMap map={map} d={SHOT_D} l={SHOT_L} id={`h2h-${pl.id}-${m}`} metric={m} color={m === "shots" ? "#ffc23d" : "#ff5a64"} label={m === "shots" ? t.shooting(pl.name) : t.scoring(pl.name)} />
                          </figure>
                        ))}
                      </div>
                      <div className="overflow-x-auto"><ZoneTable map={map} /></div>
                    </div>
                  ) : (
                    <Empty>{t.noShot}</Empty>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="card p-5">
            <SectionTitle>{t.matches}</SectionTitle>
            <ul className="divide-y divide-line">
              {matches.map((m) => {
                const aHost = m.host_id === a.id;
                const me = aHost ? { goals: m.score_host, animal: m.team_host, delta: m.delta_host } : { goals: m.score_guest, animal: m.team_guest, delta: m.delta_guest };
                const opp = aHost ? { goals: m.score_guest, animal: m.team_guest } : { goals: m.score_host, animal: m.team_host };
                const played = me.goals > opp.goals ? "W" : me.goals < opp.goals ? "L" : "D";
                const res = m.forfeit ? (m.forfeit_side === (aHost ? 0 : 1) ? "L" : "W") : played;
                return (
                  <li key={m.id} className="relative flex items-center gap-3 py-3 transition hover:bg-white/[0.02]">
                    <ResultTag result={res} />
                    <TeamLogo animal={me.animal} size={30} />
                    <Link href={href(lang, `/match/${m.id}`)} className="font-display text-xl tabular after:absolute after:inset-0 after:content-['']">
                      {me.goals}–{opp.goals}
                    </Link>
                    <TeamLogo animal={opp.animal} size={30} />
                    <div className="min-w-0 flex-1 text-xs text-ink-muted">
                      {KINDS[lang][m.kind] ?? m.kind}
                      {m.forfeit && ` · ${t.forfeit}`} · {fmtAgo(m.played, now, lang)}
                    </div>
                    {m.rated && <span className="text-sm"><Delta value={me.delta} /></span>}
                  </li>
                );
              })}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}

function PlayerHead({ id, name, tag, elo, lang }: { id: number; name: string; tag: string | null; elo: number; lang: Parameters<typeof tierOf>[1] }) {
  const tier = tierOf(elo, lang);
  return (
    <Link href={href(lang, `/player/${id}`)} className="group flex min-w-0 flex-col items-center gap-2">
      <RankBadge elo={elo} lang={lang} size={72} />
      <span className="title-game max-w-full truncate text-2xl group-hover:text-gold-300 sm:text-3xl"><Tagged name={name} tag={tag} /></span>
      <span className="text-sm">
        <span style={{ color: tier.rank.color }}>{tier.label}</span> · <span className="tabular">{elo}</span> Elo
      </span>
    </Link>
  );
}

function Biggest({ side, lang }: { side: H2HSide; lang: Parameters<typeof href>[0] }) {
  if (side.biggest == null || side.biggest_id == null) return <span className="text-ink-muted">—</span>;
  return (
    <Link href={href(lang, `/match/${side.biggest_id}`)} className="hover:text-gold-100">+{side.biggest}</Link>
  );
}

function CompareRow({ label, a, b, unit, hint, vs }: { label: string; a: number | null; b: number | null; unit: string; hint?: string; vs: string }) {
  const tot = (a ?? 0) + (b ?? 0);
  const pa = tot ? ((a ?? 0) / tot) * 100 : 50;
  return (
    <div title={hint}>
      <div className="mb-1 flex items-baseline justify-between text-sm">
        <span className={`font-extrabold tabular ${(a ?? 0) > (b ?? 0) ? "text-gold-100" : "text-ink-dim"}`}>{a ?? "—"}{a != null && unit}</span>
        <span className="label">{label}</span>
        <span className={`font-extrabold tabular ${(b ?? 0) > (a ?? 0) ? "text-[#cfe0ff]" : "text-ink-dim"}`}>{b ?? "—"}{b != null && unit}</span>
      </div>
      <div className="flex h-2 gap-0.5 overflow-hidden rounded-full bg-black/30" title={`${label} : ${a ?? 0} ${vs} ${b ?? 0}`}>
        <span className="rounded-full bg-gradient-to-r from-gold-700 to-gold-300" style={{ width: `${pa}%` }} />
        <span className="flex-1 rounded-full bg-gradient-to-r from-diamant to-[#3b6fd8]" />
      </div>
    </div>
  );
}

function TeamLabel({ animal }: { animal: number }) {
  return <span className="inline-flex items-center gap-2"><TeamLogo animal={animal} size={22} />{team(animal).name}</span>;
}

function Counts({ title, items, empty }: { title: ReactNode; items: { key: string; n: number; w: number; d: number; label: ReactNode }[]; empty: string }) {
  return (
    <div>
      <div className="mb-2 text-sm font-bold text-ink-dim">{title}</div>
      {items.length ? <BarList items={items} /> : <p className="text-ink-muted">{empty}</p>}
    </div>
  );
}
