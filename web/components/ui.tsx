// Petites briques d'interface partagées (composants serveur).
import Link from "next/link";
import type { ReactNode } from "react";
import { TeamLogo } from "@/components/Badges";
import { Tagged } from "@/components/Tagged";
import { fmtAgo, fmtDelta, fmtName, KINDS, team } from "@/lib/game";
import { dict, href, type Lang } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import type { MatchRow } from "@/lib/queries";

export { RankBadge, SoloRank, TeamLogo } from "@/components/Badges";

const T = dict(
  {
    wl: (w: number, d: number, l: number) => `${w} victoires, ${d} nuls, ${l} défaites`,
    short: { W: "V", D: "N", L: "D" },
    full: { W: "Victoire", D: "Nul", L: "Défaite" },
    all: "Tous",
    kindNav: "Type de match",
    forfeit: "Forfait",
    vs: (a: string, b: string) => `Match ${a} contre ${b}`,
    pages: "Pagination",
  },
  {
    en: {
      wl: (w, d, l) => `${w} wins, ${d} draws, ${l} losses`,
      short: { W: "W", D: "D", L: "L" },
      full: { W: "Win", D: "Draw", L: "Loss" },
      all: "All",
      kindNav: "Match type",
      forfeit: "Forfeit",
      vs: (a, b) => `Match ${a} vs ${b}`,
      pages: "Pagination",
    },
    pl: {
      wl: (w, d, l) => `zwycięstwa: ${w}, remisy: ${d}, porażki: ${l}`,
      short: { W: "Z", D: "R", L: "P" },
      full: { W: "Zwycięstwo", D: "Remis", L: "Porażka" },
      all: "Wszystkie",
      kindNav: "Rodzaj meczu",
      forfeit: "Walkower",
      vs: (a, b) => `Mecz ${a} – ${b}`,
      pages: "Strony",
    },
  },
);

export function TeamTag({ animal }: { animal: number | null }) {
  if (animal == null) return <span className="text-ink-muted">—</span>;
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap text-sm text-ink-dim">
      <TeamLogo animal={animal} size={22} />
      <span>{team(animal).name}</span>
    </span>
  );
}

export async function WLBar({ w, d, l }: { w: number; d: number; l: number }) {
  const t = T[await getLang()];
  const total = w + d + l;
  return (
    <div className="min-w-28" role="img" aria-label={t.wl(w, d, l)}>
      <div className="flex h-1.5 gap-0.5 overflow-hidden rounded-full bg-black/30">
        {total > 0 && (
          <>
            <span className="rounded-full bg-win" style={{ flex: w }} />
            <span className="rounded-full bg-draw" style={{ flex: d }} />
            <span className="rounded-full bg-loss" style={{ flex: l }} />
          </>
        )}
      </div>
      <div className="mt-1 flex gap-2.5 text-[0.72rem] font-bold tabular">
        <span className="text-win">{w} {t.short.W}</span>
        <span className="text-draw">{d} {t.short.D}</span>
        <span className="text-loss">{l} {t.short.L}</span>
      </div>
    </div>
  );
}

export function Delta({ value, suffix = "" }: { value: number | null | undefined; suffix?: string }) {
  const v = value ?? 0;
  const cls = v > 0 ? "text-win" : v < 0 ? "text-loss" : "text-ink-muted";
  return <span className={`font-extrabold tabular ${cls}`}>{fmtDelta(v)}{suffix}</span>;
}

const RESULT_CLS = {
  W: "bg-win/15 text-win border-win/40",
  D: "bg-draw/15 text-draw border-draw/40",
  L: "bg-loss/15 text-loss border-loss/40",
} as const;

export async function ResultTag({ result, size = 34 }: { result: string; size?: number }) {
  const t = T[await getLang()];
  const k = result as keyof typeof RESULT_CLS;
  const r = k in RESULT_CLS ? { label: t.short[k], cls: RESULT_CLS[k], full: t.full[k] } : { label: "?", cls: "bg-black/20 text-ink-muted border-line", full: "?" };
  return (
    <span title={r.full} className={`grid shrink-0 place-items-center rounded-xl border font-display text-sm ${r.cls}`} style={{ width: size, height: size }}>
      {r.label}
    </span>
  );
}

export function StatTile({ label, value, tone, hint }: { label: string; value: ReactNode; tone?: "win" | "draw" | "loss" | "gold"; hint?: ReactNode }) {
  const color = tone === "win" ? "text-win" : tone === "draw" ? "text-draw" : tone === "loss" ? "text-loss" : tone === "gold" ? "text-gold-300" : "text-ink";
  return (
    <div className="rounded-2xl border border-line bg-black/20 px-4 py-3.5">
      <div className="label">{label}</div>
      <div className={`mt-1 font-display text-3xl leading-tight tabular ${color}`}>{value}</div>
      {hint && <div className="mt-0.5 text-xs text-ink-muted">{hint}</div>}
    </div>
  );
}

