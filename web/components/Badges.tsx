// Logo d'équipe et pastille de rang : sans accès serveur, ils servent aussi dans les composants client (PlayerSearch).
import { rankImg, team, tierOf } from "@/lib/game";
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

const SOLO_TITLE: Record<Lang, (rank: string, elo: number, games: number) => string> = {
  fr: (r, e, g) => `Rang solo, contre l'IA : ${r} (${e} Elo, ${g} matchs)`,
  en: (r, e, g) => `Solo rank, against the AI: ${r} (${e} Elo, ${g} matches)`,
  pl: (r, e, g) => `Ranga solo, przeciwko SI: ${r} (${e} Elo, ${g} meczów)`,
};

const ONLINE_TITLE: Record<Lang, (rank: string, elo: number, games: number) => string> = {
  fr: (r, e, g) => `Rang en ligne, en classé : ${r} (${e} Elo, ${g} matchs)`,
  en: (r, e, g) => `Online rank, in ranked: ${r} (${e} Elo, ${g} matches)`,
  pl: (r, e, g) => `Ranga online, w rankingu: ${r} (${e} Elo, ${g} meczów)`,
};
const ONLINE_LABEL: Record<Lang, string> = { fr: "Classé", en: "Ranked", pl: "Ranking" };

/** Rang solo (Elo contre l'IA, envoyé par le jeu) en petit, à côté du rang en ligne. Rien s'il n'a pas de match solo.
 *  online : l'inverse, le rang en ligne en petit dans le classement solo. */
export function SoloRank({ elo, games, lang, size = 16, withElo = false, online = false }: { elo: number | null; games: number; lang: Lang; size?: number; withElo?: boolean; online?: boolean }) {
  if (elo == null || games <= 0) return null;
  const t = tierOf(elo, lang);
  return (
    <span className="inline-flex items-center gap-1 whitespace-nowrap align-middle" title={(online ? ONLINE_TITLE : SOLO_TITLE)[lang](t.label, elo, games)}>
      <span className="text-[0.65rem] font-bold uppercase tracking-wide text-ink-muted">{online ? ONLINE_LABEL[lang] : "Solo"}</span>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={rankImg(t.badge, lang)} alt="" width={size} height={size} className="rounded-full" style={{ width: size, height: size }} />
      <span style={{ color: t.rank.color }}>{t.label}</span>
      {withElo && <span className="tabular text-ink-muted">{elo}</span>}
    </span>
  );
}

export function RankBadge({ elo, lang, size = 32, withName = false }: { elo: number; lang: Lang; size?: number; withName?: boolean }) {
  const t = tierOf(elo, lang);
  const r = t.rank;
  return (
    <span className="inline-flex items-center gap-2" title={`${t.label} (${elo} Elo)`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={rankImg(t.badge, lang)} alt={t.label} width={size} height={size} className="rounded-full drop-shadow-[0_2px_4px_rgba(0,0,0,0.6)]" style={{ width: size, height: size }} />
      {withName && (
        <span className="chip" style={{ color: r.color, background: `${r.color}1f`, border: `1px solid ${r.color}55` }}>
          {t.label}
        </span>
      )}
    </span>
  );
}

