// Cadre SVG du terrain (sans texte), partagé par les terrains serveur (Pitch.tsx) et la carte des tirs (client).
// Terrain vu par l'équipe : son but à gauche, elle attaque vers la droite.
import type { ReactNode } from "react";

export const W = 105;
export const H = 58;
const BOX_D = 0.159 * W;
const BOX_W = 0.49 * H;
const CIRCLE = 0.138 * W;

/** half : seulement une moitié du terrain (la droite, ou la gauche avec half = "left"), cages comprises. */
export function PitchFrame({ children, label, id, half }: { children?: ReactNode; label: string; id: string; half?: "left" | "right" }) {
  const box = half === "right" ? `${W / 2} -1 ${W / 2 + 2.5} ${H + 2}` : half === "left" ? `-2.5 -1 ${W / 2 + 2.5} ${H + 2}` : `0 0 ${W} ${H}`;
  return (
    <svg viewBox={box} role="img" aria-label={label} className="block h-auto w-full rounded-xl shadow-[inset_0_0_0_1px_rgba(255,255,255,0.06)]">
      <defs>
        <pattern id={`${id}-mow`} width="15" height={H} patternUnits="userSpaceOnUse">
          <rect width="7.5" height={H} fill="#17602c" />
          <rect x="7.5" width="7.5" height={H} fill="#145726" />
        </pattern>
        <clipPath id={`${id}-clip`}>
          <rect width={W} height={H} rx="2" />
        </clipPath>
        <filter id={`${id}-blur`} x="-10%" y="-10%" width="120%" height="120%">
          <feGaussianBlur stdDeviation="2.2" />
        </filter>
      </defs>
      <g clipPath={`url(#${id}-clip)`}>
        <rect width={W} height={H} fill={`url(#${id}-mow)`} />
        {children}
      </g>
      <g fill="none" stroke="rgba(255,255,255,.55)" strokeWidth="0.4">
        <rect x="0.5" y="0.5" width={W - 1} height={H - 1} rx="1" />
        <line x1={W / 2} y1="0.5" x2={W / 2} y2={H - 0.5} />
        <circle cx={W / 2} cy={H / 2} r={CIRCLE} />
        <circle cx={W / 2} cy={H / 2} r="0.5" fill="rgba(255,255,255,.55)" />
        <rect x="0.5" y={H / 2 - BOX_W / 2} width={BOX_D - 0.5} height={BOX_W} />
        <rect x={W - BOX_D} y={H / 2 - BOX_W / 2} width={BOX_D - 0.5} height={BOX_W} />
        {half && (
          <>
            <rect x="-2" y={H / 2 - 3.66} width="2" height="7.32" stroke="rgba(255,255,255,.8)" />
            <rect x={W} y={H / 2 - 3.66} width="2" height="7.32" stroke="rgba(255,255,255,.8)" />
          </>
        )}
      </g>
    </svg>
  );
}
