// Terrains SVG du détail de match. Terrain vu par l'équipe : son but à gauche, elle attaque vers la droite.
// Repère du jeu : profondeur 0..1 (0 = son but), latéral 0..1 (0 = haut de l'écran).
// Proportions et lignes du terrain du jeu (mini-carte du HUD, Data/Menu/P_Menu.png : 146 x 82 px, terrain de
// 5802 x 3196 unités) : surface sur 16 % de la longueur et la moitié de la largeur, pas de petite surface.
import type { ReactNode } from "react";
import { dict, type Lang } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import type { ShotMap } from "@/lib/queries";
import { H, PitchFrame, W } from "@/components/PitchFrame";

const clamp = (v: number, a: number, b: number) => Math.min(Math.max(v, a), b);

const T = dict(
  {
    tactic: "Placement prévu et position moyenne réelle",
    gap: " : écart au placement prévu",
    concede: "Où l'équipe encaisse",
    scored: "Où les buts sont marqués",
    goals: (n: number) => `${n} buts`,
    shots: (n: number) => `${n} tirs`,
    cell: (g: number, s: number, rate: number, share: number) =>
      `${g} but${g > 1 ? "s" : ""} sur ${s} tir${s > 1 ? "s" : ""} (${rate} % de réussite, ${share} % des buts)`,
    zones: { box: "Surface de réparation", front: "Devant la surface", far: "De loin" } as Record<string, string>,
    head: ["Zone de tir", "Buts", "Part", "Tirs", "Réussite"],
    total: "Total",
  },
  {
    en: {
      tactic: "Planned position and actual average position",
      gap: ": distance from planned position",
      concede: "Where the team concedes",
      scored: "Where goals are scored",
      goals: (n) => `${n} goals`,
      shots: (n) => `${n} shots`,
      cell: (g, s, rate, share) => `${g} goal${g === 1 ? "" : "s"} from ${s} shot${s === 1 ? "" : "s"} (${rate} % conversion, ${share} % of goals)`,
      zones: { box: "Penalty area", front: "Edge of the box", far: "Long range" },
      head: ["Shot zone", "Goals", "Share", "Shots", "Conversion"],
      total: "Total",
    },
    pl: {
      tactic: "Planowane ustawienie i rzeczywista średnia pozycja",
      gap: ": odchylenie od planowanej pozycji",
      concede: "Gdzie drużyna traci gole",
      scored: "Skąd padają gole",
      goals: (n) => `goli: ${n}`,
      shots: (n) => `strzałów: ${n}`,
      cell: (g, s, rate, share) => `goli: ${g}, strzałów: ${s} (skuteczność ${rate} %, ${share} % wszystkich goli)`,
      zones: { box: "Pole karne", front: "Przed polem karnym", far: "Z daleka" },
      head: ["Strefa strzału", "Gole", "Udział", "Strzały", "Skuteczność"],
      total: "Razem",
    },
  },
);

/** Noms des zones de tir (box, front, far). */
export function zoneNames(lang: Lang): Record<string, string> {
  return T[lang].zones;
}


/** Le coin du gardien (devant son but) : jusqu'au mod v13 il y passait tout le match, et la heatmap de l'équipe en
 * faisait sa case la plus chaude. */
function inKeeperZone(d: number, l: number, nd: number, nl: number) {
  return d < Math.max(1, Math.round(nd / 6)) && l >= Math.floor(nl / 4) && l < Math.ceil((3 * nl) / 4);
}

/**
 * fieldScale : l'intensité est rapportée à la case la plus chaude hors du coin du gardien (les cases de ce coin
 * plus chaudes sont plafonnées). Sert aux heatmaps d'équipe, dont celles d'avant le mod v13 comptent le gardien.
 */
export function HeatPitch({ grid: raw, color, label, id, fieldScale = false }: { grid: number[][]; color: string; label: string; id: string; fieldScale?: boolean }) {
  const nd = raw.length;
  const nl = raw[0]?.length ?? 0;
  let grid = raw;
  if (fieldScale) {
    const max = Math.max(0, ...raw.flatMap((row, d) => row.filter((_, l) => !inKeeperZone(d, l, nd, nl))));
    if (max > 0) grid = raw.map((row) => row.map((v) => Math.min(255, (v * 255) / max)));
  }
  return (
    <PitchFrame label={label} id={id}>
      <rect width={W} height={H} fill="rgba(0,0,0,0.35)" />
      <g filter={`url(#${id}-blur)`}>
        {grid.flatMap((row, d) =>
          row.map((v, l) =>
            v > 0 ? (
              <rect key={`${d}-${l}`} x={(d * W) / nd} y={(l * H) / nl} width={W / nd + 0.3} height={H / nl + 0.3} fill={color} fillOpacity={Math.min(0.92, (v / 255) * 0.95)} />
            ) : null,
          ),
        )}
      </g>
    </PitchFrame>
  );
}

export interface TacticPlayer {
  number: number;
  slot: number | null;
  name: string;
  avg: [number, number] | null;
  planned: [number, number] | null;
}

