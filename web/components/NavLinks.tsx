"use client";

// Navigation principale. Les compétitions (ligues, tournois) et les pages de stats (records, méta, patch) sont rangées
// dans deux menus déroulants à partir de sm. Sur téléphone, toutes les pages restent à plat dans une barre qui défile : un menu déroulant y serait coupé.
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { dict, href, stripLang, type Lang } from "@/lib/i18n";
import { useLang } from "@/lib/use-lang";

const MAIN = ["/", "/classement", "/direct", "/matches"] as const;
const COMPETE = ["/ligues", "/tournois"] as const;
const MORE = ["/records", "/meta", "/patch"] as const;
type NavPath = (typeof MAIN)[number] | (typeof COMPETE)[number] | (typeof MORE)[number];

const T = dict(
  { "/": "Accueil", "/classement": "Classement", "/direct": "En direct", "/matches": "Matchs", "/ligues": "Ligues", "/tournois": "Tournois", "/records": "Records", "/meta": "Méta", "/patch": "Patch", more: "Stats", compete: "Compétitions", nav: "Navigation principale",
    hint: { "/ligues": "Jusqu'à 16 joueurs avec l'IA, puis playoffs", "/tournois": "16 joueurs, poules puis élimination directe", "/records": "Hall of Fame : les meilleures perfs", "/meta": "Équipes, supers et tactiques qui gagnent", "/patch": "Changements d'équilibrage" } as Record<string, string> },
  {
    en: { "/": "Home", "/classement": "Ladder", "/direct": "Live", "/matches": "Matches", "/ligues": "Leagues", "/tournois": "Tournaments", "/records": "Records", "/meta": "Meta", "/patch": "Patch", more: "Stats", compete: "Competitions", nav: "Main navigation",
      hint: { "/ligues": "Up to 16 players with the AI, then playoffs", "/tournois": "16 players, groups then knockout", "/records": "Hall of Fame: the best performances", "/meta": "Winning teams, supers and tactics", "/patch": "Balance changes" } },
    pl: { "/": "Start", "/classement": "Ranking", "/direct": "Na żywo", "/matches": "Mecze", "/ligues": "Ligi", "/tournois": "Turnieje", "/records": "Rekordy", "/meta": "Meta", "/patch": "Patch", more: "Statystyki", compete: "Rozgrywki", nav: "Nawigacja główna",
      hint: { "/ligues": "Do 16 graczy z SI, potem play-offy", "/tournois": "16 graczy, grupy, potem pucharowo", "/records": "Hall of Fame: najlepsze wyniki", "/meta": "Zwycięskie drużyny, supery i taktyki", "/patch": "Zmiany balansu" } },
  },
);

const isActive = (p: NavPath, path: string) =>
  p === "/" ? path === "/" : path.startsWith(p) || (p === "/matches" && path.startsWith("/match/"));

const pill = (active: boolean) =>
  `whitespace-nowrap rounded-full px-3 py-1.5 font-display text-[1.02rem] tracking-wide transition ${
    active ? "btn-pill px-4" : "text-ink-dim hover:bg-white/5 hover:text-ink"
  }`;

export default function NavLinks() {
  return <NavLinksView lang={useLang()} path={stripLang(usePathname())} />;
}

/** Version sans lien actif, servie dans la coquille statique avant que le chemin soit connu. path : sans la langue. */
export function NavLinksView({ lang, path }: { lang: Lang; path: string }) {
  const t = T[lang];
  const link = (p: NavPath, extra = "") => (
    <Link key={p} href={href(lang, p)} aria-current={isActive(p, path) ? "page" : undefined} className={`${pill(isActive(p, path))} ${extra}`}>
      {t[p]}
    </Link>
  );
  return (
    <nav className="flex items-center gap-1 overflow-x-auto sm:overflow-visible" aria-label={t.nav}>
      {MAIN.map((p) => link(p))}
      {COMPETE.map((p) => link(p, "sm:hidden"))}
      <Dropdown lang={lang} path={path} items={COMPETE} label={t.compete} />
      {MORE.map((p) => link(p, "sm:hidden"))}
      <Dropdown lang={lang} path={path} items={MORE} label={t.more} />
    </nav>
  );
}

/** Menu déroulant (à partir de sm) : son titre devient celui de la page ouverte quand elle en fait partie. */
function Dropdown({ lang, path, items, label }: { lang: Lang; path: string; items: readonly NavPath[]; label: string }) {
  const t = T[lang];
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const active = items.some((p) => isActive(p, path));

  // se ferme au choix d'une page, au clic dehors et sur Échap
  useEffect(() => {
    if (!open) return;
    const click = (e: PointerEvent) => {
      if (!box.current?.contains(e.target as Node)) setOpen(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("pointerdown", click);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", click);
      document.removeEventListener("keydown", key);
    };
  }, [open]);

  return (
    <div ref={box} className="relative hidden sm:block">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="true"
        onClick={() => setOpen((o) => !o)}
        className={`${pill(active)} inline-flex items-center gap-1`}
      >
        {active ? t[items.find((p) => isActive(p, path))!] : label}
        <svg viewBox="0 0 10 6" className={`size-2.5 transition ${open ? "rotate-180" : ""}`} aria-hidden>
          <path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      {open && (
        <div className="absolute right-0 top-full z-50 mt-2 w-64 rounded-2xl border border-line-strong bg-grass-950/95 p-1.5 shadow-2xl backdrop-blur-md">
          {items.map((p) => (
            <Link
              key={p}
              href={href(lang, p)}
              aria-current={isActive(p, path) ? "page" : undefined}
              onClick={() => setOpen(false)}
              className={`block rounded-xl px-3 py-2 transition hover:bg-white/5 ${isActive(p, path) ? "bg-white/10" : ""}`}
            >
              <span className={`block font-display text-[1.02rem] tracking-wide ${isActive(p, path) ? "text-gold-300" : "text-ink"}`}>{t[p]}</span>
              <span className="block text-xs text-ink-muted">{t.hint[p]}</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
