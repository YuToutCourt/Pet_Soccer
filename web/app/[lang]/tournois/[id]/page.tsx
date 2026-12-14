import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import AutoRefresh from "@/components/AutoRefresh";
import { CT, cupStatus, koRoundName } from "@/components/CupBits";
import { StatusChip } from "@/components/LeagueBits";
import { PageSkeleton, SectionTitle, TeamLogo } from "@/components/ui";
import {
  cupMatches, cupRounds, DOUBLE, FORFEIT_A, FORFEIT_B, GROUP_ROUNDS, groupLetter, koWinner, PENDING, QUALIFIERS,
  type CupData, type CupMatch,
} from "@/lib/cup";
import { fmtDate, team } from "@/lib/game";
import { dict, href, type Lang } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { DESC, pageMeta } from "@/lib/seo";
import { getCup, type CupGame } from "@/lib/queries";

const T = dict(
  {
    created: (d: string) => `Créé le ${d}`,
    finished: (d: string) => `terminé le ${d}`,
    rules: (delay: number, half: number) =>
      `${delay ? `${delay} min par tour` : "Pas de délai"} · mi-temps de ${half} min · partie classée (Elo)`,
    signup: "Inscrits",
    signupSub: (size: number) => `Le créateur lance le tournoi quand les ${size} places sont prises. Les poules sont tirées par chapeaux d'Elo.`,
    owner: "créateur",
    groups: "Poules",
    groupsSub: "Les 2 premiers de chaque poule vont dans le tableau. Victoire : 3 points, nul : 1. À égalité : différence de buts, buts marqués, puis les matchs entre les joueurs à égalité, puis tirage au sort.",
    group: (g: string) => `Poule ${g}`,
    head: ["Joueur", "J", "G", "N", "P", "Buts", "Diff.", "Pts"],
    headTip: ["", "Joués", "Gagnés", "Nuls", "Perdus", "Marqués : encaissés", "Différence de buts", "Points"],
    bracket: "Tableau",
    bracketSub: "Élimination directe, but en or en cas d'égalité. 1er A contre 2e B : les deux premiers d'une poule ne se retrouvent qu'en finale.",
    seed: (place: number, g: string) => `${place}${g}`,
    calendar: "Matchs",
    calendarSub: "Chaque joueur choisit son équipe avant chaque match. Sans match joué à la fin du délai : défaite 3-0 de celui qui ne s'est pas présenté.",
    round: (r: number) => `Poules, tour ${r}`,
    current: "en cours",
    forfeit: "forfait",
    both: "double forfait",
    left: "parti",
  },
  {
    en: {
      created: (d) => `Created ${d}`,
      finished: (d) => `finished ${d}`,
      rules: (delay, half) => `${delay ? `${delay} min per round` : "No time limit"} · ${half} min halves · ranked (Elo)`,
      signup: "Players",
      signupSub: (size) => `The creator starts the tournament once all ${size} places are taken. Groups are drawn from Elo pots.`,
      owner: "creator",
      groups: "Groups",
      groupsSub: "The top 2 of each group go to the bracket. Win: 3 points, draw: 1. Ties: goal difference, goals scored, then the matches between the tied players, then a draw of lots.",
      group: (g) => `Group ${g}`,
      head: ["Player", "P", "W", "D", "L", "Goals", "GD", "Pts"],
      headTip: ["", "Played", "Won", "Drawn", "Lost", "Scored : conceded", "Goal difference", "Points"],
      bracket: "Bracket",
      bracketSub: "Single elimination, golden goal on a draw. 1st A meets 2nd B: the top two of a group can only meet again in the final.",
      seed: (place, g) => `${place}${g}`,
      calendar: "Matches",
      calendarSub: "Each player picks a team before every match. No match played by the deadline: a 3-0 loss for whoever did not show up.",
      round: (r) => `Groups, round ${r}`,
      current: "in progress",
      forfeit: "forfeit",
      both: "double forfeit",
      left: "left",
    },
    pl: {
      created: (d) => `Utworzony ${d}`,
      finished: (d) => `koniec ${d}`,
      rules: (delay, half) => `${delay ? `${delay} min na rundę` : "Bez limitu czasu"} · połowy po ${half} min · mecz rankingowy (Elo)`,
      signup: "Zapisani",
      signupSub: (size) => `Twórca rozpoczyna turniej, gdy zajętych jest wszystkie ${size} miejsc. Grupy losowane z koszyków Elo.`,
      owner: "twórca",
      groups: "Grupy",
      groupsSub: "Dwóch najlepszych z każdej grupy awansuje do drabinki. Zwycięstwo: 3 pkt, remis: 1. Przy równej liczbie: różnica goli, gole strzelone, potem mecze między nimi, potem losowanie.",
      group: (g) => `Grupa ${g}`,
      head: ["Gracz", "M", "Z", "R", "P", "Gole", "Różn.", "Pkt"],
      headTip: ["", "Mecze", "Zwycięstwa", "Remisy", "Porażki", "Strzelone : stracone", "Różnica goli", "Punkty"],
      bracket: "Drabinka",
      bracketSub: "Pojedyncza eliminacja, złoty gol przy remisie. 1. z A gra z 2. z B: dwóch najlepszych z grupy może spotkać się ponownie tylko w finale.",
      seed: (place, g) => `${place}${g}`,
      calendar: "Mecze",
      calendarSub: "Każdy gracz wybiera drużynę przed każdym meczem. Brak meczu w terminie: porażka 0-3 tego, kto się nie stawił.",
      round: (r) => `Grupy, runda ${r}`,
      current: "w toku",
      forfeit: "walkower",
      both: "podwójny walkower",
      left: "odszedł",
    },
  },
);

