// Tableau des playoffs d'une ligue en arbre : tableau des gagnants en haut, des perdants en dessous, grande finale
// à droite. Les traits relient chaque match à celui où va son vainqueur ; ils passent en or une fois joué.
import Link from "next/link";
import { bracketRoundName } from "@/components/LeagueBits";
import { TeamLogo } from "@/components/ui";
import { team } from "@/lib/game";
import { dict, href, type Lang } from "@/lib/i18n";
import type { CSSProperties } from "react";
import { GF2, LB, WB, type BracketTree, type LeagueMember, type LeagueState, type TreeNode } from "@/lib/league";

const T = dict(
  {
    wb: "Tableau des gagnants",
    lb: "Tableau des perdants",
    gf: "Grande finale",
    reset: "Revanche",
    round: (r: number) => `Tour ${r}`,
    semi: "Demi-finales",
    final: "Finale",
    tbd: "à venir",
    loserOf: (name: string) => `Perdant · ${name}`,
    ai: "IA",
    open: "Voir le match",
  },
  {
    en: { wb: "Winners' bracket", lb: "Losers' bracket", gf: "Grand final", reset: "Rematch", round: (r) => `Round ${r}`, semi: "Semi-finals", final: "Final", tbd: "to be decided", loserOf: (name) => `Loser · ${name}`, ai: "AI", open: "Open the match" },
    pl: { wb: "Drabinka zwycięzców", lb: "Drabinka przegranych", gf: "Wielki finał", reset: "Rewanż", round: (r) => `Runda ${r}`, semi: "Półfinały", final: "Finał", tbd: "do ustalenia", loserOf: (name) => `Przegrany · ${name}`, ai: "SI", open: "Zobacz mecz" },
  },
);

const CW = 178; // largeur d'une case
const CH = 74; // hauteur d'une case
const ROW = CH + 18;
const COL = CW + 36;
const HEAD = 58; // titre de section + noms des tours
const GAP = 36; // entre les deux sections

