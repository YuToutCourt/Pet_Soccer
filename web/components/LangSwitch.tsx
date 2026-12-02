"use client";

// Choix de la langue dans l'en-tête : la même page en FR, EN ou PL. proxy.ts retient le choix dans un cookie.
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { href, LANG_NAMES, LANGS, stripLang, type Lang } from "@/lib/i18n";
import { useLang } from "@/lib/use-lang";

/** Drapeaux (public/img). */
const FLAGS: Record<Lang, string> = { fr: "france.png", en: "english.webp", pl: "polish.webp" };

export default function LangSwitch() {
  const qs = useSearchParams().toString();
  return <LangSwitchView lang={useLang()} path={stripLang(usePathname())} query={qs} />;
}

/** path : chemin sans la langue. */
export function LangSwitchView({ lang, path, query = "" }: { lang: Lang; path: string; query?: string }) {
  return (
    <nav aria-label="Language / Langue / Język" className="flex shrink-0 items-center gap-0.5 rounded-full border border-line bg-black/30 p-0.5">
      {LANGS.map((l) => {
        const on = l === lang;
        return (
          <Link
            key={l}
            href={`${href(l, path)}${query ? `?${query}` : ""}`}
            hrefLang={l}
            lang={l}
            title={LANG_NAMES[l]}
            aria-label={LANG_NAMES[l]}
            aria-current={on ? "true" : undefined}
            className={`grid place-items-center rounded-full p-1 transition ${
              on ? "bg-gold-300/25 ring-2 ring-gold-300" : "opacity-55 grayscale-[40%] hover:opacity-100 hover:grayscale-0"
            }`}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={`/img/${FLAGS[l]}`} alt="" width={22} height={15} className="h-[15px] w-[22px] rounded-[3px] object-cover shadow-[0_0_0_1px_rgba(0,0,0,0.35)]" />
          </Link>
        );
      })}
    </nav>
  );
}
