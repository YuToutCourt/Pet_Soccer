import type { Metadata } from "next";
import Link from "next/link";
import { Tagged } from "@/components/Tagged";
import { redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { Crown } from "lucide-react";
import { Empty, PageSkeleton, RankBadge, SoloRank, TeamLogo, TeamTag, WLBar } from "@/components/ui";
import PlayerSearch from "@/components/PlayerSearch";
import { fmtAgo, nowSec, rankImg, rankName, RANKS, score, STREAK_MIN, tierOf, type Rank } from "@/lib/game";
import { count, dict, href as langHref, type Lang, type PluralForms } from "@/lib/i18n";
import { DESC, pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { getLeaderboard, getRankCounts, type LeaderRow } from "@/lib/queries";

const T = dict(
  {
    title: "Classement Elo",
    sub: "Les matchs classés en partie rapide font monter ou descendre ton Elo.",
    soloTitle: "Classement solo",
    soloSub: "L'Elo contre l'IA, gagné dans le jeu hors ligne. Tous les joueurs qui ont joué au moins un match solo.",
    modes: { ranked: "Classé", solo: "Solo" },
    modeNav: "Type de classement",
    emptySolo: "Aucun joueur avec un rang solo pour le moment.",
    filter: "Filtrer par rang",
    all: "Tous",
    players: { one: "joueur", other: "joueurs" } as PluralForms,
    matches: { one: "match", other: "matchs" } as PluralForms,
    emptyBoth: (r: string, q: string) => `Aucun joueur ${r} trouvé pour « ${q} ».`,
    emptyQuery: (q: string) => `Aucun joueur trouvé pour « ${q} ».`,
    emptyRank: (r: string) => `Aucun joueur ${r} pour le moment.`,
    empty: "Aucun joueur classé pour le moment.",
    clear: (q: string) => `Effacer « ${q} »`,
    head: ["Joueur", "Équipe favorite", "Elo", "V / N / D", "Score"],
    scoreTip: "Une victoire compte 1, un nul ½",
    seen: "vu",
    peak: "pic",
    wdl: ["V", "N", "D"],
    streak: (n: number) => `${n} victoires d'affilée en classé`,
  },
  {
    en: {
      title: "Elo ladder",
      sub: "Ranked quick matches make your Elo go up or down.",
      soloTitle: "Solo ladder",
      soloSub: "Elo against the AI, earned in the offline game. Every player with at least one solo match.",
      modes: { ranked: "Ranked", solo: "Solo" },
      modeNav: "Ladder type",
      emptySolo: "No players with a solo rank yet.",
      filter: "Filter by rank",
      all: "All",
      players: { one: "player", other: "players" } as PluralForms,
      matches: { one: "match", other: "matches" } as PluralForms,
      emptyBoth: (r, q) => `No ${r} player found for “${q}”.`,
      emptyQuery: (q) => `No player found for “${q}”.`,
      emptyRank: (r) => `No ${r} players yet.`,
      empty: "No ranked players yet.",
      clear: (q) => `Clear “${q}”`,
      head: ["Player", "Favourite team", "Elo", "W / D / L", "Score"],
      scoreTip: "A win counts 1, a draw ½",
      seen: "seen",
      peak: "peak",
      wdl: ["W", "D", "L"],
      streak: (n) => `${n} ranked wins in a row`,
    },
    pl: {
      title: "Ranking Elo",
      sub: "Mecze rankingowe w szybkiej grze podnoszą albo obniżają twoje Elo.",
      soloTitle: "Ranking solo",
      soloSub: "Elo przeciwko SI, zdobywane w grze offline. Wszyscy gracze, którzy rozegrali choć jeden mecz solo.",
      modes: { ranked: "Ranking", solo: "Solo" },
      modeNav: "Rodzaj rankingu",
      emptySolo: "Na razie brak graczy z rangą solo.",
      filter: "Filtruj według rangi",
      all: "Wszyscy",
      players: { one: "gracz", few: "graczy", many: "graczy", other: "gracza" },
      matches: { one: "mecz", few: "mecze", many: "meczów", other: "meczu" },
      emptyBoth: (r, q) => `Brak graczy z rangą ${r} dla „${q}”.`,
      emptyQuery: (q) => `Nie znaleziono gracza dla „${q}”.`,
      emptyRank: (r) => `Na razie brak graczy z rangą ${r}.`,
      empty: "Nie ma jeszcze graczy w rankingu.",
      clear: (q) => `Wyczyść „${q}”`,
      head: ["Gracz", "Ulubiona drużyna", "Elo", "Z / R / P", "Wynik"],
      scoreTip: "Zwycięstwo liczy się jako 1, remis jako ½",
      seen: "widziany",
      peak: "szczyt",
      wdl: ["Z", "R", "P"],
      streak: (n) => `${n} zwycięstw z rzędu w rankingu`,
    },
  },
);

function isSolo(sp: Record<string, string | string[] | undefined>) {
  return sp.mode === "solo";
}

// titre fixe : lire searchParams ici empêcherait le prérendu de la page (Cache Components)
export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/classement", { title: T[lang].title, description: DESC[lang].classement });
}

export default async function Page({ searchParams }: PageProps<"/[lang]/classement">) {
  const lang = await getLang();
  return (
    <div className="space-y-6">
      {/* searchParams ne se lit que sous un <Suspense> ; en attendant, l'en-tête du classement en ligne */}
      <Suspense fallback={<Header lang={lang} query="" solo={false} />}>
        <ModeHeader searchParams={searchParams} lang={lang} />
      </Suspense>
      <Suspense fallback={<PageSkeleton />}>
        <Leaderboard searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function ModeHeader({ searchParams, lang }: { searchParams: PageProps<"/[lang]/classement">["searchParams"]; lang: Lang }) {
  const sp = await searchParams;
  return <Header lang={lang} query={(typeof sp.q === "string" ? sp.q : "").trim()} solo={isSolo(sp)} />;
}

function Header({ lang, query, solo }: { lang: Lang; query: string; solo: boolean }) {
  const t = T[lang];
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="title-game text-4xl">{solo ? t.soloTitle : t.title}</h1>
        <p className="mt-1 text-ink-dim">{solo ? t.soloSub : t.sub}</p>
      </div>
      <ModeTabs lang={lang} query={query} solo={solo} />
    </div>
  );
}

/** Onglets Classé / Solo. Le filtre de rang est oublié en changeant : les rangs n'ont pas les mêmes joueurs. */
function ModeTabs({ lang, query, solo }: { lang: Lang; query: string; solo: boolean }) {
  const t = T[lang];
  return (
    <nav aria-label={t.modeNav} className="flex rounded-full border border-line bg-black/30 p-1">
      {([false, true] as const).map((s) => (
        <Link
          key={String(s)}
          href={href(lang, query, null, s)}
          aria-current={s === solo ? "page" : undefined}
          className={`rounded-full px-4 py-1.5 text-sm font-extrabold transition ${s === solo ? "bg-gold-300 text-black" : "text-ink-dim hover:text-ink"}`}
        >
          {s ? t.modes.solo : t.modes.ranked}
        </Link>
      ))}
    </nav>
  );
}

/** [min, max[ d'Elo d'un rang (RANKS va du plus haut au plus bas). */
function rankRange(r: Rank): [number, number] {
  const i = RANKS.indexOf(r);
  return [r.min, i > 0 ? RANKS[i - 1].min : 2147483647];
}

function href(lang: Lang, query: string, rank: string | null, solo: boolean) {
  const p = new URLSearchParams();
  if (solo) p.set("mode", "solo");
  if (query) p.set("q", query);
  if (rank) p.set("rang", rank);
  const s = p.toString();
  const base = langHref(lang, "/classement");
  return s ? `${base}?${s}` : base;
}

/** Filtre par rang : une pastille par rang, du plus bas au plus haut, avec son nombre de joueurs. */
function RankFilter({ lang, query, current, counts, solo }: { lang: Lang; query: string; current: Rank | null; counts: Record<string, number>; solo: boolean }) {
  const t = T[lang];
  return (
    <nav aria-label={t.filter} className="flex flex-wrap gap-1.5">
      <Link
        href={href(lang, query, null, solo)}
        aria-current={current == null ? "true" : undefined}
        className={`flex h-[30px] items-center rounded-full border px-3 text-xs font-bold transition ${current == null ? "border-gold-300 bg-gold-300/15 text-gold-100" : "border-line bg-black/20 text-ink-dim hover:border-line-strong hover:text-ink"}`}
      >
        {t.all}
      </Link>
      {[...RANKS].reverse().map((r) => {
        const on = current?.name === r.name;
        const n = counts[r.name] ?? 0;
        return (
          <Link
            key={r.name}
            href={href(lang, query, on ? null : r.name, solo)}
            aria-current={on ? "true" : undefined}
            title={`${rankName(r, lang)} : ${r.min}+ Elo, ${count(lang, n, t.players)}`}
            className={`flex items-center gap-1.5 rounded-full border py-0.5 pl-0.5 pr-2.5 text-xs font-bold transition ${on ? "bg-black/40 text-ink" : "border-line bg-black/20 text-ink-dim hover:border-line-strong hover:text-ink"} ${n === 0 && !on ? "opacity-50" : ""}`}
            style={on ? { borderColor: r.color } : undefined}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={rankImg(r.badge, lang)} alt="" width={22} height={22} className="rounded-full" />
            <span style={on ? { color: r.color } : undefined}>{rankName(r, lang)}</span>
            <span className="tabular text-ink-muted">{n}</span>
          </Link>
        );
      })}
    </nav>
  );
}

async function Leaderboard({ searchParams }: { searchParams: PageProps<"/[lang]/classement">["searchParams"] }) {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const sp = await searchParams;
  const query = (typeof sp.q === "string" ? sp.q : "").trim();
  const rank = RANKS.find((r) => r.name === sp.rang) ?? null;
  const solo = isSolo(sp);
  const [players, counts] = await Promise.all([getLeaderboard(query, rank ? rankRange(rank) : null, 200, solo), getRankCounts(solo)]);
  if (query && !rank && players.length === 1) redirect(langHref(lang, `/player/${players[0].id}`));
  const now = nowSec();
  const podium = !query && !rank && players.length >= 3 ? players.slice(0, 3) : [];
  const rn = rank ? rankName(rank, lang) : "";
  const empty = query && rank ? t.emptyBoth(rn, query) : query ? t.emptyQuery(query) : rank ? t.emptyRank(rn) : solo ? t.emptySolo : t.empty;

  return (
    <>
      {podium.length > 0 && <Podium players={podium} lang={lang} />}

      <div className="card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
          <PlayerSearch key={query} variant="filter" defaultValue={query} rank={rank?.name ?? null} solo={solo} />
          {query && (
            <Link href={href(lang, "", rank?.name ?? null, solo)} className="text-sm font-bold text-ink-dim hover:text-gold-300">
              {t.clear(query)}
            </Link>
          )}
        </div>
        <div className="border-b border-line px-5 py-3">
          <RankFilter lang={lang} query={query} current={rank} counts={counts} solo={solo} />
        </div>
        {players.length === 0 ? (
          <Empty>{empty}</Empty>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th className="w-12 text-center">#</th>
                  <th>{t.head[0]}</th>
                  <th className="hidden md:table-cell">{t.head[1]}</th>
                  <th>{t.head[2]}</th>
                  <th className="hidden sm:table-cell">{t.head[3]}</th>
                  <th className="text-right" title={t.scoreTip}>{t.head[4]}</th>
                </tr>
              </thead>
              <tbody>
                {players.map((p) => (
                  <Row key={p.id} p={p} pos={p.pos} now={now} lang={lang} solo={solo} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}

function Row({ p, pos, now, lang, solo }: { p: LeaderRow; pos: number; now: number; lang: Lang; solo: boolean }) {
  const tr = T[lang];
  const t = tierOf(p.elo, lang);
  const r = t.rank;
  const medal = pos === 1 ? "text-gold-300" : pos === 2 ? "text-[#d6d6d6]" : pos === 3 ? "text-[#cd7f32]" : "text-ink-muted";
  return (
    <tr>
      <td className={`text-center font-display text-lg tabular ${medal}`}>{pos}</td>
      <td>
        <div className="flex items-center gap-3">
          <RankBadge elo={p.elo} lang={lang} size={34} />
          <div className="min-w-0">
            <Link href={langHref(lang, `/player/${p.id}`)} className="font-bold text-ink hover:text-gold-300"><Tagged name={p.name} tag={p.tag} /></Link>
            {p.streak >= STREAK_MIN && (
              <span className="ml-2 whitespace-nowrap text-xs font-extrabold text-orange-300 tabular" title={tr.streak(p.streak)}>
                🔥 {p.streak}
              </span>
            )}
            <div className="text-xs text-ink-muted">
              <span style={{ color: r.color }}>{t.label}</span> · {tr.seen} {fmtAgo(p.last_seen, now, lang)}
              {p.alt_elo != null && p.alt_games > 0 && (
                // sur téléphone, l'autre rang passe sur sa propre ligne au lieu de couper la ligne au hasard
                <>
                  <span className="hidden sm:inline"> · </span>
                  <span className="mt-0.5 block sm:mt-0 sm:inline">
                    <SoloRank elo={p.alt_elo} games={p.alt_games} lang={lang} size={14} online={solo} />
                  </span>
                </>
              )}
            </div>
          </div>
        </div>
      </td>
      <td className="hidden md:table-cell"><TeamTag animal={p.team} /></td>
      <td>
        <span className="font-display text-xl tabular">{p.elo}</span>
        {p.peak > p.elo && <div className="text-[0.7rem] text-ink-muted tabular">{tr.peak} {p.peak}</div>}
      </td>
      <td className="hidden sm:table-cell"><WLBar w={p.wins} d={p.draws} l={p.losses} /></td>
      <td className="text-right">
        <span className="font-extrabold tabular text-ink">{score(p.wins, p.draws, p.games)} %</span>
        <div className="text-xs text-ink-muted tabular">{count(lang, p.games, tr.matches)}</div>
      </td>
    </tr>
  );
}

function Podium({ players, lang }: { players: LeaderRow[]; lang: Lang }) {
  const [w, d, l] = T[lang].wdl;
  // ordre d'affichage : 2e, 1er, 3e
  const order = [players[1], players[0], players[2]];
  const heights = ["sm:mt-8", "", "sm:mt-12"];
  const rings = ["#d6d6d6", "var(--gold-300)", "#cd7f32"];
  const positions = [2, 1, 3];
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {order.map((p, i) => (
        <Link
          key={p.id}
          href={langHref(lang, `/player/${p.id}`)}
          className={`card group relative flex flex-col items-center px-4 pb-5 pt-7 text-center transition hover:-translate-y-1 ${heights[i]} ${positions[i] === 1 ? "order-first sm:order-none" : ""}`}
          style={{ borderColor: `color-mix(in srgb, ${rings[i]} 45%, transparent)` }}
        >
          {positions[i] === 1 && <Crown className="absolute -top-4 size-8 fill-gold-300 text-gold-700 drop-shadow" aria-hidden />}
          <span className="absolute left-4 top-3 font-display text-3xl" style={{ color: rings[i] }}>{positions[i]}</span>
          <div className="relative">
            <RankBadge elo={p.elo} lang={lang} size={positions[i] === 1 ? 84 : 68} />
            <span className="absolute -bottom-1 -right-2"><TeamLogo animal={p.team} size={30} /></span>
          </div>
          <div className="mt-3 max-w-full truncate font-display text-2xl group-hover:text-gold-100"><Tagged name={p.name} tag={p.tag} /></div>
          <div className="font-display text-3xl tabular" style={{ color: rings[i] }}>{p.elo}</div>
          <div className="mt-1 text-xs font-bold text-ink-muted tabular">
            {p.wins} {w} · {p.draws} {d} · {p.losses} {l}
          </div>
          {p.streak >= STREAK_MIN && (
            <div className="mt-1 text-xs font-extrabold text-orange-300 tabular" title={T[lang].streak(p.streak)}>🔥 {p.streak}</div>
          )}
        </Link>
      ))}
    </div>
  );
}
