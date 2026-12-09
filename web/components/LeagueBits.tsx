// Morceaux partagés des pages de ligues (liste et fiche) : état d'une ligue et nom d'un tour du tableau.
import { dict, type Lang } from "@/lib/i18n";
import { GF, LB, PHASE_LEAGUE, PHASE_OVER, WB, type LeagueState } from "@/lib/league";

export const LT = dict(
  {
    title: "Ligues",
    league: (id: number) => `Ligue n° ${id}`,
    round: (r: number, n: number) => `Journée ${r} sur ${n}`,
    playoffs: "Playoffs",
    over: "Terminée",
    abandoned: "Abandonnée",
    champion: "Champion",
    ai: "IA",
    wbRound: (r: number) => `Tableau des gagnants, tour ${r}`,
    wbSemi: "Demi-finales des gagnants",
    wbFinal: "Finale des gagnants",
    lbRound: (r: number) => `Tableau des perdants, tour ${r}`,
    lbFinal: "Finale des perdants",
    grandFinal: "Grande finale",
    final: "Finale",
  },
  {
    en: {
      title: "Leagues",
      league: (id) => `League #${id}`,
      round: (r, n) => `Matchday ${r} of ${n}`,
      playoffs: "Playoffs",
      over: "Finished",
      abandoned: "Abandoned",
      champion: "Champion",
      ai: "AI",
      wbRound: (r) => `Winners' bracket, round ${r}`,
      wbSemi: "Winners' semi-finals",
      wbFinal: "Winners' final",
      lbRound: (r) => `Losers' bracket, round ${r}`,
      lbFinal: "Losers' final",
      grandFinal: "Grand final",
      final: "Final",
    },
    pl: {
      title: "Ligi",
      league: (id) => `Liga nr ${id}`,
      round: (r, n) => `Kolejka ${r} z ${n}`,
      playoffs: "Play-offy",
      over: "Zakończona",
      abandoned: "Porzucona",
      champion: "Mistrz",
      ai: "SI",
      wbRound: (r) => `Drabinka zwycięzców, runda ${r}`,
      wbSemi: "Półfinały zwycięzców",
      wbFinal: "Finał zwycięzców",
      lbRound: (r) => `Drabinka przegranych, runda ${r}`,
      lbFinal: "Finał przegranych",
      grandFinal: "Wielki finał",
      final: "Finał",
    },
  },
);

export type LeagueStatus = { label: string; tone: "live" | "over" | "dead" };

export function leagueStatus(lg: LeagueState, closed: boolean, lang: Lang): LeagueStatus {
  const t = LT[lang];
  if (lg.phase === PHASE_OVER) return { label: t.over, tone: "over" };
  if (closed) return { label: t.abandoned, tone: "dead" };
  if (lg.phase === PHASE_LEAGUE) return { label: t.round(Math.min(lg.round + 1, lg.rounds), lg.rounds), tone: "live" };
  return { label: t.playoffs, tone: "live" };
}

export function StatusChip({ status }: { status: LeagueStatus }) {
  const cls =
    status.tone === "live"
      ? "border-win/40 bg-win/15 text-win"
      : status.tone === "over"
        ? "border-gold-300/50 bg-gold-300/15 text-gold-100"
        : "border-line bg-black/20 text-ink-muted";
  return <span className={`chip border ${cls}`}>{status.label}</span>;
}

/** Nom d'un groupe du tableau. wbRounds / lbRounds : nombre de tours de chaque tableau ; final : il y a une grande finale. */
export function bracketRoundName(type: number, round: number, wbRounds: number, lbRounds: number, grandFinal: boolean, lang: Lang): string {
  const t = LT[lang];
  if (type === GF) return t.grandFinal;
  if (type === WB) {
    if (!grandFinal && round === wbRounds - 1) return t.final; // deux qualifiés : une simple finale
    if (round === wbRounds - 1) return t.wbFinal;
    if (round === wbRounds - 2) return t.wbSemi;
    return t.wbRound(round + 1);
  }
  if (type === LB && round === lbRounds - 1) return t.lbFinal;
  return t.lbRound(round + 1);
}
