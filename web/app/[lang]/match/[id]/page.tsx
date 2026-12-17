import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { Tagged } from "@/components/Tagged";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense, type ReactNode } from "react";
import Comparison from "@/components/Comparison";
import { Delta, PageSkeleton, SectionTitle, TeamLogo } from "@/components/ui";
import { HeatPitch, TacticPitch, type TacticPlayer } from "@/components/Pitch";
import { ShotPitch } from "@/components/ShotPitch";
import { fmtDate, fmtName, footballerName, KINDS, pct, ROLES, SCHEMES, team } from "@/lib/game";
import { dict, href, type Lang } from "@/lib/i18n";
import { pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { getMatch } from "@/lib/queries";

const T = dict(
  {
    meta: "Match",
    forfeit: "Forfait",
    golden: "But en or",
    stadium: (n: string) => `stade de ${n}`,
    room: "salon",
    noStats: "Pas de statistiques pour ce match (le jeu de l'hôte ne les a pas envoyées).",
    feed: "Fil du match",
    noFeed: "Aucun but ni super.",
    goal: "But",
    og: "csc",
    header: "tête",
    scheme: "Schéma",
    unknownScheme: "tactique inconnue",
    sideNote: (name: string) => <>Les terrains ci-dessous sont vus du côté de <b className="text-ink">{name}</b> : son but est à gauche, elle attaque vers la droite.</>,
    placement: "Placement des joueurs",
    placementHelp:
      "Chaque pastille est la position moyenne d'un joueur pendant le match. Le cercle pointillé relié à elle est la place que le joueur lui avait donnée dans l'écran Tactique : plus le trait est long, plus il s'est éloigné de son poste.",
    placementAuto: (name: string) =>
      `Chaque pastille est la position moyenne d'un joueur pendant le match. ${name} a laissé le placement automatique dans l'écran Tactique, il n'y a donc pas de place prévue à comparer.`,
    shots: (n: number) => `Tirs (${n})`,
    shotsHelp: "Chaque point est un tir, à l'endroit d'où il est parti. Survole un point pour voir le tireur et la minute ; clique sur une issue sous la carte pour la cacher ou l'afficher.",
    zones: "Zones occupées par l'équipe",
    zonesHelp: (name: string) =>
      `Carte de chaleur : où se trouvaient les joueurs de champ de ${name} pendant le match (sans le gardien, qui reste dans sa surface). Plus une zone est jaune vif, plus ils y ont passé de temps.`,
    ball: "Où était le ballon pendant sa possession",
    ballHelp: (name: string) =>
      `Seulement les moments où ${name} avait le ballon : plus une zone est bleu vif, plus le jeu s'y est déroulé. Beaucoup de bleu à droite = une équipe qui attaque, à gauche = une équipe qui ressort de sa défense.`,
    ballLabel: "Position du ballon pendant la possession",
    head: ["Joueur", "Rôle", "Buts", "Tirs", "Passes", "Récup.", "Distance"],
    keeper: "gardien",
    ownGoals: (n: number) => `${n} csc`,
    ownGoal: "◀ son but",
    attack: "attaque ▶",
    planned: "Place prévue",
    actual: "Position moyenne réelle",
    rarely: "Rarement",
    often: "Souvent",
  },
  {
    en: {
      meta: "Match",
      forfeit: "Forfeit",
      golden: "Golden goal",
      stadium: (n: string) => `${n} stadium`,
      room: "room",
      noStats: "No statistics for this match (the host's game didn't send them).",
      feed: "Match feed",
      noFeed: "No goals or supers.",
      goal: "Goal",
      og: "o.g.",
      header: "header",
      scheme: "Formation",
      unknownScheme: "unknown tactic",
      sideNote: (name) => <>The pitches below are seen from <b className="text-ink">{name}</b>&apos;s side: their goal is on the left, they attack to the right.</>,
      placement: "Player positions",
      placementHelp:
        "Each dot is a player's average position during the match. The dotted circle linked to it is where the player was placed on the Tactics screen: the longer the line, the further they strayed from their position.",
      placementAuto: (name) =>
        `Each dot is a player's average position during the match. ${name} kept the automatic positions on the Tactics screen, so there is no planned position to compare.`,
      shots: (n) => `Shots (${n})`,
      shotsHelp: "Each dot is a shot, where it was taken from. Hover a dot to see the shooter and the minute; click an outcome below the map to hide or show it.",
      zones: "Areas covered by the team",
      zonesHelp: (name) =>
        `Heat map: where ${name}'s outfield players were during the match (without the goalkeeper, who stays in the box). The brighter the yellow, the more time they spent there.`,
      ball: "Where the ball was during possession",
      ballHelp: (name) =>
        `Only the moments when ${name} had the ball: the brighter the blue, the more play happened there. Lots of blue on the right = a team that attacks, on the left = a team playing out from the back.`,
      ballLabel: "Ball position during possession",
      head: ["Player", "Role", "Goals", "Shots", "Passes", "Recov.", "Distance"],
      keeper: "goalkeeper",
      ownGoals: (n) => `${n} o.g.`,
      ownGoal: "◀ own goal",
      attack: "attack ▶",
      planned: "Planned position",
      actual: "Actual average position",
      rarely: "Rarely",
      often: "Often",
    },
    pl: {
      meta: "Mecz",
      forfeit: "Walkower",
      golden: "Złoty gol",
      stadium: (n: string) => `stadion ${n}`,
      room: "pokój",
      noStats: "Brak statystyk tego meczu (gra gospodarza ich nie wysłała).",
      feed: "Przebieg meczu",
      noFeed: "Brak goli i superów.",
      goal: "Gol",
      og: "sam.",
      header: "główką",
      scheme: "Ustawienie",
      unknownScheme: "nieznana taktyka",
      sideNote: (name) => <>Poniższe boiska pokazano od strony drużyny <b className="text-ink">{name}</b>: jej bramka jest po lewej, atakuje w prawo.</>,
      placement: "Ustawienie zawodników",
      placementHelp:
        "Każdy punkt to średnia pozycja zawodnika w meczu. Połączone z nim przerywane kółko to miejsce, które wyznaczono mu na ekranie Taktyki: im dłuższa linia, tym bardziej oddalił się od swojej pozycji.",
      placementAuto: (name) =>
        `Każdy punkt to średnia pozycja zawodnika w meczu. ${name} zostawił(a) automatyczne ustawienie na ekranie Taktyki, więc nie ma planowanej pozycji do porównania.`,
      shots: (n) => `Strzały (${n})`,
      shotsHelp: "Każdy punkt to strzał, w miejscu, z którego padł. Najedź na punkt, aby zobaczyć strzelca i minutę; kliknij wynik pod mapą, aby go ukryć lub pokazać.",
      zones: "Strefy zajmowane przez drużynę",
      zonesHelp: (name) =>
        `Mapa cieplna: gdzie przebywali zawodnicy z pola drużyny ${name} w trakcie meczu (bez bramkarza, który zostaje w polu karnym). Im jaśniejszy żółty, tym więcej czasu tam spędzili.`,
      ball: "Gdzie była piłka podczas posiadania",
      ballHelp: (name) =>
        `Tylko chwile, gdy ${name} miał(a) piłkę: im jaśniejszy niebieski, tym więcej gry toczyło się w tym miejscu. Dużo niebieskiego po prawej = drużyna atakująca, po lewej = drużyna wychodząca spod własnej bramki.`,
      ballLabel: "Pozycja piłki podczas posiadania",
      head: ["Zawodnik", "Rola", "Gole", "Strzały", "Podania", "Odbiory", "Dystans"],
      keeper: "bramkarz",
      ownGoals: (n) => `${n} sam.`,
      ownGoal: "◀ własna bramka",
      attack: "atak ▶",
      planned: "Planowana pozycja",
      actual: "Rzeczywista średnia pozycja",
      rarely: "Rzadko",
      often: "Często",
    },
  },
);

export async function generateMetadata({ params }: PageProps<"/[lang]/match/[id]">): Promise<Metadata> {
  const lang = await getLang();
  const { id } = await params;
  return pageMeta(lang, `/match/${id}`, { title: /^\d+$/.test(id) ? `${T[lang].meta} #${id}` : T[lang].meta });
}

export default function Page({ params }: PageProps<"/[lang]/match/[id]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <MatchDetail params={params} />
    </Suspense>
  );
}

