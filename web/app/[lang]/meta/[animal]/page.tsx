import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense, type ReactNode } from "react";
import BarList from "@/components/BarList";
import ResultDonut from "@/components/charts/ResultDonut";
import { GoalMap, HeatPitch, ZoneTable } from "@/components/Pitch";
import { Empty, KindTabs, MatchLine, PageSkeleton, SectionTitle, StatTile, TeamLogo, TeamTag } from "@/components/ui";
import { footballerName, nowSec, parseKind, pct, ROLES, SCHEMES, score, SUPERS, team, KEEPER_STAT_LABEL, KEEPER_STATS, TEAM_STAT_LABELS, TEAM_STATS, TEAMS } from "@/lib/game";
import { dict, href, type Lang } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { getTeamMeta, type PossessionDiag, SHOT_D, SHOT_L } from "@/lib/queries";

const T = dict(
  {
    team: "Équipe",
    noMatch: (name: string) => `Aucun match de ${name} pour le moment.`,
    rank: (pos: number, n: number) => `#${pos} sur ${n} au score`,
    picked: (p: React.ReactNode) => <>Choisie dans {p} des équipes alignées</>,
    tiles: ["Matchs", "Victoires", "Nuls", "Défaites", "Forfaits"],
    forfeitHint: "non comptés ailleurs",
    pickHint: (p: number) => `${p} % de choix`,
    record: "Bilan",
    perMatch: "Moyennes par match",
    stats: "Statistiques",
    avg: [
      "Buts marqués", "Buts subis", "Tirs", "Tirs subis", "Réussite des tirs", "Possession", "Précision passes",
      "Récupérations", "Arrêts du gardien", "Supers lancés", "Sans encaisser", "Marque au moins 1 but", "Record de buts",
      "Plus large victoire",
    ],
    goalsDiff: " buts d'écart",
    goalsSub: "Endroit d'où partent les tirs gagnants. Survole une case pour le détail ; la case pointillée est la plus prolifique. « Devant la surface » : jusqu'à 30 % de la longueur du terrain ; « De loin » : au-delà.",
    goals: "Buts",
    scores: "Où elle marque",
    scoresNote: "(elle attaque vers la droite)",
    concedes: "Où elle encaisse",
    concedesNote: "(son but à gauche)",
    minutesSub: "Buts marqués et encaissés par quart d'heure (buts contre son camp compris).",
    minutes: "Moments des buts",
    scored: (n: number) => `${n} marqués`,
    conceded: (n: number) => `${n} encaissés`,
    noGoal: "Aucun but.",
    zonesSub: "Position moyenne des joueurs de champ sur tous ses matchs (son but à gauche).",
    zones: "Zones occupées",
    zonesLabel: "Zones occupées par l'équipe",
    noMap: "Pas de carte enregistrée.",
    players: "Joueurs",
    head: ["Joueur", "Poste", "Buts", "Buts / match", "Part des buts", "Tirs", "Réussite", "Passes réussies", "Récup. / match"],
    keeper: "Gardien",
    oppSub: "Classé du meilleur au pire score (victoire = 1, nul = ½).",
    opp: "Contre chaque équipe",
    oppHead: ["Adversaire", "Matchs", "Score", "Nuls", "Score moyen"],
    scoreTip: "Victoire = 1, nul = ½",
    supersSub: "Score (victoire = 1, nul = ½) : matchs où l'équipe a lancé ce super.",
    used: (n: number) => `${n} lancés`,
    noSuper: "Aucun super lancé.",
    schemes: "Schémas tactiques",
    noScheme: "Pas encore de tactique enregistrée.",
    latest: "Derniers matchs",
    statHints: ["Puissance et portée des tirs", "Écart des tirs", "Vitesse des joueurs", "Réaction du gardien sur les tirs"],
    neutral: "90 = neutre",
    poss: {
      rows: [
        ["Possession (compteur du jeu)", ""],
        ["Tient le ballon", "Part du temps de jeu"],
        ["Ballon libre après sa touche", "Passe, tir ou dégagement en l'air ou au sol"],
        ["Dont le gardien tient le ballon", ""],
        ["Phases de jeu par match", "Suite de touches de l'équipe"],
        ["Durée moyenne d'une phase", ""],
        ["Phases finies par un arrêt de jeu", "Sortie, but ou faute ; les autres finissent sur une touche adverse"],
        ["Phase la plus longue", "Moyenne par match"],
        ["Pendant ses supers", "Le compteur du jeu ne compte rien pendant un super"],
        ["Compteur du jeu moins la mesure", "Proche de 0 : le compteur du jeu mesure bien le temps de balle"],
      ],
      sub: (n: number, play: number, nobody: string) =>
        `Mesuré pendant le jeu sur ${n} match${n > 1 ? "s" : ""} de méta (temps de jeu ${play} s par match, arrêts de jeu exclus). Ballon à personne après un arrêt de jeu : ${nobody} du temps.`,
      title: "Possession détaillée",
      head: ["Moyenne par match", "L'équipe", "Ses adversaires"],
    },
  },
  {
    en: {
      team: "Team",
      noMatch: (name) => `No ${name} matches yet.`,
      rank: (pos, n) => `#${pos} of ${n} by score`,
      picked: (p) => <>Picked in {p} of team line-ups</>,
      tiles: ["Matches", "Wins", "Draws", "Losses", "Forfeits"],
      forfeitHint: "not counted elsewhere",
      pickHint: (p) => `${p} % pick rate`,
      record: "Record",
      perMatch: "Averages per match",
      stats: "Statistics",
      avg: [
        "Goals scored", "Goals conceded", "Shots", "Shots faced", "Shot conversion", "Possession", "Pass accuracy",
        "Recoveries", "Goalkeeper saves", "Supers used", "Clean sheets", "Scores at least 1 goal", "Most goals",
        "Biggest win",
      ],
      goalsDiff: "-goal margin",
      goalsSub: "Where winning shots are taken from. Hover a cell for details; the dotted cell is the most productive. “Edge of the box”: up to 30 % of the pitch length; “Long range”: beyond.",
      goals: "Goals",
      scores: "Where it scores",
      scoresNote: "(attacking to the right)",
      concedes: "Where it concedes",
      concedesNote: "(its goal on the left)",
      minutesSub: "Goals scored and conceded per 15 minutes (own goals included).",
      minutes: "When goals happen",
      scored: (n) => `${n} scored`,
      conceded: (n) => `${n} conceded`,
      noGoal: "No goals.",
      zonesSub: "Average position of outfield players across all its matches (its goal on the left).",
      zones: "Areas covered",
      zonesLabel: "Areas covered by the team",
      noMap: "No map recorded.",
      players: "Players",
      head: ["Player", "Position", "Goals", "Goals / match", "Share of goals", "Shots", "Conversion", "Completed passes", "Recov. / match"],
      keeper: "Goalkeeper",
      oppSub: "Sorted from best to worst score (win = 1, draw = ½).",
      opp: "Against each team",
      oppHead: ["Opponent", "Matches", "Score", "Draws", "Average score"],
      scoreTip: "Win = 1, draw = ½",
      supersSub: "Score (win = 1, draw = ½): matches in which the team used this super.",
      used: (n) => `${n} used`,
      noSuper: "No supers used.",
      schemes: "Formations",
      noScheme: "No tactic recorded yet.",
      latest: "Latest matches",
      statHints: ["Shot power and range", "Shot spread", "Player speed", "Goalkeeper reaction to shots"],
      neutral: "90 = neutral",
      poss: {
        rows: [
          ["Possession (game counter)", ""],
          ["Holds the ball", "Share of playing time"],
          ["Loose ball after its touch", "Pass, shot or clearance, in the air or on the ground"],
          ["Of which the goalkeeper holds the ball", ""],
          ["Spells of play per match", "Run of touches by the team"],
          ["Average spell length", ""],
          ["Spells ended by a stoppage", "Ball out, goal or foul; the others end on an opponent's touch"],
          ["Longest spell", "Average per match"],
          ["During its supers", "The game counter counts nothing during a super"],
          ["Game counter minus measurement", "Close to 0: the game counter measures ball time well"],
        ],
        sub: (n, play, nobody) =>
          `Measured in-game over ${n} meta match${n === 1 ? "" : "es"} (${play} s of playing time per match, stoppages excluded). Nobody's ball after a stoppage: ${nobody} of the time.`,
        title: "Possession breakdown",
        head: ["Average per match", "The team", "Its opponents"],
      },
    },
    pl: {
      team: "Drużyna",
      noMatch: (name) => `Na razie brak meczów drużyny ${name}.`,
      rank: (pos, n) => `#${pos} z ${n} pod względem wyniku`,
      picked: (p) => <>Wybierana w {p} wystawionych drużyn</>,
      tiles: ["Mecze", "Zwycięstwa", "Remisy", "Porażki", "Walkowery"],
      forfeitHint: "nie liczone gdzie indziej",
      pickHint: (p) => `${p} % wyborów`,
      record: "Bilans",
      perMatch: "Średnie na mecz",
      stats: "Statystyki",
      avg: [
        "Strzelone gole", "Stracone gole", "Strzały", "Strzały rywali", "Skuteczność strzałów", "Posiadanie piłki", "Celność podań",
        "Odbiory", "Obrony bramkarza", "Użyte supery", "Czyste konto", "Strzela co najmniej 1 gola", "Rekord goli",
        "Najwyższe zwycięstwo",
      ],
      goalsDiff: " gole różnicy",
      goalsSub: "Skąd padają zwycięskie strzały. Najedź na pole, aby zobaczyć szczegóły; przerywane pole jest najskuteczniejsze. „Przed polem karnym”: do 30 % długości boiska; „Z daleka”: dalej.",
      goals: "Gole",
      scores: "Skąd strzela",
      scoresNote: "(atakuje w prawo)",
      concedes: "Skąd traci",
      concedesNote: "(jej bramka po lewej)",
      minutesSub: "Gole strzelone i stracone na kwadrans (łącznie z samobójczymi).",
      minutes: "Kiedy padają gole",
      scored: (n) => `strzelone: ${n}`,
      conceded: (n) => `stracone: ${n}`,
      noGoal: "Brak goli.",
      zonesSub: "Średnia pozycja zawodników z pola we wszystkich meczach (jej bramka po lewej).",
      zones: "Zajmowane strefy",
      zonesLabel: "Strefy zajmowane przez drużynę",
      noMap: "Brak zapisanej mapy.",
      players: "Zawodnicy",
      head: ["Zawodnik", "Pozycja", "Gole", "Gole / mecz", "Udział w golach", "Strzały", "Skuteczność", "Celne podania", "Odbiory / mecz"],
      keeper: "Bramkarz",
      oppSub: "Od najlepszego do najgorszego wyniku (zwycięstwo = 1, remis = ½).",
      opp: "Przeciwko każdej drużynie",
      oppHead: ["Rywal", "Mecze", "Wynik", "Remisy", "Średni wynik"],
      scoreTip: "Zwycięstwo = 1, remis = ½",
      supersSub: "Wynik (zwycięstwo = 1, remis = ½): mecze, w których drużyna użyła tego supera.",
      used: (n) => `użyć: ${n}`,
      noSuper: "Nie użyto żadnego supera.",
      schemes: "Ustawienia taktyczne",
      noScheme: "Na razie brak zapisanej taktyki.",
      latest: "Ostatnie mecze",
      statHints: ["Siła i zasięg strzałów", "Rozrzut strzałów", "Szybkość zawodników", "Reakcja bramkarza na strzały"],
      neutral: "90 = neutralnie",
      poss: {
        rows: [
          ["Posiadanie piłki (licznik gry)", ""],
          ["Utrzymuje piłkę", "Udział w czasie gry"],
          ["Wolna piłka po jej dotknięciu", "Podanie, strzał lub wybicie, górą lub po ziemi"],
          ["W tym piłka u bramkarza", ""],
          ["Akcje na mecz", "Seria dotknięć drużyny"],
          ["Średni czas akcji", ""],
          ["Akcje zakończone przerwą w grze", "Aut, gol lub faul; pozostałe kończą się dotknięciem rywala"],
          ["Najdłuższa akcja", "Średnia na mecz"],
          ["W trakcie jej superów", "Licznik gry nic nie liczy w trakcie supera"],
          ["Licznik gry minus pomiar", "Blisko 0: licznik gry dobrze mierzy czas przy piłce"],
        ],
        sub: (n, play, nobody) =>
          `Zmierzone w grze na ${n} meczach meta (${play} s czasu gry na mecz, bez przerw w grze). Niczyja piłka po przerwie w grze: ${nobody} czasu.`,
        title: "Szczegóły posiadania piłki",
        head: ["Średnia na mecz", "Drużyna", "Jej rywale"],
      },
    },
  },
);

