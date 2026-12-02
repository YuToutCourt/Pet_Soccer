// Logo d'équipe et pastille de rang : sans accès serveur, ils servent aussi dans les composants client (PlayerSearch).
import { team, tierOf } from "@/lib/game";
import type { Lang } from "@/lib/i18n";

export function TeamLogo({ animal, size = 24, className = "" }: { animal: number | null; size?: number; className?: string }) {
  const t = team(animal);
  if (!t.logo) {
    return (
      <span className={`inline-grid place-items-center ${className}`} style={{ width: size, height: size, fontSize: size * 0.7 }}>
        {t.emoji}
      </span>
    );
  }
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/img/logos/${t.logo}`} alt={t.name} title={t.name} width={size} height={size} loading="lazy" className={`object-contain drop-shadow ${className}`} style={{ width: size, height: size }} />;
}

export function RankBadge({ elo, lang, size = 32, withName = false }: { elo: number; lang: Lang; size?: number; withName?: boolean }) {
  const t = tierOf(elo, lang);
  const r = t.rank;
  return (
    <span className="inline-flex items-center gap-2" title={`${t.label} (${elo} Elo)`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={`/img/ranks/${t.badge}`} alt={t.label} width={size} height={size} className="rounded-full drop-shadow-[0_2px_4px_rgba(0,0,0,0.6)]" style={{ width: size, height: size }} />
      {withName && (
        <span className="chip" style={{ color: r.color, background: `${r.color}1f`, border: `1px solid ${r.color}55` }}>
          {t.label}
        </span>
      )}
    </span>
  );
}

