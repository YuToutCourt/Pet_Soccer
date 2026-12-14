"use client";

// Carte des tirs d'une équipe. Chaque issue (but, arrêté, contré, à côté) s'affiche ou se cache d'un clic sur la
// légende : avec beaucoup de tirs, les points se recouvrent.
import { useState } from "react";
import { PitchFrame } from "@/components/PitchFrame";
import { footballerName, SHOT_LABELS, SHOT_RESULTS } from "@/lib/game";
import { dict } from "@/lib/i18n";
import type { EventRow } from "@/lib/queries";
import { useLang } from "@/lib/use-lang";

const T = dict(
  { map: "Carte des tirs", shown: "Issues affichées", hide: "Cacher", show: "Afficher", head: "de la tête" },
  {
    en: { map: "Shot map", shown: "Outcomes shown", hide: "Hide", show: "Show", head: "header" },
    pl: { map: "Mapa strzałów", shown: "Widoczne wyniki strzałów", hide: "Ukryj", show: "Pokaż", head: "główką" },
  },
);

const W = 105;
const H = 58;

export function ShotPitch({ shots, animal, id }: { shots: EventRow[]; animal: number | null; id: string }) {
  const lang = useLang();
  const t = T[lang];
  const labels = SHOT_LABELS[lang];
  const [hidden, setHidden] = useState<ReadonlySet<string>>(new Set());
  const toggle = (k: string) =>
    setHidden((h) => {
      const next = new Set(h);
      if (next.has(k)) next.delete(k);
      else next.add(k);
      return next;
    });
  // les buts par-dessus les autres points
  const order = ["missed", "blocked", "saved", "goal"];
  const visible = shots
    .filter((s) => !hidden.has(s.result ?? "") && s.pos_depth != null && s.pos_lateral != null)
    .sort((a, b) => order.indexOf(a.result ?? "") - order.indexOf(b.result ?? ""));
  return (
    <div>
      <PitchFrame label={t.map} id={id}>
        <rect width={W} height={H} fill="rgba(0,0,0,0.2)" />
        {visible.map((s) => (
          <circle key={s.seq} cx={s.pos_depth! * W} cy={s.pos_lateral! * H} r={s.result === "goal" ? 2.3 : 1.8} fill={SHOT_RESULTS[s.result ?? ""]?.color ?? "#fff"} stroke={s.head ? "#ffffff" : "#0b1a0f"} strokeWidth={s.head ? 0.7 : 0.4}>
            <title>{`${s.minute}' ${footballerName(animal, s.number)} : ${labels[s.result ?? ""] ?? s.result}${s.head ? ` (${t.head})` : ""}`}</title>
          </circle>
        ))}
      </PitchFrame>
      <div className="mt-2 flex flex-wrap gap-1.5 text-xs" role="group" aria-label={t.shown}>
        {Object.entries(SHOT_RESULTS).map(([k, v]) => {
          const on = !hidden.has(k);
          return (
            <button
              key={k}
              type="button"
              aria-pressed={on}
              onClick={() => toggle(k)}
              title={`${on ? t.hide : t.show} : ${labels[k]}`}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-bold transition ${
                on ? "border-line-strong bg-black/25 text-ink" : "border-line bg-transparent text-ink-muted line-through opacity-60"
              } hover:border-gold-300`}
            >
              <i className="inline-block size-2.5 rounded-full" style={{ background: on ? v.color : "transparent", boxShadow: `inset 0 0 0 1.5px ${v.color}` }} />
              {labels[k]} ({shots.filter((s) => s.result === k).length})
            </button>
          );
        })}
        {shots.some((s) => s.head) && (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 font-bold text-ink-dim">
            <i className="inline-block size-2.5 rounded-full" style={{ boxShadow: "inset 0 0 0 1.5px #ffffff" }} />
            {t.head} ({shots.filter((s) => s.head).length})
          </span>
        )}
      </div>
    </div>
  );
}
