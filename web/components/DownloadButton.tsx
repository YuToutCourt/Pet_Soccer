import { connection } from "next/server";
import { fmtDay } from "@/lib/game";
import { count, dict, type Lang, type PluralForms } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { APK_DOWNLOAD_URL, fmtSize, getApkRelease, getRelease, RELEASES_URL } from "@/lib/release";
import { APK_URL, getApkSize, LINUX_FILE_URL } from "@/lib/download";

const T = dict(
  {
    windows: "Windows",
    linux: "Linux",
    windowsHint: "Installateur du mod (il faut avoir le jeu)",
    androidHint: "Android · APK de test en solo",
    androidNotice: "Cette version de test est incomplète et contient des bugs. Le mode multijoueur est indisponible. Sur Android, le jeu utilise un moteur différent de celui des versions Windows et Linux.",
    linuxHint: "Script install.sh : trouve ou télécharge le jeu, applique le mod, lance avec Proton ou wine",
    linuxRun: "Linux : lance bash install.sh dans un terminal",
    version: (v: string) => `Version ${v}`,
    of: (d: string) => `du ${d}`,
    downloads: { one: "téléchargement", other: "téléchargements" } as PluralForms,
    latest: "Dernière version sur GitHub",
    notes: "notes de version",
  },
  {
    en: {
      windows: "Windows",
      linux: "Linux",
      windowsHint: "Mod installer (you need the game)",
      androidHint: "Android · Single-player test APK",
      androidNotice: "This test build is incomplete and contains bugs. Multiplayer is unavailable. This Android version uses a different game engine from the Windows and Linux versions.",
      linuxHint: "install.sh script: finds or downloads the game, applies the mod, runs it with Proton or wine",
      linuxRun: "Linux: run bash install.sh in a terminal",
      version: (v) => `Version ${v}`,
      of: (d) => `from ${d}`,
      downloads: { one: "download", other: "downloads" } as PluralForms,
      latest: "Latest version on GitHub",
      notes: "release notes",
    },
    pl: {
      windows: "Windows",
      linux: "Linux",
      windowsHint: "Instalator moda (potrzebna jest gra)",
      androidHint: "Android · Testowy APK do gry solo",
      androidNotice: "Ta wersja testowa jest niekompletna i zawiera błędy. Tryb wieloosobowy jest niedostępny. Wersja na Androida korzysta z innego silnika gry niż wersje na Windows i Linuksa.",
      linuxHint: "Skrypt install.sh: znajdzie lub pobierze grę, zainstaluje moda, uruchomi przez Proton lub wine",
      linuxRun: "Linux: uruchom bash install.sh w terminalu",
      version: (v) => `Wersja ${v}`,
      of: (d) => `z ${d}`,
      downloads: { one: "pobranie", few: "pobrania", many: "pobrań", other: "pobrania" },
      latest: "Najnowsza wersja na GitHubie",
      notes: "informacje o wydaniu",
    },
  },
);

const OS_LOGO = { android: "/img/android_logo.png", windows: "/img/windows_logo.png", linux: "/img/linux_logo.webp" } as const;

/** Une pilule dorée par système : logo + nom. */
function OsButton({ os, href, label, hint }: { os: keyof typeof OS_LOGO; href: string; label: string; hint: string }) {
  return (
    <a href={href} download={os === "android" || undefined} title={hint} className="btn-pill h-16 px-8 text-2xl">
      <img
        src={OS_LOGO[os]}
        alt=""
        width={28}
        height={28}
        className="relative size-7 object-contain drop-shadow-[0_1px_0_rgba(255,255,255,0.45)]"
      />
      {label}
    </a>
  );
}

function Buttons({ lang, windowsUrl, apk }: { lang: Lang; windowsUrl: string; apk?: { url: string } | null }) {
  const t = T[lang];
  return (
    <div className="flex flex-wrap gap-3">
      <OsButton os="windows" href={windowsUrl} label={t.windows} hint={t.windowsHint} />
      <OsButton os="linux" href={LINUX_FILE_URL} label={t.linux} hint={t.linuxHint} />
      {apk && (
        <OsButton os="android" href={apk.url} label="Android" hint={t.androidNotice} />
      )}
    </div>
  );
}

export function DownloadButtonFallback({ lang }: { lang: Lang }) {
  return (
    <div className="flex flex-col items-start gap-2">
      <Buttons lang={lang} windowsUrl={RELEASES_URL} />
      <span className="h-4" />
    </div>
  );
}

/** Téléchargement : Windows (installeur du VPS, sinon dernière Release GitHub), Linux (install.sh), Android (APK de la dernière Release du jeu). */
export default async function DownloadButton() {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const [r, apkRelease, apkSize] = await Promise.all([getRelease(), getApkRelease(), getApkSize()]);
  // l'APK vient de /api/apk (l'asset de la dernière Release du jeu, dépôt privé) ; à défaut (pas de jeton sur ce
  // serveur, GitHub muet, pas d'APK publié) du fichier déposé dans downloads/ par l'administrateur
  const apk = apkRelease
    ? {
        url: APK_DOWNLOAD_URL,
        details: [t.androidHint, fmtSize(apkRelease.size, lang), apkRelease.tag.replace(/^v/i, "")].filter(Boolean).join(" · "),
      }
    : apkSize != null
      ? { url: APK_URL, details: [t.androidHint, fmtSize(apkSize, lang)].filter(Boolean).join(" · ") }
      : null;
  const details = [
    r.tag && t.version(r.tag.replace(/^v/i, "")),
    r.publishedAt && t.of(fmtDay(r.publishedAt, lang)),
    fmtSize(r.size, lang),
    r.downloads != null && count(lang, r.downloads, t.downloads),
  ].filter(Boolean);
  return (
    <div className="flex flex-col items-start gap-2">
      <Buttons lang={lang} windowsUrl={r.downloadUrl} apk={apk} />
      <span className="text-xs font-semibold text-ink-dim">
        {details.length ? details.join(" · ") : t.latest}
        {" · "}
        <a href={r.pageUrl} className="underline decoration-line-strong underline-offset-2 hover:text-gold-300">
          {t.notes}
        </a>
      </span>
      <span className="text-xs font-semibold text-ink-dim">{t.linuxRun}</span>
      {apk && (
        <span className="text-xs font-semibold text-ink-dim">
          <strong className="text-gold-300">{apk.details}</strong>
          <span className="mt-1 block max-w-xl">{t.androidNotice}</span>
        </span>
      )}
    </div>
  );
}
