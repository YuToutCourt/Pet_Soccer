"use client";

// Choix de la langue dans l'en-tête : un bouton avec le drapeau de la langue courante, qui ouvre la liste des
// langues (la même page en FR, EN ou PL). proxy.ts retient le choix dans un cookie.
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { ChevronDown } from "lucide-react";
import { href, LANG_NAMES, LANGS, stripLang, type Lang } from "@/lib/i18n";
import { useLang } from "@/lib/use-lang";

/** Drapeaux (public/img). */
const FLAGS: Record<Lang, string> = { fr: "france.png", en: "english.webp", pl: "polish.webp" };

const LABEL: Record<Lang, string> = { fr: "Langue", en: "Language", pl: "Język" };

function Flag({ lang }: { lang: Lang }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/img/${FLAGS[lang]}`} alt="" width={22} height={15} className="h-[15px] w-[22px] shrink-0 rounded-[3px] object-cover shadow-[0_0_0_1px_rgba(0,0,0,0.35)]" />;
}

export default function LangSwitch() {
  const qs = useSearchParams().toString();
  return <LangSwitchView lang={useLang()} path={stripLang(usePathname())} query={qs} />;
}

/** path : chemin sans la langue. Sert aussi de coquille statique (menu fermé) avant que le chemin soit connu. */
export function LangSwitchView({ lang, path, query = "" }: { lang: Lang; path: string; query?: string }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const listId = useId();

  // clic ailleurs ou Échap : le menu se ferme
  useEffect(() => {
    if (!open) return;
    const click = (e: MouseEvent) => {
      if (box.current && !box.current.contains(e.target as Node)) setOpen(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", click);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("mousedown", click);
      document.removeEventListener("keydown", key);
    };
  }, [open]);

  return (
    <div ref={box} className="relative shrink-0">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-controls={listId}
        aria-label={`${LABEL[lang]} : ${LANG_NAMES[lang]}`}
        title={LABEL[lang]}
        className={`flex h-9 items-center gap-1.5 rounded-full border bg-black/30 pl-2.5 pr-2 transition hover:border-line-strong ${open ? "border-gold-300" : "border-line"}`}
      >
        <Flag lang={lang} />
        <ChevronDown className={`size-3.5 text-ink-dim transition ${open ? "rotate-180" : ""}`} aria-hidden />
      </button>
      {open && (
        <ul id={listId} aria-label={LABEL[lang]} className="absolute right-0 top-full z-50 mt-1.5 min-w-40 rounded-2xl border border-line-strong bg-grass-950/95 p-1.5 shadow-2xl backdrop-blur-md">
          {LANGS.map((l) => (
            <li key={l}>
              <Link
                href={`${href(l, path)}${query ? `?${query}` : ""}`}
                hrefLang={l}
                lang={l}
                onClick={() => setOpen(false)}
                aria-current={l === lang ? "true" : undefined}
                className={`flex items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-sm font-bold transition ${l === lang ? "bg-gold-300/15 text-gold-100" : "text-ink-dim hover:bg-white/10 hover:text-ink"}`}
              >
                <Flag lang={l} />
                {LANG_NAMES[l]}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