export async function generateMetadata({ params }: PageProps<"/[lang]/meta/[animal]">): Promise<Metadata> {
  const lang = await getLang();
  const { animal } = await params;
  const name = TEAMS[Number(animal)]?.name;
  return pageMeta(lang, `/meta/${animal}`, { title: name ?? T[lang].team, description: name ? DESC[lang].team(name) : undefined });
}

export default function Page({ params, searchParams }: PageProps<"/[lang]/meta/[animal]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <TeamPage params={params} searchParams={searchParams} />
    </Suspense>
  );
}

const wrTone = (wr: number) => (wr >= 55 ? "text-win" : wr < 45 ? "text-loss" : "text-draw");
const PERIODS = ["1-15", "16-30", "31-45", "46-60", "61-75", "76-90"];

async function TeamPage({ params, searchParams }: { params: PageProps<"/[lang]/meta/[animal]">["params"]; searchParams: PageProps<"/[lang]/meta/[animal]">["searchParams"] }) {
  await connection();
  const lang = await getLang();
  const tr = T[lang];
  const [{ animal: raw }, sp] = await Promise.all([params, searchParams]);
  const animal = Number(raw);
  if (!Number.isInteger(animal) || !(animal in TEAMS)) notFound();
  const kind = parseKind(sp.kind);
  const data = await getTeamMeta(animal, kind);
  const t = team(animal);
  const back = href(lang, kind ? `/meta?kind=${kind}` : "/meta");

  if (!data) {
    return (
      <div className="space-y-6">
        <Header animal={animal} back={back} lang={lang} />
        <KindTabs base={`/meta/${animal}`} kind={kind} />
        <div className="card"><Empty>{tr.noMatch(t.name)}</Empty></div>
      </div>
    );
  }

  const { total, avg, rankPos, teamsRanked, forfeits, opponents, footballers, supers, schemes, heatGrid, minutes, recent, shotsFor, shotsAgainst, possession } = data;
  const wr = score(avg.w, avg.d, avg.n);
  const goalsFor = footballers.reduce((a, f) => a + f.goals, 0);
  const now = nowSec();
  const maxMin = Math.max(1, ...minutes.flatMap((m) => [m.scored, m.conceded]));

  return (
    <div className="space-y-6">
      <Header animal={animal} back={back} lang={lang}>
        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
          <span className="chip" style={{ color: t.color, background: `${t.color}1f`, border: `1px solid ${t.color}55` }}>
            {tr.rank(rankPos, teamsRanked)} · <span className={`font-extrabold ${wrTone(wr)}`}>{wr} %</span>
          </span>
          <span className="text-ink-dim">{tr.picked(<b className="text-ink">{pct(avg.n, total * 2)} %</b>)}</span>
        </div>
      </Header>

      <KindTabs base={`/meta/${animal}`} kind={kind} />

      <section className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        <StatTile label={tr.tiles[0]} value={avg.n} hint={tr.pickHint(pct(avg.n, total * 2))} />
        <StatTile label={tr.tiles[1]} value={avg.w} tone="win" hint={`${pct(avg.w, avg.n)} %`} />
        <StatTile label={tr.tiles[2]} value={avg.d} tone="draw" hint={`${pct(avg.d, avg.n)} %`} />
        <StatTile label={tr.tiles[3]} value={avg.l} tone="loss" hint={`${pct(avg.l, avg.n)} %`} />
        <StatTile label={tr.tiles[4]} value={forfeits} hint={tr.forfeitHint} />
      </section>

      <div className="grid gap-6 lg:grid-cols-[1fr_1.4fr]">
        <section className="card p-5">
          <SectionTitle>{tr.record}</SectionTitle>
          <ResultDonut w={avg.w} d={avg.d} l={avg.l} />
        </section>
        <section className="card p-5">
          <SectionTitle sub={tr.perMatch}>{tr.stats}</SectionTitle>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-[1fr_auto_1fr_auto]">
            <Avg label={tr.avg[0]} v={avg.goals} digits={2} />
            <Avg label={tr.avg[1]} v={avg.conceded} digits={2} />
            <Avg label={tr.avg[2]} v={avg.shots} digits={1} />
            <Avg label={tr.avg[3]} v={avg.shots_against} digits={1} />
            <Avg label={tr.avg[4]} v={avg.shots ? (100 * (avg.goals ?? 0)) / avg.shots : null} digits={0} unit=" %" />
            <Avg label={tr.avg[5]} v={avg.possession} digits={0} unit=" %" />
            <Avg label={tr.avg[6]} v={avg.passes ? pct(avg.passes_ok, avg.passes) : null} digits={0} unit=" %" />
            <Avg label={tr.avg[7]} v={avg.recoveries} digits={1} />
            <Avg label={tr.avg[8]} v={avg.saves} digits={1} />
            <Avg label={tr.avg[9]} v={avg.supers} digits={2} />
            <Avg label={tr.avg[10]} v={pct(avg.clean, avg.n)} digits={0} unit=" %" />
            <Avg label={tr.avg[11]} v={pct(avg.scored, avg.n)} digits={0} unit=" %" />
            <Avg label={tr.avg[12]} v={avg.max_goals} digits={0} />
            <Avg label={tr.avg[13]} v={avg.best_diff != null && avg.best_diff > 0 ? avg.best_diff : null} digits={0} unit={tr.goalsDiff} />
          </dl>
        </section>
      </div>

      {possession.mine && possession.opp ? <PossessionSection mine={possession.mine} opp={possession.opp} lang={lang} /> : null}

      <section className="card p-5">
        <SectionTitle sub={tr.goalsSub}>{tr.goals}</SectionTitle>
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-3">
            <h3 className="font-display text-lg">{tr.scores} <span className="text-sm text-ink-muted">{tr.scoresNote}</span></h3>
            <GoalMap map={shotsFor} d={SHOT_D} l={SHOT_L} id="goals-for" color="#5fd38d" />
            <div className="overflow-x-auto"><ZoneTable map={shotsFor} /></div>
          </div>
          <div className="space-y-3">
            <h3 className="font-display text-lg">{tr.concedes} <span className="text-sm text-ink-muted">{tr.concedesNote}</span></h3>
            <GoalMap map={shotsAgainst} d={SHOT_D} l={SHOT_L} id="goals-against" against />
            <div className="overflow-x-auto"><ZoneTable map={shotsAgainst} /></div>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <SectionTitle sub={tr.minutesSub}>{tr.minutes}</SectionTitle>
          {minutes.length ? (
            <ul className="space-y-2.5">
              {PERIODS.map((label, i) => {
                const m = minutes.find((x) => x.period === i) ?? { scored: 0, conceded: 0 };
                return (
                  <li key={label} className="grid grid-cols-[4rem_1fr] items-center gap-3 text-sm">
                    <span className="tabular text-ink-dim">{label}&apos;</span>
                    <div className="space-y-1">
                      <Bar v={m.scored} max={maxMin} className="bg-win" label={tr.scored(m.scored)} />
                      <Bar v={m.conceded} max={maxMin} className="bg-loss" label={tr.conceded(m.conceded)} />
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : (
            <Empty>{tr.noGoal}</Empty>
          )}
        </section>
        <section className="card p-5">
          <SectionTitle sub={tr.zonesSub}>{tr.zones}</SectionTitle>
          {heatGrid ? <HeatPitch grid={heatGrid} color="#ffd84a" label={tr.zonesLabel} id="team-heat" fieldScale /> : <Empty>{tr.noMap}</Empty>}
        </section>
      </div>

      <section className="card p-5">
        <SectionTitle>{tr.players}</SectionTitle>
        <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tr.head[0]}</th><th>{tr.head[1]}</th><th className="text-right">{tr.head[2]}</th><th className="text-right">{tr.head[3]}</th>
                <th className="text-right">{tr.head[4]}</th><th className="text-right">{tr.head[5]}</th><th className="text-right">{tr.head[6]}</th>
                <th className="text-right">{tr.head[7]}</th><th className="text-right">{tr.head[8]}</th>
              </tr>
            </thead>
            <tbody>
              {footballers.map((f) => (
                <tr key={f.number}>
                  <td className="font-bold">{footballerName(animal, f.number)}</td>
                  <td className="text-ink-dim">{f.number === 0 ? tr.keeper : f.role ? ROLES[lang][f.role] ?? f.role : "—"}</td>
                  <td className="text-right font-extrabold tabular">{f.goals}</td>
                  <td className="text-right tabular">{(f.goals / f.n).toFixed(2)}</td>
                  <td className="text-right tabular">{pct(f.goals, goalsFor)} %</td>
                  <td className="text-right tabular">{f.shots}</td>
                  <td className="text-right tabular">{f.shots ? `${pct(f.goals, f.shots)} %` : "—"}</td>
                  <td className="text-right tabular">{f.passes ? `${pct(f.passes_ok, f.passes)} %` : "—"}</td>
                  <td className="text-right tabular">{(f.recoveries / f.n).toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card p-5">
        <SectionTitle sub={tr.oppSub}>{tr.opp}</SectionTitle>
        <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tr.oppHead[0]}</th><th className="text-right">{tr.oppHead[1]}</th><th className="text-right" title={tr.scoreTip}>{tr.oppHead[2]}</th>
                <th className="text-right">{tr.oppHead[3]}</th><th className="text-right">{tr.oppHead[4]}</th>
              </tr>
            </thead>
            <tbody>
              {opponents.map((o) => {
                const owr = score(o.w, o.d, o.n);
                return (
                  <tr key={o.animal}>
                    <td><Link href={href(lang, kind ? `/meta/${o.animal}?kind=${kind}` : `/meta/${o.animal}`)} className="hover:text-gold-300"><TeamTag animal={o.animal} /></Link></td>
                    <td className="text-right tabular">{o.n}</td>
                    <td className={`text-right font-extrabold tabular ${wrTone(owr)}`}>{owr} %</td>
                    <td className="text-right tabular">{o.d}</td>
                    <td className="text-right tabular">{o.goals.toFixed(1)} – {o.conceded.toFixed(1)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <SectionTitle sub={tr.supersSub}>Supers</SectionTitle>
          {supers.length ? (
            <BarList
              items={supers.map((s) => ({
                key: String(s.super_type),
                n: s.n,
                w: s.w,
                d: s.d,
                label: (
                  <span className="inline-flex items-center gap-2">
                    <Image src={`/img/supers/super_${s.super_type}.png`} alt="" width={40} height={16} className="inline-block" unoptimized />
                    {SUPERS[lang][s.super_type] ?? `Super ${s.super_type}`}
                    <span className="text-xs font-normal text-ink-muted">{tr.used(s.uses)}</span>
                  </span>
                ),
              }))}
            />
          ) : (
            <Empty>{tr.noSuper}</Empty>
          )}
        </section>
        <section className="card p-5">
          <SectionTitle>{tr.schemes}</SectionTitle>
          {schemes.length ? (
            <BarList items={schemes.map((s) => ({ key: s.scheme, n: s.n, w: s.w, d: s.d, label: SCHEMES[lang][s.scheme] ?? s.scheme }))} />
          ) : (
            <Empty>{tr.noScheme}</Empty>
          )}
        </section>
      </div>

      <section className="card p-5">
        <SectionTitle>{tr.latest}</SectionTitle>
        <div className="space-y-2">
          {recent.map((m) => <MatchLine key={m.id} m={m} now={now} />)}
        </div>
      </section>
    </div>
  );
}

function Header({ animal, back, lang, children }: { animal: number; back: string; lang: Lang; children?: ReactNode }) {
  const t = team(animal);
  return (
    <section className="card relative overflow-hidden p-6 sm:p-8">
      <div className="pointer-events-none absolute -right-20 -top-20 size-80 rounded-full blur-3xl" style={{ background: `${t.color}22` }} />
      <div className="relative flex flex-wrap items-center gap-6">
        <TeamLogo animal={animal} size={96} />
        <div className="min-w-0 flex-1">
          <Link href={back} className="text-sm font-bold text-ink-muted hover:text-gold-300">← {lang === "fr" ? "Méta" : "Meta"}</Link>
          <h1 className="title-game truncate text-4xl sm:text-5xl">{t.name}</h1>
          <TeamStatsRow animal={animal} color={t.color} lang={lang} />
          {children}
        </div>
      </div>
    </section>
  );
}

const STAT_MIN = 60;
const STAT_MAX = 120;

// Force / Précision / Réflexe / Gardien de l'équipe (team_stats.scr), 90 = neutre
function TeamStatsRow({ animal, color, lang }: { animal: number; color: string; lang: Lang }) {
  const tr = T[lang];
  const base = TEAM_STATS[animal];
  if (!base) return null;
  const stats = [...base, KEEPER_STATS[animal] ?? 90];
  const labels = [...TEAM_STAT_LABELS[lang], KEEPER_STAT_LABEL[lang]];
  return (
    <dl className="mt-3 grid max-w-xl grid-cols-2 gap-x-4 gap-y-2 text-sm sm:grid-cols-4">
      {labels.map((label, i) => {
        const v = stats[i];
        const w = ((Math.min(STAT_MAX, Math.max(STAT_MIN, v)) - STAT_MIN) / (STAT_MAX - STAT_MIN)) * 100;
        return (
          <div key={label} title={`${tr.statHints[i]} (${tr.neutral})`}>
            <div className="flex items-baseline justify-between gap-2">
              <dt className="text-ink-muted">{label}</dt>
              <dd className="font-extrabold tabular text-ink">{v}</dd>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-black/30">
              <div className="h-full rounded-full" style={{ width: `${w}%`, background: color }} />
            </div>
          </div>
        );
      })}
    </dl>
  );
}

function Avg({ label, v, digits, unit = "" }: { label: string; v: number | null | undefined; digits: number; unit?: string }) {
  return (
    <>
      <dt className="text-ink-muted">{label}</dt>
      <dd className="text-right font-extrabold tabular">{v == null ? "—" : `${v.toFixed(digits)}${unit}`}</dd>
    </>
  );
}

function Bar({ v, max, className, label }: { v: number; max: number; className: string; label: string }) {
  return (
    <div className="flex items-center gap-2" title={label}>
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-black/30">
        <div className={`h-full rounded-full ${className}`} style={{ width: `${(v / max) * 100}%` }} />
      </div>
      <span className="w-6 text-right text-xs tabular text-ink-dim">{v}</span>
    </div>
  );
}

// Temps de balle détaillé (match_possession) : d'où vient la possession affichée par le jeu
function PossessionSection({ mine, opp, lang }: { mine: PossessionDiag; opp: PossessionDiag; lang: Lang }) {
  const tp = T[lang].poss;
  const share = (v: number, p: PossessionDiag) => (p.play > 0 ? (100 * v) / p.play : null);
  const spell = (p: PossessionDiag) => (p.spells > 0 ? (p.hold + p.loose) / p.spells : null);
  const counter = mine.game_counter + opp.game_counter;
  const nobody = mine.play > 0 ? (100 * (mine.play - mine.hold - mine.loose - opp.hold - opp.loose)) / mine.play : null;
  const values: { v: (p: PossessionDiag) => number | null; digits: number; unit: string }[] = [
    { v: (p) => (counter > 0 ? (100 * p.game_counter) / counter : null), digits: 1, unit: " %" },
    { v: (p) => share(p.hold, p), digits: 1, unit: " %" },
    { v: (p) => share(p.loose, p), digits: 1, unit: " %" },
    { v: (p) => p.gk_hold, digits: 1, unit: " s" },
    { v: (p) => p.spells, digits: 1, unit: "" },
    { v: spell, digits: 2, unit: " s" },
    { v: (p) => (p.spells > 0 ? (100 * p.spells_dead) / p.spells : null), digits: 0, unit: " %" },
    { v: (p) => p.longest, digits: 1, unit: " s" },
    { v: (p) => p.super_time, digits: 1, unit: " s" },
    { v: (p) => p.game_counter - p.hold - p.loose, digits: 1, unit: " s" },
  ];
  const rows = values.map((x, i) => ({ ...x, label: tp.rows[i][0], hint: tp.rows[i][1] || undefined }));
  return (
    <section className="card p-5">
      <SectionTitle sub={tp.sub(mine.n, Math.round(mine.play), nobody == null ? "—" : `${nobody.toFixed(1)} %`)}>{tp.title}</SectionTitle>
      <div className="overflow-x-auto">
        <table className="data-table">
          <thead>
            <tr><th>{tp.head[0]}</th><th className="text-right">{tp.head[1]}</th><th className="text-right">{tp.head[2]}</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const a = r.v(mine);
              const b = r.v(opp);
              return (
                <tr key={r.label}>
                  <td>
                    {r.label}
                    {r.hint ? <span className="block text-xs text-ink-muted">{r.hint}</span> : null}
                  </td>
                  <td className="text-right font-extrabold tabular">{a == null ? "—" : `${a.toFixed(r.digits)}${r.unit}`}</td>
                  <td className="text-right tabular text-ink-dim">{b == null ? "—" : `${b.toFixed(r.digits)}${r.unit}`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
