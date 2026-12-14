// Morceaux partagés des pages de tournois (liste et fiche) : état d'un tournoi, nom d'un tour du tableau.
import type { LeagueStatus } from "@/components/LeagueBits";
import { cupRounds, GROUP_ROUNDS, type CupData } from "@/lib/cup";
import { dict, type Lang } from "@/lib/i18n";

export const CT = dict(
  {
    title: "Tournois",
    cup: (code: string) => `Tournoi ${code}`,
    signup: (n: number, size: number) => `Inscriptions ${n} / ${size}`,
    groupRound: (r: number) => `Poules, tour ${r} sur ${GROUP_ROUNDS}`,
    over: "Terminé",
    abandoned: "Annulé",
    champion: "Champion",
    ko: (left: number) => (left === 1 ? "Finale" : left === 2 ? "Demi-finales" : left === 4 ? "Quarts de finale" : `${left * 2}es de finale`),
  },
  {
    en: {
      title: "Tournaments",
      cup: (code) => `Tournament ${code}`,
      signup: (n, size) => `Sign-up ${n} / ${size}`,
      groupRound: (r) => `Groups, round ${r} of ${GROUP_ROUNDS}`,
      over: "Finished",
      abandoned: "Cancelled",
      champion: "Champion",
      ko: (left) => (left === 1 ? "Final" : left === 2 ? "Semi-finals" : left === 4 ? "Quarter-finals" : `Round of ${left * 2}`),
    },
    pl: {
      title: "Turnieje",
      cup: (code) => `Turniej ${code}`,
      signup: (n, size) => `Zapisy ${n} / ${size}`,
      groupRound: (r) => `Grupy, runda ${r} z ${GROUP_ROUNDS}`,
      over: "Zakończony",
      abandoned: "Anulowany",
      champion: "Mistrz",
      ko: (left) => (left === 1 ? "Finał" : left === 2 ? "Półfinały" : left === 4 ? "Ćwierćfinały" : `1/${left} finału`),
    },
  },
);

/** Nom d'un tour du tableau (round : numéro du tour du tournoi, poules comprises). */
export function koRoundName(round: number, rounds: number, lang: Lang): string {
  return CT[lang].ko(1 << (rounds - 1 - round));
}

export function cupStatus(data: CupData, closed: boolean, lang: Lang): LeagueStatus {
  const t = CT[lang];
  const c = data.cup;
  if (c?.over) return { label: t.over, tone: "over" };
  if (closed) return { label: t.abandoned, tone: "dead" };
  if (!c) return { label: t.signup(data.members.length, data.size), tone: "live" };
  if (c.round < GROUP_ROUNDS) return { label: t.groupRound(c.round + 1), tone: "live" };
  return { label: koRoundName(c.round, cupRounds(c), lang), tone: "live" };
}
