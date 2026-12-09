"use client";

import { Cell, Pie, PieChart, Tooltip } from "recharts";
import { score } from "@/lib/game";
import { dict } from "@/lib/i18n";
import { useLang } from "@/lib/use-lang";

const T = dict(
  { wins: "Victoires", draws: "Nuls", losses: "Défaites", center: "score", tip: "Une victoire compte 1, un nul ½" },
  {
    en: { wins: "Wins", draws: "Draws", losses: "Losses", center: "score", tip: "A win counts 1, a draw ½" },
    pl: { wins: "Zwycięstwa", draws: "Remisy", losses: "Porażki", center: "wynik", tip: "Zwycięstwo liczy się jako 1, remis jako ½" },
  },
);

/** Anneau victoires / nuls / défaites, score au centre (nul = ½ victoire). */
export default function ResultDonut({ w, d, l }: { w: number; d: number; l: number }) {
  const t = T[useLang()];
  const total = w + d + l;
  const data = [
    { name: t.wins, value: w, color: "var(--win)" },
    { name: t.draws, value: d, color: "var(--draw)" },
    { name: t.losses, value: l, color: "var(--loss)" },
  ].filter((x) => x.value > 0);
  return (
    <div className="flex items-center gap-5">
      <div className="relative size-36 shrink-0" title={t.tip}>
          <PieChart responsive style={{ width: "100%", height: "100%" }}>
            <Pie data={data} dataKey="value" innerRadius="70%" outerRadius="100%" paddingAngle={data.length > 1 ? 3 : 0} stroke="none" startAngle={90} endAngle={-270} cornerRadius={4}>
              {data.map((x) => (
                <Cell key={x.name} fill={x.color} />
              ))}
            </Pie>
            <Tooltip
              formatter={(v, name) => [`${v} (${total ? Math.round((Number(v) / total) * 100) : 0} %)`, name]}
              contentStyle={{ background: "var(--card-strong)", border: "1px solid var(--line-strong)", borderRadius: 12, color: "var(--ink)" }}
              itemStyle={{ color: "var(--ink)" }}
            />
          </PieChart>
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
          <div>
            <div className="font-display text-3xl tabular">{score(w, d, total)} %</div>
            <div className="label">{t.center}</div>
          </div>
        </div>
      </div>
      <ul className="space-y-1.5 text-sm">
        <li className="flex items-center gap-2"><i className="size-2.5 rounded-full bg-win" /><span className="w-24 text-ink-dim">{t.wins}</span><b className="tabular">{w}</b></li>
        <li className="flex items-center gap-2"><i className="size-2.5 rounded-full bg-draw" /><span className="w-24 text-ink-dim">{t.draws}</span><b className="tabular">{d}</b></li>
        <li className="flex items-center gap-2"><i className="size-2.5 rounded-full bg-loss" /><span className="w-24 text-ink-dim">{t.losses}</span><b className="tabular">{l}</b></li>
      </ul>
    </div>
  );
}
