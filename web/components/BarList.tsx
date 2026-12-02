import type { ReactNode } from "react";
import { dict, plural, type PluralForms } from "@/lib/i18n";
import { getLang } from "@/lib/lang";

const T = dict(
  {
    units: {
      match: { one: "match", other: "matchs" },
      place: { one: "place", other: "places" },
    } as Record<"match" | "place", PluralForms>,
    tip: (n: string, w: number, d: number | undefined, wr: number) => `${n}, ${w} V${d != null ? `, ${d} N` : ""}, score ${wr} %`,
  },
  {
    en: {
      units: { match: { one: "match", other: "matches" }, place: { one: "slot", other: "slots" } },
      tip: (n, w, d, wr) => `${n}, ${w} W${d != null ? `, ${d} D` : ""}, score ${wr} %`,
    },
    pl: {
      units: {
        match: { one: "mecz", few: "mecze", many: "meczów", other: "meczu" },
        place: { one: "miejsce", few: "miejsca", many: "miejsc", other: "miejsca" },
      },
      tip: (n, w, d, wr) => `${n}, ${w} Z${d != null ? `, ${d} R` : ""}, wynik ${wr} %`,
    },
  },
);

export interface BarItem {
  key: string;
  label: ReactNode;
  n: number;
  w: number;
  d?: number; // nuls, comptés ½ victoire
}

/** Liste de barres horizontales : longueur = nombre de matchs, pastille = score (nul = ½ victoire). */
export default async function BarList({ items, unit = "match" }: { items: BarItem[]; unit?: "match" | "place" }) {
  const lang = await getLang();
  const t = T[lang];
  const max = Math.max(1, ...items.map((i) => i.n));
  return (
    <ul className="space-y-2.5">
      {items.map((it) => {
        const wr = it.n ? Math.round((100 * (it.w + (it.d ?? 0) / 2)) / it.n) : 0;
        const tone = wr >= 55 ? "text-win" : wr < 45 ? "text-loss" : "text-draw";
        return (
          <li key={it.key} title={t.tip(`${it.n} ${plural(lang, it.n, t.units[unit])}`, it.w, it.d, wr)}>
            <div className="mb-1 flex items-center justify-between gap-3 text-sm">
              <span className="min-w-0 truncate font-bold">{it.label}</span>
              <span className="shrink-0 tabular text-ink-dim">
                {it.n} · <span className={`font-extrabold ${tone}`}>{wr} %</span>
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-black/30">
              <div className="h-full rounded-full bg-gradient-to-r from-gold-700 via-gold-500 to-gold-300" style={{ width: `${(it.n / max) * 100}%` }} />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