function toGrid(data: number[] | null, depth: number | null, lateral: number | null): number[][] | null {
  if (!data || !depth || !lateral) return null;
  return Array.from({ length: depth }, (_, d) => data.slice(d * lateral, (d + 1) * lateral));
}

async function MatchDetail({ params }: { params: PageProps<"/[lang]/match/[id]">["params"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const { id } = await params;
  const matchId = Number(id);
  if (!Number.isInteger(matchId) || matchId <= 0) notFound();
  const data = await getMatch(matchId);
  if (!data) notFound();
  const { m, sides, footballers, events } = data;
  const host = sides.find((s) => s.side === 0);
  const guest = sides.find((s) => s.side === 1);

  const timeline = events
    .filter((e) => e.kind !== "shot")
    .map((e) => {
      const side = sides.find((s) => s.side === e.side);
      let who: string | null = null;
      if (e.kind === "own_goal") {
        // le joueur qui marque contre son camp est de l'autre équipe
        who = footballerName(sides.find((s) => s.side !== e.side)?.animal, e.number);
      } else if (e.number != null) {
        who = footballerName(side?.animal, e.number);
      }
      return { ...e, who };
    });

  return (
    <div className="space-y-6">
      {/* --- En-tête --- */}
      <div className="card relative overflow-hidden px-4 py-7 sm:px-8">
        <div className="pointer-events-none absolute inset-0 opacity-40" style={{ background: `radial-gradient(circle at 15% 50%, ${team(m.team_host).color}33, transparent 45%), radial-gradient(circle at 85% 50%, ${team(m.team_guest).color}33, transparent 45%)` }} />
        <div className="relative grid grid-cols-[1fr_auto_1fr] items-center gap-3 text-center sm:gap-6">
          <SideHead id={m.host_id} name={m.host_name} tag={m.host_tag} animal={m.team_host} delta={m.rated ? m.delta_host : null} lang={lang} />
          <div>
            <div className="font-display text-5xl tabular sm:text-7xl">
              <span className={m.score_host > m.score_guest ? "title-gold" : "text-ball"}>{m.score_host}</span>
              <span className="mx-2 text-ink-muted">–</span>
              <span className={m.score_guest > m.score_host ? "title-gold" : "text-ball"}>{m.score_guest}</span>
            </div>
            {m.forfeit && <div className="chip mt-2 border border-loss/40 bg-loss/15 text-loss">{t.forfeit} {m.forfeit_side === 0 ? fmtName(m.host_name, m.host_tag) : fmtName(m.guest_name, m.guest_tag)}</div>}
            {m.golden_goal && <div className="mt-2 text-sm font-bold text-gold-300">{t.golden}</div>}
          </div>
          <SideHead id={m.guest_id} name={m.guest_name} tag={m.guest_tag} animal={m.team_guest} delta={m.rated ? m.delta_guest : null} lang={lang} />
        </div>
        <div className="relative mt-5 flex flex-wrap justify-center gap-x-3 gap-y-1 text-sm text-ink-dim">
          <span className="chip border border-line-strong text-gold-100">{KINDS[lang][m.kind] ?? m.kind}</span>
          <span>{fmtDate(m.played, lang)}</span>
          {m.duration_s != null && m.duration_s < 3 * 3600 && <span>· {Math.floor(m.duration_s / 60)} min {m.duration_s % 60} s</span>}
          {m.stadium != null && <span>· {t.stadium(team(m.stadium).name)}</span>}
          {m.room_code && m.kind === "private" && <span>· {t.room} {m.room_code}</span>}
        </div>
      </div>

      {!m.has_stats || !host || !guest ? (
        <div className="card px-6 py-10 text-center text-ink-muted">
          {t.noStats}
        </div>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
            <Comparison host={host} guest={guest} />
            <div className="card p-5">
              <SectionTitle>{t.feed}</SectionTitle>
              {timeline.length === 0 ? (
                <p className="text-ink-muted">{t.noFeed}</p>
              ) : (
                <ol className="relative space-y-1.5 before:absolute before:inset-y-0 before:left-1/2 before:w-px before:bg-line">
                  {timeline.map((e) => {
                    const superImg = e.kind === "super" && e.super_type != null
                      ? <Image src={`/img/supers/super_${e.super_type}.png`} alt={`Super ${e.super_type}`} width={48} height={19} className="inline-block" unoptimized />
                      : null;
                    const label = e.kind === "goal" ? `⚽ ${e.who ?? t.goal}${e.head ? ` (${t.header})` : ""}` : e.kind === "own_goal" ? `⚽ ${e.who} (${t.og})` : superImg ?? `⚡ Super ${e.super_type ?? ""}`;
                    const goal = e.kind !== "super";
                    return (
                      <li key={e.seq} className="relative grid grid-cols-[1fr_3rem_1fr] items-center gap-2 text-sm">
                        <span className={`text-right ${goal ? "font-bold text-ink" : "text-ink-dim"}`}>{e.side === 0 ? label : ""}</span>
                        <span className={`z-10 mx-auto grid h-7 min-w-10 place-items-center rounded-full px-1.5 font-display tabular ${goal ? "btn-pill text-sm" : "border border-line bg-grass-900 text-xs text-ink-dim"}`}>
                          {e.minute}&apos;
                        </span>
                        <span className={goal ? "font-bold text-ink" : "text-ink-dim"}>{e.side === 1 ? label : ""}</span>
                      </li>
                    );
                  })}
                </ol>
              )}
            </div>
          </div>

          {sides.map((s) => {
            const tm = team(s.animal);
            const mine = footballers.filter((f) => f.side === s.side);
            const layout = s.layouts?.play ?? null;
            const players: TacticPlayer[] = mine.map((f) => ({
              number: f.number,
              slot: f.slot,
              name: footballerName(s.animal, f.number),
              avg: f.avg_depth != null && f.avg_lateral != null ? [f.avg_depth, f.avg_lateral] : null,
              planned: layout && f.slot != null && f.slot >= 0 && f.slot < layout.length ? layout[f.slot] : null,
            }));
            const heat = toGrid(s.heatmap, s.heat_depth, s.heat_lateral);
            const ball = toGrid(s.ball_heatmap, s.heat_depth, s.heat_lateral);
            const shots = events.filter((e) => e.side === s.side && e.kind === "shot");
            return (
              <section key={s.side} className="card p-5">
                <div className="mb-5 flex flex-wrap items-center gap-3">
                  <TeamLogo animal={s.animal} size={44} />
                  <div>
                    <h2 className="title-game text-2xl"><Tagged name={s.name} tag={s.tag} /> <span className="text-ink-dim">· {tm.name}</span></h2>
                    <p className="text-sm text-ink-dim">{t.scheme} : {SCHEMES[lang][s.scheme ?? ""] ?? s.scheme ?? t.unknownScheme}</p>
                  </div>
                </div>
                <p className="mb-4 rounded-xl border border-line bg-black/20 px-4 py-2.5 text-sm text-ink-dim">
                  {t.sideNote(fmtName(s.name, s.tag))}
                </p>
                <div className="grid gap-6 md:grid-cols-2">
                  <PitchFigure
                    lang={lang}
                    title={t.placement}
                    help={players.some((p) => p.planned) ? t.placementHelp : t.placementAuto(fmtName(s.name, s.tag))}
                    legend={players.some((p) => p.planned) ? <TacticLegend color={tm.color} lang={lang} /> : undefined}
                  >
                    <TacticPitch players={players} color={tm.color} id={`tac-${s.side}`} />
                  </PitchFigure>
                  <PitchFigure lang={lang} title={t.shots(shots.length)} help={t.shotsHelp}>
                    <ShotPitch shots={shots} animal={s.animal} id={`shot-${s.side}`} />
                  </PitchFigure>
                  {heat && (
                    <PitchFigure
                      lang={lang}
                      title={t.zones}
                      help={t.zonesHelp(fmtName(s.name, s.tag))}
                      legend={<HeatLegend color="#ffd84a" lang={lang} />}
                    >
                      <HeatPitch grid={heat} color="#ffd84a" label={t.zones} id={`heat-${s.side}`} fieldScale />
                    </PitchFigure>
                  )}
                  {ball && (
                    <PitchFigure
                      lang={lang}
                      title={t.ball}
                      help={t.ballHelp(fmtName(s.name, s.tag))}
                      legend={<HeatLegend color="#70a6ff" lang={lang} />}
                    >
                      <HeatPitch grid={ball} color="#70a6ff" label={t.ballLabel} id={`ball-${s.side}`} />
                    </PitchFigure>
                  )}
                </div>
                <div className="mt-5 overflow-x-auto">
                  <table className="data-table">
                    <thead>
                      <tr><th>{t.head[0]}</th><th>{t.head[1]}</th><th className="text-right">{t.head[2]}</th><th className="text-right">{t.head[3]}</th><th className="text-right">{t.head[4]}</th><th className="text-right">{t.head[5]}</th><th className="text-right">{t.head[6]}</th></tr>
                    </thead>
                    <tbody>
                      {mine.map((f) => (
                        <tr key={f.number}>
                          <td className="font-bold">
                            {footballerName(s.animal, f.number)}
                            {f.number === 0 && <span className="ml-1.5 font-normal text-ink-muted">({t.keeper})</span>}
                          </td>
                          <td className="text-ink-dim">{ROLES[lang][f.role ?? ""] ?? f.role ?? "—"}</td>
                          <td className="text-right tabular">
                            {f.goals > 0 ? <span className="font-extrabold text-gold-300">{f.goals}</span> : f.goals}
                            {f.own_goals > 0 && <span className="ml-1 text-loss">({t.ownGoals(f.own_goals)})</span>}
                          </td>
                          <td className="text-right tabular">{f.shots}</td>
                          <td className="text-right tabular">{f.passes_ok}/{f.passes} <span className="text-xs text-ink-muted">{pct(f.passes_ok, f.passes)} %</span></td>
                          <td className="text-right tabular">{f.recoveries}</td>
                          <td className="text-right tabular">{f.distance} m</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            );
          })}
        </>
      )}
    </div>
  );
}

function PitchFigure({ lang, title, help, legend, children }: { lang: Lang; title: string; help: string; legend?: ReactNode; children: ReactNode }) {
  return (
    <figure className="flex flex-col">
      <figcaption className="mb-2.5">
        <h3 className="font-display text-lg text-gold-100">{title}</h3>
        <p className="text-sm leading-snug text-ink-dim">{help}</p>
      </figcaption>
      <div className="mt-auto">
        {children}
        <div className="mt-1.5 flex items-center justify-between text-[0.7rem] font-bold uppercase tracking-wide text-ink-muted">
          <span>{T[lang].ownGoal}</span>
          <span>{T[lang].attack}</span>
        </div>
        {legend}
      </div>
    </figure>
  );
}

function TacticLegend({ color, lang }: { color: string; lang: Lang }) {
  return (
    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-dim">
      <span className="inline-flex items-center gap-1.5">
        <i className="inline-block size-3 rounded-full border border-dashed border-white" />
        {T[lang].planned}
      </span>
      <span className="inline-flex items-center gap-1.5">
        <i className="inline-block size-3 rounded-full border border-black/60" style={{ background: color }} />
        {T[lang].actual}
      </span>
    </div>
  );
}

function HeatLegend({ color, lang }: { color: string; lang: Lang }) {
  return (
    <div className="mt-2 flex items-center gap-2 text-xs text-ink-dim">
      <span>{T[lang].rarely}</span>
      <span className="h-2 w-28 rounded-full" style={{ background: `linear-gradient(to right, rgba(0,0,0,0.35), ${color})` }} />
      <span>{T[lang].often}</span>
    </div>
  );
}

function SideHead({ id, name, tag, animal, delta, lang }: { id: number | null; name: string; tag: string | null; animal: number | null; delta: number | null; lang: Lang }) {
  return (
    <div className="flex min-w-0 flex-col items-center gap-1.5">
      <TeamLogo animal={animal} size={84} className="drop-shadow-[0_6px_12px_rgba(0,0,0,0.5)]" />
      {id ? (
        <Link href={href(lang, `/player/${id}`)} className="max-w-full truncate font-display text-xl hover:text-gold-300 sm:text-2xl"><Tagged name={name} tag={tag} /></Link>
      ) : (
        <span className="max-w-full truncate font-display text-xl sm:text-2xl"><Tagged name={name} tag={tag} /></span>
      )}
      <span className="hidden text-sm text-ink-dim sm:block">{team(animal).name}</span>
      {delta != null && <span className="text-sm"><Delta value={delta} suffix=" Elo" /></span>}
    </div>
  );
}
