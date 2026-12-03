// Briques du direct (pages /direct) : pastille de minute, carte d'un match en cours, fil des actions.
import Link from "next/link";
import { Tagged } from "@/components/Tagged";
import { TeamLogo } from "@/components/ui";
import { fmtName, footballerName, KINDS, SHOT_RESULTS, SUPERS, team } from "@/lib/game";
import { count, dict, href, type Lang, type PluralForms } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import type { LiveRow } from "@/lib/queries";

const T = dict(
  {
    void: "Annulé",
    forfeit: "Forfait",
    ended: "Terminé",
    playing: "En cours",
    golden: "But en or",
    live: "Direct",
    goal: (who: string) => `But de ${who}`,
    ownGoal: (who: string | null) => (who ? `But contre son camp de ${who}` : "But contre son camp"),
    shotRes: { saved: "arrêté", blocked: "contré", missed: "à côté" } as Record<string, string>,
    shot: (who: string | null, res: string) => (who ? `Tir de ${who}, ${res}` : `Tir ${res}`),
    vs: (a: string, b: string) => `Direct ${a} contre ${b}`,
    lastGoal: "dernier but",
    spectators: { one: "spectateur en jeu", other: "spectateurs en jeu" } as PluralForms,
  },
  {
    en: {
      void: "Void",
      forfeit: "Forfeit",
      ended: "Full time",
      playing: "In progress",
      golden: "Golden goal",
      live: "Live",
      goal: (who) => `Goal by ${who}`,
      ownGoal: (who) => (who ? `Own goal by ${who}` : "Own goal"),
      shotRes: { saved: "saved", blocked: "blocked", missed: "missed" },
      shot: (who, res) => (who ? `Shot by ${who}, ${res}` : `Shot ${res}`),
      vs: (a, b) => `Live: ${a} vs ${b}`,
      lastGoal: "last goal",
      spectators: { one: "spectator in game", other: "spectators in game" } as PluralForms,
    },
    pl: {
      void: "Anulowany",
      forfeit: "Walkower",
      ended: "Koniec",
      playing: "Trwa",
      golden: "Złoty gol",
      live: "Na żywo",
      goal: (who) => `Gol: ${who}`,
      ownGoal: (who) => (who ? `Samobój: ${who}` : "Gol samobójczy"),
      shotRes: { saved: "obroniony", blocked: "zablokowany", missed: "niecelny" },
      shot: (who, res) => (who ? `Strzał: ${who}, ${res}` : `Strzał ${res}`),
      vs: (a, b) => `Na żywo: ${a} – ${b}`,
      lastGoal: "ostatni gol",
      spectators: { one: "widz w grze", few: "widzów w grze", many: "widzów w grze", other: "widza w grze" },
    },
  },
);

/** « 62' », « But en or 93' », « Terminé »... */
export function liveClock(m: LiveRow, lang: Lang): string {
  const t = T[lang];
  if (m.ended) return m.outcome === "void" ? t.void : m.outcome === "forfeit" ? t.forfeit : t.ended;
  if (m.minute == null) return t.playing;
  if (m.half === 2) return `${t.golden} · ${m.minute}'`;
  return `${m.minute}'`;
}

