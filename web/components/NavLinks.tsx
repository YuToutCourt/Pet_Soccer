"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { dict, href, stripLang, type Lang } from "@/lib/i18n";
import { useLang } from "@/lib/use-lang";

const PATHS = ["/", "/classement", "/direct", "/matches", "/meta", "/patch"] as const;

const T = dict(
  { "/": "Accueil", "/classement": "Classement", "/direct": "En direct", "/matches": "Matchs", "/meta": "Méta", "/patch": "Patch", nav: "Navigation principale" },
  {
    en: { "/": "Home", "/classement": "Ladder", "/direct": "Live", "/matches": "Matches", "/meta": "Meta", "/patch": "Patch", nav: "Main navigation" },
    pl: { "/": "Start", "/classement": "Ranking", "/direct": "Na żywo", "/matches": "Mecze", "/meta": "Meta", "/patch": "Patch", nav: "Nawigacja główna" },
  },
);

export default function NavLinks() {
  return <NavLinksView lang={useLang()} path={stripLang(usePathname())} />;
}

/** Version sans lien actif, servie dans la coquille statique avant que le chemin soit connu. path : sans la langue. */
export function NavLinksView({ lang, path }: { lang: Lang; path: string }) {
  const t = T[lang];
  return (
    <nav className="flex items-center gap-1 overflow-x-auto" aria-label={t.nav}>
      {PATHS.map((p) => {
        const active = p === "/" ? path === "/" : path.startsWith(p) || (p === "/matches" && path.startsWith("/match/"));
        return (
          <Link
            key={p}
            href={href(lang, p)}
            aria-current={active ? "page" : undefined}
            className={`whitespace-nowrap rounded-full px-3 py-1.5 font-display text-[1.02rem] tracking-wide transition ${
              active ? "btn-pill px-4" : "text-ink-dim hover:bg-white/5 hover:text-ink"
            }`}
          >
            {t[p]}
          </Link>
        );
      })}
    </nav>
  );
}
