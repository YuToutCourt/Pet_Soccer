import type { Metadata } from "next";
import { connection } from "next/server";
import { Suspense } from "react";
import BarList from "@/components/BarList";
import SortTable from "@/components/SortTable";
import TeamScatter from "@/components/charts/TeamScatter";
import { Empty, KindTabs, PageSkeleton, SectionTitle, TeamLogo, TeamTag } from "@/components/ui";
import Image from "next/image";
import Link from "next/link";
import { GoalMap, ZoneTable } from "@/components/Pitch";
import { footballerName, parseKind, pct, ROLES, SCHEMES, score, SUPERS, team } from "@/lib/game";
import { count, dict, href, type PluralForms } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { getMeta, getShotMap, SHOT_D, SHOT_L, SUPER_GOAL_S } from "@/lib/queries";

const T = dict(
  {
    title: "Méta",
    sub: "Les équipes, schémas et rôles qui gagnent.",
    matches: { one: "match", other: "matchs" } as PluralForms,
    empty: "Aucun match enregistré pour le moment.",
    teamsSub: "Plus à droite : plus choisie. Plus haut : meilleur score (victoire = 1, nul = ½). La ligne pointillée marque 50 %. Clique sur une équipe pour sa fiche.",
    teams: "Équipes",
    cols: ["Équipe", "Taux de choix", "Score", "Nuls", "Buts / match", "Buts subis / match", "Supers / match", "Possession", "Forfaits"],
    forfeitTip: "Matchs quittés par l'équipe : ils ne comptent pas dans les autres statistiques de la page",
    pickTip: "Part des équipes choisies (nombre de matchs entre parenthèses)",
    scoreTip: "Victoire = 1, nul = ½",
    supersSub: "Score (victoire = 1, nul = ½) : résultat de l'équipe qui a lancé le super, un match comptant une fois par équipe même si elle le lance plusieurs fois.",
    superCols: ["Super", "Utilisations", "Par match", "Suivis d'un but", "Mène au but", "Matchs", "Score", "Nuls"],
    goalTip: (s: number) => `Part des supers suivis d'un but de l'équipe dans les ${s} secondes`,
    superGoal: (s: number, base: number | null) =>
      `« Mène au but » : l'équipe marque dans les ${s} secondes après le super (le fil du match ne garde que la minute : c'est une approximation).${base == null ? "" : ` Sans super, une équipe marque dans ${base} % des moments de ${s} s.`}`,
    noSuper: "Aucun super lancé.",
    goalsSub: "Endroit d'où partent les tirs gagnants, toutes équipes confondues (l'équipe attaque vers la droite). Plus c'est rouge, plus il y a de buts ; survole une case pour le détail. « Devant la surface » : jusqu'à 30 % de la longueur du terrain ; « De loin » : au-delà. Les buts contre son camp n'ont pas de position.",
    goals: "Buts",
    schemes: "Schémas",
    noScheme: "Pas encore de tactique enregistrée.",
    roles: "Rôles",
    noRole: "Pas encore de rôles.",
    scorers: "Meilleurs buteurs",
    shots: (n: number) => `${n} tirs`,
    noGoal: "Aucun but enregistré.",
    matrixSub: "Score de l'équipe en ligne contre l'équipe en colonne (victoire = 1, nul = ½). Survole une case pour le détail.",
    matrix: "Équipe contre équipe",
    cell: (a: string, b: string, w: number, d: number, n: number) =>
      `${a} contre ${b} : ${w} victoire${w > 1 ? "s" : ""}, ${d} nul${d > 1 ? "s" : ""} sur ${n}`,
    loses: "Perd",
    wins: "Gagne",
  },
  {
    en: {
      title: "Meta",
      sub: "The teams, formations and roles that win.",
      matches: { one: "match", other: "matches" } as PluralForms,
      empty: "No matches recorded yet.",
      teamsSub: "Further right: picked more often. Higher: better score (win = 1, draw = ½). The dotted line marks 50 %. Click a team to see its page.",
      teams: "Teams",
      cols: ["Team", "Pick rate", "Score", "Draws", "Goals / match", "Conceded / match", "Supers / match", "Possession", "Forfeits"],
      forfeitTip: "Matches the team left: they are not counted in the other stats on this page",
      pickTip: "Share of picked teams (number of matches in brackets)",
      scoreTip: "Win = 1, draw = ½",
      supersSub: "Score (win = 1, draw = ½): result of the team that used the super, each match counting once per team even if it used it several times.",
      superCols: ["Super", "Uses", "Per match", "Followed by a goal", "Leads to a goal", "Matches", "Score", "Draws"],
      goalTip: (s) => `Share of supers followed by a team goal within ${s} seconds`,
      superGoal: (s, base) =>
        `“Leads to a goal”: the team scores within ${s} seconds of the super (the match log only keeps the minute, so this is an approximation).${base == null ? "" : ` Without a super, a team scores in ${base} % of ${s}-second spells.`}`,
      noSuper: "No supers used.",
      goalsSub: "Where winning shots are taken from, all teams combined (the team attacks to the right). The redder, the more goals; hover a cell for details. “Edge of the box”: up to 30 % of the pitch length; “Long range”: beyond. Own goals have no position.",
      goals: "Goals",
      schemes: "Formations",
      noScheme: "No tactic recorded yet.",
      roles: "Roles",
      noRole: "No roles yet.",
      scorers: "Top scorers",
      shots: (n) => `${n} shots`,
      noGoal: "No goals recorded.",
      matrixSub: "Score of the team in the row against the team in the column (win = 1, draw = ½). Hover a cell for details.",
      matrix: "Team vs team",
      cell: (a, b, w, d, n) => `${a} vs ${b}: ${w} win${w === 1 ? "" : "s"}, ${d} draw${d === 1 ? "" : "s"} in ${n}`,
      loses: "Loses",
      wins: "Wins",
    },
    pl: {
      title: "Meta",
      sub: "Drużyny, ustawienia i role, które wygrywają.",
      matches: { one: "mecz", few: "mecze", many: "meczów", other: "meczu" },
      empty: "Na razie brak zapisanych meczów.",
      teamsSub: "Bardziej w prawo: częściej wybierana. Wyżej: lepszy wynik (zwycięstwo = 1, remis = ½). Przerywana linia oznacza 50 %. Kliknij drużynę, aby zobaczyć jej kartę.",
      teams: "Drużyny",
      cols: ["Drużyna", "Odsetek wyborów", "Wynik", "Remisy", "Gole / mecz", "Stracone / mecz", "Supery / mecz", "Posiadanie piłki", "Walkowery"],
      forfeitTip: "Mecze opuszczone przez drużynę: nie są liczone w pozostałych statystykach na tej stronie",
      pickTip: "Udział wybranych drużyn (liczba meczów w nawiasie)",
      scoreTip: "Zwycięstwo = 1, remis = ½",
      supersSub: "Wynik (zwycięstwo = 1, remis = ½) drużyny, która użyła supera; mecz liczy się raz na drużynę, nawet jeśli użyła go kilka razy.",
      superCols: ["Super", "Użycia", "Na mecz", "Z golem po nim", "Prowadzi do gola", "Mecze", "Wynik", "Remisy"],
      goalTip: (s) => `Odsetek superów, po których drużyna strzeliła gola w ciągu ${s} sekund`,
      superGoal: (s, base) =>
        `„Prowadzi do gola”: drużyna strzela w ciągu ${s} sekund po superze (zapis meczu zawiera tylko minutę, więc to przybliżenie).${base == null ? "" : ` Bez supera drużyna strzela w ${base} % odcinków ${s}-sekundowych.`}`,
      noSuper: "Nie użyto żadnego supera.",
      goalsSub: "Skąd padają zwycięskie strzały, wszystkie drużyny razem (drużyna atakuje w prawo). Im bardziej czerwono, tym więcej goli; najedź na pole, aby zobaczyć szczegóły. „Przed polem karnym”: do 30 % długości boiska; „Z daleka”: dalej. Gole samobójcze nie mają pozycji.",
      goals: "Gole",
      schemes: "Ustawienia",
      noScheme: "Na razie brak zapisanej taktyki.",
      roles: "Role",
      noRole: "Na razie brak ról.",
      scorers: "Najlepsi strzelcy",
      shots: (n) => `strzały: ${n}`,
      noGoal: "Brak zapisanych goli.",
      matrixSub: "Wynik drużyny z wiersza przeciwko drużynie z kolumny (zwycięstwo = 1, remis = ½). Najedź na pole, aby zobaczyć szczegóły.",
      matrix: "Drużyna na drużynę",
      cell: (a, b, w, d, n) => `${a} – ${b}: zwycięstwa ${w}, remisy ${d} na ${n}`,
      loses: "Przegrywa",
      wins: "Wygrywa",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/meta", { title: T[lang].title, description: DESC[lang].meta });
}

export default async function Page({ searchParams }: PageProps<"/[lang]/meta">) {
  const t = T[await getLang()];
  return (
    <div className="space-y-6">
      <div>
        <h1 className="title-game text-4xl">{t.title}</h1>
        <p className="mt-1 text-ink-dim">{t.sub}</p>
      </div>
      <Suspense fallback={<PageSkeleton />}>
        <Meta searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

/** Couleur divergente : rouge (perd) → gris (50 %) → vert (gagne). */
function wrColor(wr: number): string {
  const t = Math.min(1, Math.abs(wr - 50) / 35);
  const hue = wr >= 50 ? "95, 211, 141" : "255, 90, 100";
  return `rgba(${hue}, ${(0.08 + t * 0.55).toFixed(2)})`;
}

async function Meta({ searchParams }: { searchParams: PageProps<"/[lang]/meta">["searchParams"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const sp = await searchParams;
  const kind = parseKind(sp.kind);
  const [{ total, teams, schemes, roles, matchups, scorers, supers, superBase, forfeits }, goalMap] = await Promise.all([getMeta(kind), getShotMap(kind)]);
  // chance de marquer dans un moment de SUPER_GOAL_S secondes sans super, en % (point de comparaison)
  const base = superBase == null ? null : Math.round(100 * superBase);
  const grid = new Map(matchups.map((r) => [`${r.a}-${r.b}`, r]));
  const animals = [...new Set(teams.map((t) => t.animal))].sort((a, b) => a - b);

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <KindTabs base="/meta" kind={kind} />
        <span className="text-sm font-bold text-ink-muted tabular">{count(lang, total, t.matches)}</span>
      </div>

      {!total ? (
        <div className="card"><Empty>{t.empty}</Empty></div>
      ) : (
        <>
          <section className="card p-5">
            <SectionTitle sub={t.teamsSub}>{t.teams}</SectionTitle>
            <TeamScatter
              data={teams.map((tm) => ({
                animal: tm.animal, name: team(tm.animal).name, logo: team(tm.animal).logo,
                pick: pct(tm.n, total * 2), win: score(tm.w, tm.d, tm.n), n: tm.n,
              }))}
            />
            <div className="mt-4 overflow-x-auto">
              <SortTable
                initial={{ col: 1, desc: true }}
                cols={[
                  { label: t.cols[0] }, { label: t.cols[1], num: true, title: t.pickTip },
                  { label: t.cols[2], num: true, title: t.scoreTip }, { label: t.cols[3], num: true },
                  { label: t.cols[4], num: true }, { label: t.cols[5], num: true },
                  { label: t.cols[6], num: true }, { label: t.cols[7], num: true },
                  { label: t.cols[8], num: true, title: t.forfeitTip },
                ]}
                rows={teams.map((tm) => {
                  const wr = score(tm.w, tm.d, tm.n);
                  return {
                    key: tm.animal,
                    values: [team(tm.animal).name, tm.n, wr, tm.d, tm.goals ?? 0, tm.conceded ?? 0, tm.supers, tm.possession, forfeits[tm.animal] ?? 0],
                    classes: [undefined, undefined, `text-right font-extrabold tabular ${wr >= 55 ? "text-win" : wr < 45 ? "text-loss" : "text-draw"}`],
                    cells: [
                      <Link key="t" href={href(lang, kind ? `/meta/${tm.animal}?kind=${kind}` : `/meta/${tm.animal}`)} className="hover:text-gold-300"><TeamTag animal={tm.animal} /></Link>,
                      <span key="p">{pct(tm.n, total * 2)} % <span className="text-ink-dim">({tm.n})</span></span>,
                      `${wr} %`,
                      tm.d,
                      (tm.goals ?? 0).toFixed(2),
                      (tm.conceded ?? 0).toFixed(2),
                      tm.supers == null ? "—" : tm.supers.toFixed(2),
                      tm.possession == null ? "—" : `${tm.possession.toFixed(0)} %`,
                      forfeits[tm.animal] ?? 0,
                    ],
                  };
                })}
              />
            </div>
          </section>

          <section className="card p-5">
            <SectionTitle sub={t.supersSub}>Supers</SectionTitle>
            {supers.length ? (
              <>
                <div className="overflow-x-auto">
                  <SortTable
                    initial={{ col: 4, desc: true }}
                    cols={[
                      { label: t.superCols[0] }, { label: t.superCols[1], num: true }, { label: t.superCols[2], num: true },
                      { label: t.superCols[3], num: true }, { label: t.superCols[4], num: true, title: t.goalTip(SUPER_GOAL_S) },
                      { label: t.superCols[5], num: true }, { label: t.superCols[6], num: true, title: t.scoreTip }, { label: t.superCols[7], num: true },
                    ]}
                    rows={supers.map((s) => {
                      const wr = score(s.w, s.d, s.n);
                      const rate = pct(s.goals, s.uses);
                      const name = SUPERS[lang][s.super_type] ?? `Super ${s.super_type}`;
                      const rateCls = base == null ? "" : rate >= base * 1.5 ? "text-win" : rate < base ? "text-loss" : "text-draw";
                      return {
                        key: s.super_type,
                        values: [name, s.uses, s.uses, s.goals, rate, s.n, wr, s.d],
                        classes: [
                          undefined, undefined, undefined, undefined, `text-right font-extrabold tabular ${rateCls}`, undefined,
                          `text-right font-extrabold tabular ${wr >= 55 ? "text-win" : wr < 45 ? "text-loss" : "text-draw"}`,
                        ],
                        cells: [
                          <span key="s" className="flex items-center gap-2">
                            <Image src={`/img/supers/super_${s.super_type}.png`} alt="" width={48} height={19} className="inline-block" unoptimized />
                            <span className="font-bold">{name}</span>
                          </span>,
                          s.uses,
                          (s.uses / total).toFixed(2),
                          s.goals,
                          `${rate} %`,
                          s.n,
                          `${wr} %`,
                          s.d,
                        ],
                      };
                    })}
                  />
                </div>
                <p className="mt-3 text-xs text-ink-muted">{t.superGoal(SUPER_GOAL_S, base)}</p>
              </>
            ) : (
              <Empty>{t.noSuper}</Empty>
            )}
          </section>

          <section className="card p-5">
            <SectionTitle sub={t.goalsSub}>{t.goals}</SectionTitle>
            <div className="grid items-start gap-6 lg:grid-cols-[1.1fr_1fr]">
              <GoalMap map={goalMap} d={SHOT_D} l={SHOT_L} id="goals-all" />
              <div className="overflow-x-auto"><ZoneTable map={goalMap} /></div>
            </div>
          </section>

          <div className="grid gap-6 lg:grid-cols-3">
            <section className="card p-5">
              <SectionTitle>{t.schemes}</SectionTitle>
              {schemes.length ? (
                <BarList items={schemes.map((s) => ({ key: s.scheme, label: SCHEMES[lang][s.scheme] ?? s.scheme, n: s.n, w: s.w, d: s.d }))} />
              ) : (
                <Empty>{t.noScheme}</Empty>
              )}
            </section>
            <section className="card p-5">
              <SectionTitle>{t.roles}</SectionTitle>
              {roles.length ? (
                <BarList unit="place" items={roles.map((r) => ({ key: r.role, label: ROLES[lang][r.role] ?? r.role, n: r.n, w: r.w, d: r.d }))} />
              ) : (
                <Empty>{t.noRole}</Empty>
              )}
            </section>
            <section className="card p-5">
              <SectionTitle>{t.scorers}</SectionTitle>
              {scorers.length ? (
                <ol className="space-y-1.5">
                  {scorers.map((s, i) => (
                    <li key={`${s.animal}-${s.number}`} className="flex items-center gap-3 rounded-xl px-2 py-1.5 odd:bg-black/15">
                      <span className={`w-5 text-center font-display ${i < 3 ? "text-gold-300" : "text-ink-muted"}`}>{i + 1}</span>
                      <TeamLogo animal={s.animal} size={24} />
                      <span className="min-w-0 flex-1 truncate font-bold">{footballerName(s.animal, s.number)}</span>
                      <span className="text-xs text-ink-muted tabular">{t.shots(s.shots)}</span>
                      <span className="w-10 text-right font-display text-lg tabular text-gold-100">{s.goals}</span>
                    </li>
                  ))}
                </ol>
              ) : (
                <Empty>{t.noGoal}</Empty>
              )}
            </section>
          </div>

          {animals.length > 1 && (
            <section className="card p-5">
              <SectionTitle sub={t.matrixSub}>{t.matrix}</SectionTitle>
              <div className="overflow-x-auto">
                <table className="border-separate border-spacing-0.5 text-xs">
                  <thead>
                    <tr>
                      <th />
                      {animals.map((b) => (
                        <th key={b} className="p-0.5"><Link href={href(lang, `/meta/${b}`)}><TeamLogo animal={b} size={26} className="mx-auto" /></Link></th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {animals.map((a) => (
                      <tr key={a}>
                        <th className="p-0.5 pr-1.5"><Link href={href(lang, `/meta/${a}`)}><TeamLogo animal={a} size={26} /></Link></th>
                        {animals.map((b) => {
                          const c = grid.get(`${a}-${b}`);
                          if (!c) return <td key={b} className="size-9 rounded-md bg-black/15 text-center text-ink-muted">·</td>;
                          const wr = score(c.w, c.d, c.n);
                          return (
                            <td
                              key={b}
                              title={t.cell(team(a).name, team(b).name, c.w, c.d, c.n)}
                              className="size-9 rounded-md text-center font-extrabold tabular text-ink"
                              style={{ background: wrColor(wr) }}
                            >
                              {wr}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mt-3 flex items-center gap-2 text-xs text-ink-muted">
                <span>{t.loses}</span>
                <span className="h-2 w-40 rounded-full" style={{ background: `linear-gradient(90deg, ${wrColor(15)}, ${wrColor(50)}, ${wrColor(85)})` }} />
                <span>{t.wins}</span>
              </div>
            </section>
          )}
        </>
      )}
    </>
  );
}