export async function TacticPitch({ players, color, id }: { players: TacticPlayer[]; color: string; id: string }) {
  const t = T[await getLang()];
  return (
    <PitchFrame label={t.tactic} id={id}>
      {players.map((f) => {
        if (!f.avg) return null;
        const ax = clamp(f.avg[0] * W, 3, W - 3);
        const ay = clamp(f.avg[1] * H, 3, H - 6);
        const px = f.planned ? f.planned[0] * W : null;
        const py = f.planned ? f.planned[1] * H : null;
        const label = f.slot != null && f.slot >= 0 ? f.slot + 2 : f.number + 1;
        return (
          <g key={f.number}>
            <title>{`${f.name}${f.planned ? t.gap : ""}`}</title>
            {px != null && py != null && (
              <>
                <line x1={px} y1={py} x2={ax} y2={ay} stroke="rgba(255,255,255,.45)" strokeWidth="0.4" strokeDasharray="1 1" />
                <circle cx={px} cy={py} r="4" fill="rgba(255,255,255,.08)" stroke="#fff" strokeWidth="0.6" strokeDasharray="1.4 0.9" />
              </>
            )}
            <circle cx={ax} cy={ay} r="2.9" fill={color} stroke="#0b1a0f" strokeWidth="0.5" />
            <text x={ax} y={ay + 1.1} fontSize="3" textAnchor="middle" fill="#0b1a0f" fontWeight="800">{label}</text>
            <text x={ax} y={ay + 6} fontSize="2.5" textAnchor="middle" fill="#fff" fontWeight="700" stroke="rgba(0,0,0,.6)" strokeWidth="0.5" paintOrder="stroke">
              {f.name}
            </text>
          </g>
        );
      })}
    </PitchFrame>
  );
}

/**
 * Où les buts sont marqués : tirs gagnants dans le repère du tireur (il attaque vers la droite), sur sa moitié
 * offensive. against : vu par l'équipe qui encaisse, son but à gauche. La case la plus prolifique est entourée.
 */
export async function GoalMap({ map, d: nd, l: nl, id, against = false, color = "#ff5a64", metric = "goals", label }: { map: ShotMap; d: number; l: number; id: string; against?: boolean; color?: string; metric?: "goals" | "shots"; label?: string }) {
  const t = T[await getLang()];
  const v = (c: ShotMap["cells"][number]) => c[metric];
  const max = Math.max(1, ...map.cells.map(v));
  const total = map.cells.reduce((a, c) => a + c.goals, 0);
  const best = map.cells.reduce<ShotMap["cells"][number] | null>((a, c) => (v(c) > (a ? v(a) : 0) ? c : a), null);
  const cw = W / 2 / nd;
  const ch = H / nl;
  // x de la case dans le repère du tireur, retourné si on regarde depuis l'équipe qui encaisse
  const cx = (d: number) => (against ? W / 2 - (d + 1) * cw : W / 2 + d * cw);
  return (
    <PitchFrame label={label ?? (against ? t.concede : t.scored)} id={id} half={against ? "left" : "right"}>
      <rect width={W} height={H} fill="rgba(0,0,0,0.4)" />
      <g filter={`url(#${id}-blur)`}>
        {map.cells.map((c) =>
          v(c) > 0 ? (
            <rect key={`${c.d}-${c.l}`} x={cx(c.d)} y={c.l * ch} width={cw + 0.3} height={ch + 0.3} fill={color} fillOpacity={Math.min(0.95, 0.15 + (v(c) / max) * 0.8)} />
          ) : null,
        )}
      </g>
      {best && (
        <g>
          <rect x={cx(best.d)} y={best.l * ch} width={cw} height={ch} fill="none" stroke="#fff" strokeWidth="0.5" strokeDasharray="1 0.7" />
          <text x={cx(best.d) + cw / 2} y={best.l === 0 ? ch + 3 : best.l * ch - 1} fontSize="2.6" textAnchor="middle" fill="#fff" fontWeight="800" stroke="rgba(0,0,0,.7)" strokeWidth="0.5" paintOrder="stroke">
            {metric === "shots" ? t.shots(best.shots) : t.goals(best.goals)}
          </text>
        </g>
      )}
      {map.cells.map((c) => (
        <rect key={`t-${c.d}-${c.l}`} x={cx(c.d)} y={c.l * ch} width={cw} height={ch} fill="transparent">
          <title>{t.cell(c.goals, c.shots, Math.round((100 * c.goals) / c.shots), total ? Math.round((100 * c.goals) / total) : 0)}</title>
        </rect>
      ))}
    </PitchFrame>
  );
}

/** Tableau des buts par zone : part des buts et réussite des tirs. */
export async function ZoneTable({ map }: { map: ShotMap }) {
  const t = T[await getLang()];
  const goals = map.zones.reduce((a, z) => a + z.goals, 0);
  const shots = map.zones.reduce((a, z) => a + z.shots, 0);
  return (
    <table className="data-table whitespace-nowrap">
      <thead>
        <tr><th>{t.head[0]}</th><th className="text-right">{t.head[1]}</th><th className="text-right">{t.head[2]}</th><th className="text-right">{t.head[3]}</th><th className="text-right">{t.head[4]}</th></tr>
      </thead>
      <tbody>
        {map.zones.map((z) => (
          <tr key={z.zone}>
            <td className="font-bold">{t.zones[z.zone]}</td>
            <td className="text-right tabular">{z.goals}</td>
            <td className="text-right tabular">{goals ? Math.round((100 * z.goals) / goals) : 0} %</td>
            <td className="text-right tabular">{z.shots}</td>
            <td className="text-right font-extrabold tabular">{z.shots ? Math.round((100 * z.goals) / z.shots) : 0} %</td>
          </tr>
        ))}
        <tr>
          <td className="font-bold text-ink-dim">{t.total}</td>
          <td className="text-right tabular">{goals}</td><td />
          <td className="text-right tabular">{shots}</td>
          <td className="text-right font-extrabold tabular">{shots ? Math.round((100 * goals) / shots) : 0} %</td>
        </tr>
      </tbody>
    </table>
  );
}