export function LeagueBracket({
  tree, lg, members, lang, matchLink,
}: {
  tree: BracketTree; lg: LeagueState; members: Map<number, LeagueMember>; lang: Lang; matchLink: (key: number) => number | undefined;
}) {
  const t = T[lang];
  const hasLb = tree.lb.length > 0;
  const wbTop = HEAD;
  const lbTop = wbTop + tree.wbRows * ROW + GAP + HEAD;
  const colName = (type: number, col: number) => {
    if (type === WB) {
      if (col === tree.wbCols - 1) return t.final;
      if (col === tree.wbCols - 2) return t.semi;
      return t.round(col + 1);
    }
    return col === tree.lbCols - 1 ? t.final : t.round(col + 1);
  };

  const left = (n: TreeNode) => n.col * COL;
  const center = new Map<number, number>(); // centre vertical de chaque match
  for (const n of tree.wb) center.set(n.m, wbTop + n.y * ROW + CH / 2);
  for (const n of tree.lb) center.set(n.m, lbTop + n.y * ROW + CH / 2);
  // grande finale entre les deux finales qu'elle réunit, revanche juste dessous
  const wbFinal = tree.wb.find((n) => n.col === tree.wbCols - 1);
  const lbFinal = tree.lb.find((n) => n.col === tree.lbCols - 1);
  const gfCenter = wbFinal && lbFinal ? (center.get(wbFinal.m)! + center.get(lbFinal.m)!) / 2 : wbTop + CH / 2;
  tree.final.forEach((n, i) => center.set(n.m, gfCenter + i * (ROW + 22)));

  const nodes = [...tree.wb, ...tree.lb, ...tree.final];
  const byM = new Map(nodes.map((n) => [n.m, n]));
  const cols = Math.max(tree.wbCols, tree.lbCols) + (tree.final.length ? 1 : 0);
  const width = cols * COL - (COL - CW);
  const height = Math.max(hasLb ? lbTop + tree.lbRows * ROW : wbTop + tree.wbRows * ROW, ...[...center.values()].map((c) => c + CH / 2 + 4));

  const sectionHead = (type: number, top: number, n: number) => (
    <>
      <div className="absolute left-0 font-display text-lg tracking-wide text-ink" style={{ top: top - HEAD }}>{type === WB ? t.wb : t.lb}</div>
      {Array.from({ length: n }, (_, c) => (
        <div key={c} className="label absolute text-center" style={{ top: top - 26, left: c * COL, width: CW }}>{colName(type, c)}</div>
      ))}
    </>
  );

  return (
    <div className="-mx-1 overflow-x-auto px-1 pb-2">
      <div className="relative" style={{ width, height }}>
        <svg className="absolute inset-0" width={width} height={height} aria-hidden>
          {tree.links.map(([from, to]) => {
            const a = byM.get(from);
            const b = byM.get(to);
            if (!a || !b) return null;
            const x1 = left(a) + CW;
            const x2 = left(b);
            const y1 = center.get(from)!;
            const y2 = center.get(to)!;
            const xm = b.col - a.col > 1 ? x2 - 22 : (x1 + x2) / 2;
            return (
              <path
                key={`${from}-${to}`}
                d={`M${x1} ${y1} H${xm} V${y2} H${x2}`}
                fill="none"
                stroke={a.match.played ? "var(--color-gold-300)" : "rgba(255,255,255,0.18)"}
                strokeOpacity={a.match.played ? 0.55 : 1}
                strokeWidth={2}
                strokeLinejoin="round"
              />
            );
          })}
        </svg>
        {sectionHead(WB, wbTop, tree.wbCols)}
        {hasLb && sectionHead(LB, lbTop, tree.lbCols)}
        {nodes.map((n) => {
          const top = center.get(n.m)! - CH / 2;
          const isFinal = tree.final.includes(n);
          const dropName = (src: number | null) => {
            const s = src != null ? byM.get(src) : undefined;
            return s ? t.loserOf(bracketRoundName(s.match.type, s.col, tree.wbCols, tree.lbCols, tree.final.length > 0, lang)) : t.tbd;
          };
          return (
            <div key={n.m}>
              {isFinal && (
                <div className={`label absolute text-center ${n.match.type === GF2 ? "" : "text-gold-300"}`} style={{ top: top - 22, left: left(n), width: CW }}>
                  {n.match.type === GF2 ? t.reset : `🏆 ${t.gf}`}
                </div>
              )}
              <Card
                node={n} lg={lg} members={members} lang={lang} matchId={matchLink(n.match.key)} gold={isFinal}
                champion={isFinal && lg.champion >= 0 ? lg.champion : null}
                style={{ left: left(n), top }}
                tbdA={dropName(n.dropA)} tbdB={dropName(n.dropB)}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Card({
  node, lg, members, lang, matchId, gold, champion, style, tbdA, tbdB,
}: {
  node: TreeNode; lg: LeagueState; members: Map<number, LeagueMember>; lang: Lang; matchId: number | undefined;
  gold: boolean; champion: number | null; style: CSSProperties; tbdA: string; tbdB: string;
}) {
  const m = node.match;
  const winA = m.played && m.ga > m.gb;
  const winB = m.played && m.gb > m.ga;
  const row = (tm: number, goals: number, won: boolean, tbd: string) => {
    if (tm < 0) return <div className="flex h-1/2 items-center px-2.5 text-xs italic text-ink-muted">{tbd}</div>;
    const owner = members.get(tm);
    return (
      <div className={`flex h-1/2 items-center gap-2 px-2.5 ${m.played && !won ? "opacity-55" : ""}`}>
        <TeamLogo animal={lg.teams[tm]} size={22} className="shrink-0" />
        <span className="min-w-0 flex-1 leading-tight">
          <span className="flex items-center gap-1">
            <span className={`min-w-0 truncate text-[13px] ${won ? "font-extrabold text-ink" : "font-bold text-ink-dim"}`}>{team(lg.teams[tm]).name}</span>
            {champion === tm && <span className="shrink-0 text-xs" aria-hidden>🏆</span>}
          </span>
          <span className={`block truncate text-[11px] font-bold ${owner ? "text-gold-300" : "text-ink-muted"}`}>{owner ? owner.name : T[lang].ai}</span>
        </span>
        <span className={`w-6 shrink-0 text-right font-display text-lg tabular ${won ? "text-gold-100" : "text-ink-muted"}`}>{m.played ? goals : ""}</span>
      </div>
    );
  };
  const cls = `absolute flex flex-col divide-y divide-line overflow-hidden rounded-xl border bg-grass-950/90 shadow-lg transition ${
    gold ? "border-gold-300/60 ring-1 ring-gold-300/25" : "border-line-strong"
  }`;
  const body = (
    <>
      {row(m.a, m.ga, winA, tbdA)}
      {row(m.b, m.gb, winB, tbdB)}
    </>
  );
  const box = { ...style, width: CW, height: CH };
  return matchId != null ? (
    <Link href={href(lang, `/match/${matchId}`)} title={T[lang].open} className={`${cls} hover:border-gold-300`} style={box}>
      {body}
    </Link>
  ) : (
    <div className={cls} style={box}>{body}</div>
  );
}