export function SectionTitle({ children, sub, right }: { children: ReactNode; sub?: ReactNode; right?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 className="title-game text-2xl sm:text-[1.7rem]">{children}</h2>
        {sub && <p className="mt-0.5 text-sm text-ink-dim">{sub}</p>}
      </div>
      {right}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="px-4 py-12 text-center text-ink-muted">{children}</div>;
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-2xl bg-white/5 ${className}`} />;
}

export function PageSkeleton() {
  return (
    <div className="space-y-5">
      <Skeleton className="h-28" />
      <Skeleton className="h-72" />
      <Skeleton className="h-48" />
    </div>
  );
}

/** base : chemin sans la langue (« /meta »). */
export async function KindTabs({ base: path, kind, extra = {} }: { base: string; kind: string | null; extra?: Record<string, string> }) {
  const lang = await getLang();
  const t = T[lang];
  const base = href(lang, path);
  const items: [string | null, string][] = [[null, t.all], ...Object.entries(KINDS[lang])];
  return (
    <nav className="flex flex-wrap gap-2" aria-label={t.kindNav}>
      {items.map(([k, label]) => {
        const params = new URLSearchParams(extra);
        if (k) params.set("kind", k);
        const qs = params.toString();
        const on = k === kind;
        return (
          <Link
            key={label}
            href={qs ? `${base}?${qs}` : base}
            aria-current={on ? "page" : undefined}
            className={`rounded-full border px-3.5 py-1.5 text-sm font-bold transition ${on ? "border-gold-300 bg-gold-300/15 text-gold-100" : "border-line text-ink-dim hover:border-line-strong hover:text-ink"}`}
          >
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

export async function Pagination({ page, pages, href }: { page: number; pages: number; href: (p: number) => string }) {
  if (pages <= 1) return null;
  const t = T[await getLang()];
  const nums = new Set<number>([1, pages]);
  for (let p = page - 2; p <= page + 2; p++) if (p >= 1 && p <= pages) nums.add(p);
  const list = [...nums].sort((a, b) => a - b);
  const cls = "grid h-10 min-w-10 place-items-center rounded-full border px-3 text-sm font-bold tabular";
  return (
    <nav className="mt-6 flex flex-wrap items-center justify-center gap-2" aria-label={t.pages}>
      {page > 1 && <Link className={`${cls} border-line text-ink-dim hover:text-ink`} href={href(page - 1)} rel="prev">‹</Link>}
      {list.map((p, i) => (
        <span key={p} className="contents">
          {i > 0 && list[i - 1] < p - 1 && <span className="text-ink-muted">…</span>}
          {p === page ? (
            <span className={`${cls} btn-pill border-transparent`} aria-current="page">{p}</span>
          ) : (
            <Link className={`${cls} border-line text-ink-dim hover:border-line-strong hover:text-ink`} href={href(p)}>{p}</Link>
          )}
        </span>
      ))}
      {page < pages && <Link className={`${cls} border-line text-ink-dim hover:text-ink`} href={href(page + 1)} rel="next">›</Link>}
    </nav>
  );
}

function PlayerName({ id, name, tag, lang }: { id: number | null; name: string; tag: string | null; lang: Lang }) {
  return id ? (
    <Link href={href(lang, `/player/${id}`)} className="font-bold text-ink hover:text-gold-300"><Tagged name={name} tag={tag} /></Link>
  ) : (
    <span className="font-bold text-ink"><Tagged name={name} tag={tag} /></span>
  );
}

/** Une ligne de match : hôte à gauche, score au centre, invité à droite. */
export async function MatchLine({ m, now }: { m: MatchRow; now: number }) {
  const lang = await getLang();
  const t = T[lang];
  const hostWon = m.score_host > m.score_guest;
  const guestWon = m.score_guest > m.score_host;
  return (
    <div className="group relative grid grid-cols-[1fr_auto_1fr] items-center gap-3 rounded-2xl border border-line bg-black/15 px-3 py-3 transition hover:border-line-strong hover:bg-black/25 sm:px-4">
      <div className="flex min-w-0 items-center justify-end gap-2.5 text-right">
        <div className="min-w-0">
          <div className={`relative z-10 truncate ${hostWon ? "" : "opacity-80"}`}><PlayerName id={m.host_id} name={m.host_name} tag={m.host_tag} lang={lang} /></div>
          {m.rated && <div className="text-xs"><Delta value={m.delta_host} suffix=" Elo" /></div>}
        </div>
        <TeamLogo animal={m.team_host} size={36} className="shrink-0" />
      </div>
      <Link href={href(lang, `/match/${m.id}`)} className="flex flex-col items-center px-1 after:absolute after:inset-0 after:content-['']" aria-label={t.vs(fmtName(m.host_name, m.host_tag), fmtName(m.guest_name, m.guest_tag))}>
        <span className="font-display text-2xl tabular text-ball">
          <span className={hostWon ? "text-gold-300" : ""}>{m.score_host}</span>
          <span className="mx-1 text-ink-muted">–</span>
          <span className={guestWon ? "text-gold-300" : ""}>{m.score_guest}</span>
        </span>
        <span className="flex items-center gap-1.5 text-[0.68rem] font-bold uppercase tracking-wider text-ink-muted">
          {m.forfeit ? <span className="text-loss">{t.forfeit}</span> : KINDS[lang][m.kind] ?? m.kind}
          <span aria-hidden>·</span>
          <span className="normal-case tracking-normal">{fmtAgo(m.played, now, lang)}</span>
        </span>
      </Link>
      <div className="flex min-w-0 items-center gap-2.5">
        <TeamLogo animal={m.team_guest} size={36} className="shrink-0" />
        <div className="min-w-0">
          <div className={`relative z-10 truncate ${guestWon ? "" : "opacity-80"}`}><PlayerName id={m.guest_id} name={m.guest_name} tag={m.guest_tag} lang={lang} /></div>
          {m.rated && <div className="text-xs"><Delta value={m.delta_guest} suffix=" Elo" /></div>}
        </div>
      </div>
    </div>
  );
}
