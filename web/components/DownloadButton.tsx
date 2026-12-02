import { Download } from "lucide-react";
import { connection } from "next/server";
import { fmtDay } from "@/lib/game";
import { count, dict, type Lang, type PluralForms } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { fmtSize, getRelease, RELEASES_URL } from "@/lib/release";

const T = dict(
  {
    download: "Télécharger le mod",
    version: (v: string) => `Version ${v}`,
    of: (d: string) => `du ${d}`,
    downloads: { one: "téléchargement", other: "téléchargements" } as PluralForms,
    latest: "Dernière version sur GitHub",
    notes: "notes de version",
  },
  {
    en: {
      download: "Download the mod",
      version: (v) => `Version ${v}`,
      of: (d) => `from ${d}`,
      downloads: { one: "download", other: "downloads" } as PluralForms,
      latest: "Latest version on GitHub",
      notes: "release notes",
    },
    pl: {
      download: "Pobierz moda",
      version: (v) => `Wersja ${v}`,
      of: (d) => `z ${d}`,
      downloads: { one: "pobranie", few: "pobrania", many: "pobrań", other: "pobrania" },
      latest: "Najnowsza wersja na GitHubie",
      notes: "informacje o wydaniu",
    },
  },
);

export function DownloadButtonFallback({ lang }: { lang: Lang }) {
  return (
    <div className="flex flex-col items-start gap-2">
      <a href={RELEASES_URL} className="btn-pill h-16 px-9 text-2xl">
        <Download className="size-6" strokeWidth={3} aria-hidden /> {T[lang].download}
      </a>
      <span className="h-4" />
    </div>
  );
}

/** Gros bouton de téléchargement : dernière Release GitHub (version, date, taille, téléchargements). */
export default async function DownloadButton() {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const r = await getRelease();
  const details = [
    r.tag && t.version(r.tag.replace(/^v/i, "")),
    r.publishedAt && t.of(fmtDay(r.publishedAt, lang)),
    fmtSize(r.size, lang),
    r.downloads != null && count(lang, r.downloads, t.downloads),
  ].filter(Boolean);
  return (
    <div className="flex flex-col items-start gap-2">
      <a href={r.downloadUrl} className="btn-pill h-16 px-9 text-2xl">
        <Download className="size-6" strokeWidth={3} aria-hidden /> {t.download}
      </a>
      <span className="text-xs font-semibold text-ink-dim">
        {details.length ? details.join(" · ") : t.latest}
        {" · "}
        <a href={r.pageUrl} className="underline decoration-line-strong underline-offset-2 hover:text-gold-300">
          {t.notes}
        </a>
      </span>
    </div>
  );
}