export async function LiveBadge({ m, big = false }: { m: LiveRow; big?: boolean }) {
  const lang = await getLang();
  const size = big ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-[0.7rem]";
  if (m.ended) {
    return <span className={`inline-flex items-center gap-1.5 rounded-full border border-line bg-black/30 font-bold uppercase tracking-wider text-ink-dim ${size}`}>{liveClock(m, lang)}</span>;
  }
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border border-loss/50 bg-loss/15 font-bold uppercase tracking-wider text-loss ${size}`}>
      <span className="anim-pulse size-2 rounded-full bg-loss shadow-[0_0_8px_var(--loss)]" aria-hidden />
      <span>{T[lang].live}</span>
      <span className="font-display normal-case tracking-normal text-ink tabular">{liveClock(m, lang)}</span>
    </span>
  );
}

export interface LiveAction {
  id: string;
  minute: number;
  side: number; // 0 = hôte
  kind: "goal" | "own_goal" | "super" | "shot";
  who: string | null;
  result?: string; // tir : saved | blocked | missed
  superType?: number;
}

/** Fil du match en direct, le plus récent d'abord. Les tirs gagnants sont déjà les buts. */
export function liveActions(m: LiveRow): LiveAction[] {
  const animals = [m.host_animal, m.guest_animal];
  const out: LiveAction[] = [];
  m.stats?.teams.forEach((t, side) => {
    t.goals.forEach((g, i) => {
      // csc : compté pour l'équipe qui en profite, le joueur est de l'autre
      const who = g.number >= 0 ? footballerName(animals[g.own_goal ? 1 - side : side], g.number) : null;
      out.push({ id: `g${side}-${i}`, minute: g.minute, side, kind: g.own_goal ? "own_goal" : "goal", who });
    });
    t.super_events.forEach((s, i) => out.push({ id: `s${side}-${i}`, minute: s.minute, side, kind: "super", who: null, superType: s.type }));
    t.shot_events.forEach((s, i) => {
      if (s.result === "goal") return;
      out.push({ id: `t${side}-${i}`, minute: s.minute, side, kind: "shot", who: s.number >= 0 ? footballerName(animals[side], s.number) : null, result: s.result });
    });
  });
  // à minute égale : but, puis super, puis tir (l'ordre exact n'est pas connu)
  const weight = { goal: 0, own_goal: 0, super: 1, shot: 2 };
  return out.sort((a, b) => b.minute - a.minute || weight[a.kind] - weight[b.kind]);
}

export function actionText(a: LiveAction, teamName: string, lang: Lang): string {
  const t = T[lang];
  switch (a.kind) {
    case "goal":
      return t.goal(a.who ?? teamName);
    case "own_goal":
      return t.ownGoal(a.who);
    case "super":
      return `Super ${SUPERS[lang][a.superType ?? -1] ?? ""}`.trim();
    default:
      return t.shot(a.who, t.shotRes[a.result ?? ""] ?? t.shotRes.missed);
  }
}

export function actionColor(a: LiveAction): string {
  if (a.kind === "goal" || a.kind === "own_goal") return SHOT_RESULTS.goal.color;
  if (a.kind === "super") return "#c9a6ff";
  return SHOT_RESULTS[a.result ?? ""]?.color ?? "#fff";
}

/** Une ligne de la liste des matchs en direct. */
export async function LiveCard({ m }: { m: LiveRow }) {
  const lang = await getLang();
  const t = T[lang];
  const last = liveActions(m).find((a) => a.kind === "goal" || a.kind === "own_goal");
  const hostWon = m.ended && m.score_host > m.score_guest;
  const guestWon = m.ended && m.score_guest > m.score_host;
  return (
    <div className={`group relative grid grid-cols-[1fr_auto_1fr] items-center gap-3 rounded-2xl border px-3 py-3.5 transition sm:px-5 ${m.ended ? "border-line bg-black/10 opacity-80 hover:opacity-100" : "border-loss/30 bg-black/20 hover:border-loss/60"}`}>
      <div className="flex min-w-0 items-center justify-end gap-2.5 text-right">
        <div className="min-w-0">
          <div className="truncate font-bold"><Tagged name={m.host_name} tag={m.host_tag} /></div>
          <div className="hidden truncate text-xs text-ink-muted sm:block">{team(m.host_animal).name}</div>
        </div>
        <TeamLogo animal={m.host_animal} size={40} className="shrink-0" />
      </div>
      <Link href={href(lang, `/direct/${encodeURIComponent(m.key)}`)} className="flex flex-col items-center gap-1 px-1 after:absolute after:inset-0 after:content-['']" aria-label={t.vs(fmtName(m.host_name, m.host_tag), fmtName(m.guest_name, m.guest_tag))}>
        <span className="font-display text-3xl tabular text-ball">
          <span className={hostWon ? "text-gold-300" : ""}>{m.score_host}</span>
          <span className="mx-1.5 text-ink-muted">–</span>
          <span className={guestWon ? "text-gold-300" : ""}>{m.score_guest}</span>
        </span>
        <LiveBadge m={m} />
      </Link>
      <div className="flex min-w-0 items-center gap-2.5">
        <TeamLogo animal={m.guest_animal} size={40} className="shrink-0" />
        <div className="min-w-0">
          <div className="truncate font-bold"><Tagged name={m.guest_name} tag={m.guest_tag} /></div>
          <div className="hidden truncate text-xs text-ink-muted sm:block">{team(m.guest_animal).name}</div>
        </div>
      </div>
      <div className="col-span-3 flex flex-wrap justify-center gap-x-2 text-xs text-ink-muted">
        <span>{KINDS[lang][m.kind] ?? m.kind}</span>
        {last && <span>· {t.lastGoal} : {last.who ?? "?"} ({last.minute}&apos;)</span>}
        {m.spectators > 0 && <span>· {count(lang, m.spectators, t.spectators)}</span>}
      </div>
    </div>
  );
}