/** Premier tour du tableau (cup.py FIRST_KO) : ((place, poule), (place, poule)), places comptées à partir de 0. */
const FIRST_KO: Record<number, [[number, number], [number, number]][]> = {
  1: [[[0, 0], [1, 0]]],
  2: [[[0, 0], [1, 1]], [[0, 1], [1, 0]]],
  4: [[[0, 0], [1, 1]], [[0, 2], [1, 3]], [[0, 1], [1, 0]], [[0, 3], [1, 2]]],
};

export async function generateMetadata({ params }: PageProps<"/[lang]/tournois/[id]">): Promise<Metadata> {
  const lang = await getLang();
  const { id } = await params;
  const row = /^\d+$/.test(id) ? await getCup(Number(id)) : null;
  return pageMeta(lang, `/tournois/${id}`, { title: row ? CT[lang].cup(row.code) : CT[lang].title, description: DESC[lang].tournois });
}

export default function Page({ params }: PageProps<"/[lang]/tournois/[id]">) {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <Detail params={params} />
    </Suspense>
  );
}

type Games = Map<number, CupGame>;

async function Detail({ params }: { params: PageProps<"/[lang]/tournois/[id]">["params"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const ct = CT[lang];
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  const row = await getCup(Number(id));
  if (!row) notFound();
  const d = row.data;
  const c = d.cup;
  const status = cupStatus(d, row.closed, lang);
  const champion = c && c.champion >= 0 ? c.champion : null;
  const live = !row.closed && !c?.over;

  return (
    <div className="space-y-6">
      {live && <AutoRefresh every={15000} />}
      <section className="card relative overflow-hidden p-6">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <h1 className="title-game text-4xl">{ct.cup(row.code)}</h1>
          <StatusChip status={status} />
        </div>
        <p className="mt-1 text-sm text-ink-muted">
          {t.created(fmtDate(d.created, lang))}
          {d.over_at > 0 && <> · {t.finished(fmtDate(d.over_at, lang))}</>}
        </p>
        <p className="mt-1 text-sm text-ink-dim">{t.rules(d.settings.delay, d.settings.half)}</p>
        {champion != null && (
          <div className="mt-4 flex items-center gap-4 rounded-2xl border border-gold-300/40 bg-gold-300/10 px-4 py-3">
            <span className="text-4xl" aria-hidden>🏆</span>
            <div>
              <div className="label">{ct.champion}</div>
              <div className="font-display text-2xl text-gold-100"><Player d={d} i={champion} lang={lang} /></div>
            </div>
          </div>
        )}
      </section>

      {!c ? (
        <section className="card p-5">
          <SectionTitle sub={t.signupSub(d.size)}>{t.signup} ({d.members.length} / {d.size})</SectionTitle>
          <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {d.members.map((m, i) => (
              <li key={m.player_id} className="rounded-xl border border-line bg-black/20 px-3 py-2">
                <Player d={d} i={i} lang={lang} />
                <span className="ml-2 text-xs text-ink-muted">{m.elo} Elo{m.player_id === d.owner ? ` · ${t.owner}` : ""}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : (
        <>
          <section className="card p-5">
            <SectionTitle sub={t.bracketSub}>{t.bracket}</SectionTitle>
            <Bracket d={d} games={row.games} lang={lang} />
          </section>
          <Groups d={d} lang={lang} />
          <Calendar d={d} games={row.games} lang={lang} />
        </>
      )}
    </div>
  );
}

function Player({ d, i, lang, className = "" }: { d: CupData; i: number; lang: Lang; className?: string }) {
  const m = d.members[i];
  if (!m) return <span className="text-ink-muted">?</span>;
  const gone = d.cup?.left.includes(i) ?? m.left;
  return (
    <Link
      href={href(lang, `/player/${m.player_id}`)}
      title={gone ? T[lang].left : undefined}
      className={`font-bold hover:text-gold-300 ${gone ? "text-ink-muted line-through" : ""} ${className}`}
    >
      {m.name}
    </Link>
  );
}

function Groups({ d, lang }: { d: CupData; lang: Lang }) {
  const t = T[lang];
  const c = d.cup!;
  const done = c.round >= GROUP_ROUNDS;
  return (
    <section className="card p-5">
      <SectionTitle sub={t.groupsSub}>{t.groups}</SectionTitle>
      <div className="grid gap-4 lg:grid-cols-2">
        {(d.table ?? []).map((rows, g) => (
          <div key={g} className="overflow-x-auto rounded-2xl border border-line bg-black/15">
            <div className="border-b border-line px-4 py-2 font-display text-lg">{t.group(groupLetter(g))}</div>
            <table className="data-table whitespace-nowrap">
              <thead>
                <tr>
                  <th className="w-8 text-center">#</th>
                  {t.head.map((h, i) => (
                    <th key={h} title={t.headTip[i] || undefined} className={i >= 1 ? "text-right" : ""}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((s, rank) => {
                  const diff = s.gf - s.ga;
                  const q = rank < QUALIFIERS;
                  return (
                    <tr key={s.player}>
                      <td className={`text-center font-display text-lg tabular ${q ? (done ? "text-win" : "text-ink") : "text-ink-muted"}`}>{rank + 1}</td>
                      <td><Player d={d} i={s.player} lang={lang} /></td>
                      <td className="text-right tabular">{s.played}</td>
                      <td className="text-right tabular">{s.won}</td>
                      <td className="text-right tabular">{s.drawn}</td>
                      <td className="text-right tabular">{s.lost}</td>
                      <td className="text-right tabular">{s.gf}:{s.ga}</td>
                      <td className={`text-right tabular ${diff > 0 ? "text-win" : diff < 0 ? "text-loss" : "text-ink-muted"}`}>{diff > 0 ? `+${diff}` : diff}</td>
                      <td className="text-right font-display text-lg tabular text-gold-100">{s.pts}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </section>
  );
}

/** Une place d'un match : joueur connu, ou la place de poule qui y mènera (« 1A »), ou à venir. */
type Slot = { player: number } | { seed: string } | null;

function Bracket({ d, games, lang }: { d: CupData; games: Games; lang: Lang }) {
  const t = T[lang];
  const c = d.cup!;
  const rounds = cupRounds(c);
  const all = cupMatches(c);
  const nGroups = c.groups.length;
  const cols: { round: number; cells: { m: CupMatch | null; a: Slot; b: Slot }[] }[] = [];
  for (let r = GROUP_ROUNDS; r < rounds; r++) {
    const size = 1 << (rounds - 1 - r);
    const ms = all.filter((m) => m.round === r);
    const cells = Array.from({ length: size }, (_, x) => {
      const m = ms[x] ?? null;
      if (m) return { m, a: { player: m.a }, b: { player: m.b } };
      if (r === GROUP_ROUNDS) {
        // tableau pas encore tiré : les places de poule qui y mènent, avec le joueur qui les occupe aujourd'hui
        const [[pa, ga], [pb, gb]] = FIRST_KO[nGroups][x];
        const slot = (p: number, g: number): Slot => ({ seed: t.seed(p + 1, groupLetter(g)) + (d.table?.[g]?.[p] ? ` ${d.members[d.table[g][p].player]?.name ?? ""}` : "") });
        return { m: null, a: slot(pa, ga), b: slot(pb, gb) };
      }
      // vainqueurs des deux matchs du tour d'avant, s'ils sont connus
      const prev = all.filter((p) => p.round === r - 1);
      const w = (k: number): Slot => (prev[k] && koWinner(prev[k]) >= 0 ? { player: koWinner(prev[k]) } : null);
      return { m: null, a: w(2 * x), b: w(2 * x + 1) };
    });
    cols.push({ round: r, cells });
  }
  return (
    <div className="overflow-x-auto pb-2">
      <div className="flex min-w-max gap-6">
        {cols.map((col) => (
          <div key={col.round} className="flex w-56 flex-col">
            <div className={`mb-3 text-center label ${c.round === col.round && !c.over ? "text-win" : ""}`}>{koRoundName(col.round, rounds, lang)}</div>
            <div className="flex flex-1 flex-col justify-around gap-3">
              {col.cells.map((cell, x) => (
                <BracketCell key={x} d={d} cell={cell} game={cell.m ? games.get(cell.m.key) : undefined} lang={lang} />
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function BracketCell({ d, cell, game, lang }: { d: CupData; cell: { m: CupMatch | null; a: Slot; b: Slot }; game: CupGame | undefined; lang: Lang }) {
  const t = T[lang];
  const m = cell.m;
  const winner = m ? koWinner(m) : -1;
  const line = (slot: Slot, side: 0 | 1) => {
    const goals = m && m.state !== PENDING && m.state !== DOUBLE ? (side === 0 ? m.ga : m.gb) : null;
    const animal = game ? (side === 0 ? game.a : game.b) : null;
    const forfeit = m && ((side === 0 && (m.state === FORFEIT_A || m.state === DOUBLE)) || (side === 1 && (m.state === FORFEIT_B || m.state === DOUBLE)));
    const won = slot && "player" in slot && slot.player >= 0 && slot.player === winner;
    return (
      <div className={`flex items-center gap-2 px-3 py-1.5 ${won ? "bg-gold-300/10" : ""}`}>
        {animal != null ? <TeamLogo animal={animal} size={20} className="shrink-0" /> : <span className="size-5 shrink-0" />}
        <span className={`min-w-0 flex-1 truncate text-sm ${won ? "text-gold-100" : ""}`}>
          {slot == null ? (
            <span className="text-ink-muted">—</span>
          ) : "seed" in slot ? (
            <span className="text-ink-muted">{slot.seed}</span>
          ) : slot.player < 0 ? (
            <span className="text-ink-muted">—</span>
          ) : (
            // pas de lien vers le joueur : la case entière mène au match (pas de lien dans un lien)
            <span className={`font-bold ${d.cup?.left.includes(slot.player) ? "text-ink-muted line-through" : ""}`}>{d.members[slot.player]?.name ?? "?"}</span>
          )}
        </span>
        <span className="w-8 shrink-0 text-right font-display tabular">
          {forfeit ? <span className="text-xs text-loss">{t.forfeit}</span> : goals ?? ""}
        </span>
      </div>
    );
  };
  const body = (
    <div className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-black/25">
      {line(cell.a, 0)}
      {line(cell.b, 1)}
    </div>
  );
  return game ? (
    <Link href={href(lang, `/match/${game.id}`)} className="block transition hover:-translate-y-0.5">{body}</Link>
  ) : (
    body
  );
}

function Calendar({ d, games, lang }: { d: CupData; games: Games; lang: Lang }) {
  const t = T[lang];
  const c = d.cup!;
  const rounds = cupRounds(c);
  const all = cupMatches(c);
  return (
    <section className="card p-5">
      <SectionTitle sub={t.calendarSub}>{t.calendar}</SectionTitle>
      <div className="space-y-2">
        {Array.from({ length: Math.min(c.round + 1, rounds) }, (_, r) => r).reverse().map((r) => {
          const now = r === c.round && !c.over;
          const ms = all.filter((m) => m.round === r);
          return (
            <details key={r} open={now} className="group rounded-2xl border border-line bg-black/15">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-2.5 font-bold">
                <span>
                  {r < GROUP_ROUNDS ? t.round(r + 1) : koRoundName(r, rounds, lang)}
                  {now && <span className="ml-2 text-xs font-bold text-win">{t.current}</span>}
                </span>
                <span className="text-ink-muted transition group-open:rotate-90" aria-hidden>›</span>
              </summary>
              <ul className="divide-y divide-line border-t border-line">
                {ms.map((m) => (
                  <li key={m.key}>
                    <Fixture d={d} m={m} game={games.get(m.key)} lang={lang} />
                  </li>
                ))}
              </ul>
            </details>
          );
        })}
      </div>
    </section>
  );
}

function Fixture({ d, m, game, lang }: { d: CupData; m: CupMatch; game: CupGame | undefined; lang: Lang }) {
  const t = T[lang];
  const ko = m.group < 0;
  const counted = m.state !== PENDING && m.state !== DOUBLE;
  const win = ko ? koWinner(m) : counted && m.ga !== m.gb ? (m.ga > m.gb ? m.a : m.b) : -1;
  const side = (i: number, animal: number | null, right: boolean) => (
    <span className={`flex min-w-0 flex-1 items-center gap-2 ${right ? "" : "flex-row-reverse text-right"}`}>
      {animal != null && <TeamLogo animal={animal} size={24} className="shrink-0" />}
      <span className="min-w-0">
        <span className={`block truncate text-sm ${win === i ? "font-extrabold" : ""}`}><Player d={d} i={i} lang={lang} /></span>
        {animal != null && <span className="block truncate text-xs text-ink-muted">{team(animal).name}</span>}
      </span>
    </span>
  );
  const score = m.state === PENDING ? "–" : m.state === DOUBLE ? t.both : `${m.ga}–${m.gb}`;
  const forfeit = m.state === FORFEIT_A || m.state === FORFEIT_B;
  return (
    <div className="flex items-center gap-3 px-4 py-2">
      {ko ? null : <span className="w-6 shrink-0 text-center font-display text-ink-muted">{groupLetter(m.group)}</span>}
      {side(m.a, game?.a ?? null, false)}
      <span className="flex w-24 shrink-0 flex-col items-center">
        {game ? (
          <Link href={href(lang, `/match/${game.id}`)} className="w-full rounded-lg bg-black/25 py-0.5 text-center font-display text-lg tabular text-ball hover:text-gold-300">
            {score}
          </Link>
        ) : (
          <span className={`text-center font-display ${m.state === DOUBLE ? "text-xs text-loss" : `text-lg tabular ${m.state === PENDING ? "text-ink-muted" : ""}`}`}>{score}</span>
        )}
        {forfeit && <span className="text-[0.7rem] text-loss">{t.forfeit}</span>}
      </span>
      {side(m.b, game?.b ?? null, true)}
    </div>
  );
}

