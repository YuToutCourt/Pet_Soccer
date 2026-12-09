"use client";

import { Area, AreaChart, CartesianGrid, ReferenceArea, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";
import { divisionLines, fmtDay, rankName, RANKS } from "@/lib/game";
import { dict } from "@/lib/i18n";
import { useLang } from "@/lib/use-lang";

export interface EloPoint {
  i: number;
  elo: number;
  played: number;
  id: number | null;
  result: string | null;
  opp: string | null;
}

const T = dict(
  {
    result: { W: "Victoire", D: "Nul", L: "Défaite", X: "Partie quittée avant le match" } as Record<string, string>,
    vs: "contre",
    start: "Départ",
  },
  {
    en: { result: { W: "Win", D: "Draw", L: "Loss", X: "Left before the match" }, vs: "against", start: "Start" },
    pl: { result: { W: "Zwycięstwo", D: "Remis", L: "Porażka", X: "Wyjście przed meczem" }, vs: "z", start: "Start" },
  },
);
// X : salon classé quitté avant le match (dodge)
const RESULT_COLOR: Record<string, string> = { W: "var(--win)", D: "var(--draw)", L: "var(--loss)", X: "var(--loss)" };

function EloTooltip({ active, payload }: { active?: boolean; payload?: { payload: EloPoint }[] }) {
  const lang = useLang();
  const t = T[lang];
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div className="rounded-xl border border-line-strong bg-card-strong px-3 py-2 text-sm shadow-xl">
      <div className="font-display text-lg tabular text-gold-100">{p.elo} Elo</div>
      {p.result ? (
        <div className="text-ink-dim">
          <span style={{ color: RESULT_COLOR[p.result] }} className="font-bold">{t.result[p.result] ?? p.result}</span>
          {p.opp && <> {t.vs} <span className="font-bold text-ink">{p.opp}</span></>}
        </div>
      ) : (
        <div className="text-ink-dim">{t.start}</div>
      )}
      <div className="text-xs text-ink-muted">{fmtDay(p.played, lang)}</div>
    </div>
  );
}

/** Courbe de l'Elo match après match, sur fond des paliers de rang. */
export default function EloChart({ data }: { data: EloPoint[] }) {
  const lang = useLang();
  const values = data.map((d) => d.elo);
  const lo = Math.floor((Math.min(...values) - 40) / 50) * 50;
  const hi = Math.ceil((Math.max(...values) + 40) / 50) * 50;
  // paliers de rang visibles dans la fenêtre
  const bands = RANKS.map((r, idx) => ({ ...r, top: idx === 0 ? Infinity : RANKS[idx - 1].min }))
    .filter((r) => r.top > lo && r.min < hi)
    .map((r) => ({ ...r, y1: Math.max(r.min, lo), y2: Math.min(r.top, hi) }));
  // séparations des divisions (Bronze 3 | Bronze 2 | Bronze 1), en pointillé fin
  const divs = divisionLines().filter((y) => y > lo && y < hi);

  return (
    <div className="h-64 w-full sm:h-72">
        <AreaChart responsive style={{ width: "100%", height: "100%" }} data={data} margin={{ top: 10, right: 8, bottom: 0, left: -8 }}>
          <defs>
            <linearGradient id="elo-fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#ffd84a" stopOpacity={0.45} />
              <stop offset="100%" stopColor="#ffd84a" stopOpacity={0} />
            </linearGradient>
          </defs>
          {bands.map((b) => (
            <ReferenceArea
              key={b.name}
              y1={b.y1}
              y2={b.y2}
              fill={b.color}
              fillOpacity={0.07}
              strokeOpacity={0}
              label={{ value: rankName(b, lang), position: "insideTopRight", fill: b.color, fontSize: 11, fontWeight: 800, opacity: 0.8 }}
            />
          ))}
          {divs.map((y) => (
            <ReferenceLine key={y} y={y} stroke="rgba(255,255,255,0.12)" strokeDasharray="2 4" />
          ))}
          <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.06)" />
          <XAxis dataKey="i" tick={false} axisLine={false} tickLine={false} height={6} />
          <YAxis domain={[lo, hi]} tick={{ fill: "var(--ink-muted)", fontSize: 11 }} axisLine={false} tickLine={false} width={44} tickCount={6} allowDecimals={false} />
          <Tooltip content={<EloTooltip />} cursor={{ stroke: "rgba(255,244,160,0.4)", strokeWidth: 1 }} />
          <Area
            type="monotone"
            dataKey="elo"
            stroke="#ffd84a"
            strokeWidth={2}
            fill="url(#elo-fill)"
            dot={false}
            activeDot={{ r: 5, fill: "#ffd84a", stroke: "#062611", strokeWidth: 2 }}
            isAnimationActive
          />
        </AreaChart>
    </div>
  );
}
