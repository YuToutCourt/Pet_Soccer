"use client";

// Recherche de joueur avec menu déroulant : les pseudos proposés arrivent pendant la frappe (/api/players).
// Entrée sans suggestion choisie : le formulaire part vers /classement?q=… (qui ouvre le profil s'il n'y a qu'un joueur).
// compareWith : mode « comparer avec… » du profil, le joueur choisi ouvre le face-à-face /h2h/<compareWith>/<choisi>.
import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { Search } from "lucide-react";
import { RankBadge, TeamLogo } from "@/components/Badges";
import { Tagged } from "@/components/Tagged";
import { tierOf } from "@/lib/game";
import { count, dict, href, type PluralForms } from "@/lib/i18n";
import type { PlayerHit } from "@/lib/queries";
import { useLang } from "@/lib/use-lang";

const T = dict(
  {
    placeholder: "Un joueur…",
    filterPlaceholder: "Filtrer par pseudo…",
    label: "Rechercher un joueur",
    filterLabel: "Nom du joueur",
    filter: "Filtrer",
    found: "Joueurs trouvés",
    unranked: "pas encore classé",
    matches: { one: "match", other: "matchs" } as PluralForms,
    compare: "Comparer avec…",
    compareLabel: "Face-à-face avec un autre joueur",
  },
  {
    en: {
      placeholder: "A player…",
      filterPlaceholder: "Filter by name…",
      label: "Search for a player",
      filterLabel: "Player name",
      filter: "Filter",
      found: "Players found",
      unranked: "not ranked yet",
      matches: { one: "match", other: "matches" } as PluralForms,
      compare: "Compare with…",
      compareLabel: "Head-to-head with another player",
    },
    pl: {
      placeholder: "Gracz…",
      filterPlaceholder: "Filtruj po nicku…",
      label: "Szukaj gracza",
      filterLabel: "Nick gracza",
      filter: "Filtruj",
      found: "Znalezieni gracze",
      unranked: "jeszcze bez rankingu",
      matches: { one: "mecz", few: "mecze", many: "meczów", other: "meczu" },
      compare: "Porównaj z…",
      compareLabel: "Bezpośrednie starcia z innym graczem",
    },
  },
);

export default function PlayerSearch({ variant = "header", defaultValue = "", rank = null, solo = false, compareWith }: { variant?: "header" | "filter"; defaultValue?: string; rank?: string | null; solo?: boolean; compareWith?: number }) {
  const router = useRouter();
  const lang = useLang();
  const t = T[lang];
  const listId = useId();
  const [q, setQ] = useState(defaultValue);
  const [hits, setHits] = useState<PlayerHit[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const box = useRef<HTMLFormElement>(null);

  // suggestions, 150 ms après la dernière touche ; une réponse en retard sur la saisie est ignorée
  useEffect(() => {
    const text = q.trim();
    if (!text) return;
    const ctrl = new AbortController();
    const timer = setTimeout(() => {
      fetch(`/api/players?q=${encodeURIComponent(text)}`, { signal: ctrl.signal })
        .then((r) => (r.ok ? r.json() : []))
        .then((rows: PlayerHit[]) => {
          setHits(compareWith != null ? rows.filter((r) => r.id !== compareWith) : rows);
          setActive(-1);
        })
        .catch(() => {});
    }, 150);
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [q, compareWith]);

  // clic ailleurs : le menu se ferme
  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (box.current && !box.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const shown = open && q.trim() !== "" && hits.length > 0;
  const go = (h: PlayerHit) => {
    setOpen(false);
    if (variant === "header") {
      setQ("");
      setHits([]);
    }
    router.push(href(lang, compareWith != null ? `/h2h/${compareWith}/${h.id}` : `/player/${h.id}`));
  };

  const onKey = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Escape") {
      setOpen(false);
      return;
    }
    if (!shown) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((a) => (a + 1) % hits.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => (a <= 0 ? hits.length - 1 : a - 1));
    } else if (e.key === "Enter" && active >= 0) {
      e.preventDefault();
      go(hits[active]);
    }
  };

  const header = variant === "header";
  const compare = compareWith != null;
  // en mode comparaison, Entrée sans choix prend la première suggestion (pas de page de recherche)
  const onSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    if (!compare) return;
    e.preventDefault();
    if (hits.length) go(hits[active >= 0 ? active : 0]);
  };
  return (
    <form ref={box} action={href(lang, "/classement")} method="get" role="search" onSubmit={onSubmit} className={header ? "relative" : "relative flex flex-1 gap-2 sm:max-w-md"}>
      {header && <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-muted" aria-hidden />}
      {rank && <input type="hidden" name="rang" value={rank} />}
      {solo && <input type="hidden" name="mode" value="solo" />}
      <input
        type="search"
        name="q"
        value={q}
        onChange={(e) => {
          setQ(e.target.value);
          setOpen(true);
          if (!e.target.value.trim()) setHits([]);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKey}
        autoComplete="off"
        role="combobox"
        aria-expanded={shown}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={shown && active >= 0 ? `${listId}-${active}` : undefined}
        placeholder={compare ? t.compare : header ? t.placeholder : t.filterPlaceholder}
        aria-label={compare ? t.compareLabel : header ? t.label : t.filterLabel}
        className={
          header
            ? "h-9 w-36 rounded-full border border-line bg-black/30 pl-9 pr-3 text-sm text-ink placeholder:text-ink-muted transition-[width] focus:w-48 focus:border-gold-300 focus:outline-none sm:w-40 sm:focus:w-52"
            : "h-10 min-w-0 flex-1 rounded-full border border-line bg-black/30 px-4 text-sm placeholder:text-ink-muted focus:border-gold-300 focus:outline-none"
        }
      />
      {!header && !compare && <button type="submit" className="btn-pill h-10 px-5 text-base">{t.filter}</button>}
      {shown && (
        <ul
          id={listId}
          role="listbox"
          aria-label={t.found}
          className={`absolute top-full z-50 mt-1.5 max-h-80 w-72 max-w-[calc(100vw-2rem)] overflow-y-auto rounded-2xl border border-line-strong bg-grass-950/95 p-1.5 shadow-2xl backdrop-blur-md ${header ? "right-0" : "left-0"}`}
        >
          {hits.map((h, i) => {
            const tier = tierOf(h.elo, lang);
            return (
              <li
                key={h.id}
                id={`${listId}-${i}`}
                role="option"
                aria-selected={i === active}
                onMouseEnter={() => setActive(i)}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => go(h)}
                className={`flex cursor-pointer items-center gap-2.5 rounded-xl px-2.5 py-1.5 ${i === active ? "bg-white/10" : ""}`}
              >
                <RankBadge elo={h.elo} lang={lang} size={28} />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-bold text-ink"><Tagged name={h.name} tag={h.tag} /></span>
                  <span className="block text-xs text-ink-muted">
                    {h.games > 0 ? (
                      <>
                        <span style={{ color: tier.rank.color }}>{tier.label}</span> · {h.elo} Elo · {count(lang, h.games, t.matches)}
                      </>
                    ) : (
                      t.unranked
                    )}
                  </span>
                </span>
                <TeamLogo animal={h.team} size={24} />
              </li>
            );
          })}
        </ul>
      )}
    </form>
  );
}
