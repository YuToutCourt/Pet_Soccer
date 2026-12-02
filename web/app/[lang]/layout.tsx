import type { Metadata, Viewport } from "next";
import { Lilita_One, Nunito } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";
import { DiscordBadge, DiscordIcon, DISCORD_URL } from "@/components/Discord";
import LangSwitch, { LangSwitchView } from "@/components/LangSwitch";
import LogoOnline from "@/components/LogoOnline";
import NavLinks, { NavLinksView } from "@/components/NavLinks";
import PlayerSearch from "@/components/PlayerSearch";
import ServerStatus from "@/components/ServerStatus";
import { dict, href, LANGS, OG_LOCALE } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { REPO } from "@/lib/release";
import { LangProvider } from "@/lib/use-lang";
import "../globals.css";

const lilita = Lilita_One({ variable: "--font-lilita", weight: "400", subsets: ["latin", "latin-ext"] });
const nunito = Nunito({ variable: "--font-nunito", subsets: ["latin", "latin-ext"] });

const T = dict(
  {
    description:
      "Le mod communautaire de Pet Soccer : multijoueur en ligne, classement Elo, tactiques, Ligue, Survie et succès. Téléchargement et statistiques des matchs.",
    ogDescription: "Une seconde vie pour Pet Soccer : en ligne, classement Elo, tactiques, Ligue et Survie.",
    home: "Pet Soccer Online, accueil",
    footer: "mod communautaire de Pet Soccer (Techland, 2002)",
    source: "Code source sur GitHub",
  },
  {
    en: {
      description:
        "The Pet Soccer community mod: online multiplayer, Elo ladder, tactics, League, Survival and achievements. Download and match statistics.",
      ogDescription: "A second life for Pet Soccer: online play, Elo ladder, tactics, League and Survival.",
      home: "Pet Soccer Online, home",
      footer: "community mod for Pet Soccer (Techland, 2002)",
      source: "Source code on GitHub",
    },
    pl: {
      description:
        "Społecznościowy mod do Pet Soccer: gra wieloosobowa online, ranking Elo, taktyka, Liga, Przetrwanie i osiągnięcia. Pobieranie i statystyki meczów.",
      ogDescription: "Drugie życie Pet Soccer: gra online, ranking Elo, taktyka, Liga i Przetrwanie.",
      home: "Pet Soccer Online, strona główna",
      footer: "społecznościowy mod do Pet Soccer (Techland, 2002)",
      source: "Kod źródłowy na GitHubie",
    },
  },
);

export async function generateStaticParams() {
  return LANGS.map((lang) => ({ lang }));
}

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  const t = T[lang];
  return {
    metadataBase: new URL(process.env.SITE_URL ?? "http://localhost:8080"),
    title: { default: "Pet Soccer Online", template: "%s · Pet Soccer Online" },
    description: t.description,
    alternates: { languages: Object.fromEntries(LANGS.map((l) => [l, href(l, "/")])) },
    openGraph: {
      title: "Pet Soccer Online",
      description: t.ogDescription,
      images: ["/img/screens/match.jpg"],
      locale: OG_LOCALE[lang],
      alternateLocale: LANGS.filter((l) => l !== lang).map((l) => OG_LOCALE[l]),
      type: "website",
    },
  };
}

export const viewport: Viewport = { themeColor: "#062611" };

export default async function RootLayout({ children }: LayoutProps<"/[lang]">) {
  const lang = await getLang();
  const t = T[lang];
  return (
    <html lang={lang} className={`${lilita.variable} ${nunito.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col font-sans">
        <LangProvider lang={lang}>
        <header className="sticky top-0 z-40 border-b border-line bg-grass-950/80 backdrop-blur-md">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 lg:flex-nowrap gap-y-2 px-4 py-2">
            <Link href={href(lang, "/")} aria-label={t.home} className="shrink-0 py-1">
              <LogoOnline width={118} />
            </Link>
            <div className="order-3 -mx-4 w-[calc(100%+2rem)] px-4 sm:order-none sm:mx-0 sm:w-auto sm:px-0 lg:min-w-0 lg:shrink">
              <Suspense fallback={<NavLinksView lang={lang} path="" />}>
                <NavLinks />
              </Suspense>
            </div>
            <div className="ml-auto flex shrink-0 items-center gap-3">
              <div className="hidden xl:block">
                <Suspense fallback={null}>
                  <ServerStatus />
                </Suspense>
              </div>
              <PlayerSearch />
              <Suspense fallback={<LangSwitchView lang={lang} path="/" />}>
                <LangSwitch />
              </Suspense>
              <DiscordBadge lang={lang} />
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">{children}</main>

        <footer className="border-t border-line bg-grass-950/70">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-6 text-sm text-ink-muted">
            <p>
              <span className="font-display text-ink-dim">Pet Soccer Online</span> · {t.footer}
            </p>
            <div className="flex flex-wrap items-center gap-5">
              <a href={DISCORD_URL} className="inline-flex items-center gap-2 font-bold text-ink-dim hover:text-gold-300" target="_blank" rel="noreferrer">
                <DiscordIcon className="size-4" /> Discord
              </a>
              <a href={`https://github.com/${REPO}`} className="font-bold text-ink-dim hover:text-gold-300" target="_blank" rel="noreferrer">
                {t.source}
              </a>
            </div>
          </div>
        </footer>
        </LangProvider>
      </body>
    </html>
  );
}
