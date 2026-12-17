import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { Tagged } from "@/components/Tagged";
import { connection } from "next/server";
import { Suspense } from "react";
import { nowSec } from "@/lib/game";
import { ArrowRight, Brain, Globe2, Medal, Swords, Trophy, Users } from "lucide-react";
import { DiscordIcon, DISCORD_URL } from "@/components/Discord";
import { SocialBadges, SOCIAL_URLS } from "@/components/Socials";
import DownloadButton, { DownloadButtonFallback } from "@/components/DownloadButton";
import LogoOnline from "@/components/LogoOnline";
import ServerStatus from "@/components/ServerStatus";
import { Empty, MatchLine, RankBadge, SectionTitle, Skeleton, TeamLogo } from "@/components/ui";
import { dict, href, LANGS, num, type Lang } from "@/lib/i18n";
import { getLang } from "@/lib/lang";
import { REPO } from "@/lib/release";
import { DESC, OG_IMAGE, pageMeta, SITE_NAME, SITE_URL } from "@/lib/seo";
import { getLeaderboard, getMatches, getTotals } from "@/lib/queries";

const ICONS = [Globe2, Trophy, Brain, Medal];
const SCREEN_FILES = ["match.jpg", "online.jpg", "tactics.jpg", "league.jpg", "profile.jpg", "menu.jpg"];

const T = dict(
  {
    features: [
      {
        title: "En ligne",
        items: [
          "Salons privés à code de 4 lettres pour jouer entre amis",
          "Partie rapide classée : file d'attente par Elo",
          "Liaison directe entre les jeux, sinon relais par le serveur",
          "Pause de 30 s à la mi-temps pour revoir sa tactique",
        ],
      },
      {
        title: "Modes de jeu",
        items: [
          "Ligue : 16 équipes puis playoffs à double élimination",
          "Survie : enchaîne les manches, l'IA monte au niveau 10 et au-delà",
          "Les modes d'origine restent là",
        ],
      },
      {
        title: "Gameplay",
        items: [
          "Écran Tactique : rôles, schémas, placements par situation",
          "Appels en profondeur, une-deux, passe dans la course",
          "Difficultés Expert, Maître et Légende",
          "Hors-jeu « doux », stats d'équipes qui comptent vraiment",
        ],
      },
      {
        title: "Progression",
        items: [
          "Classement Elo, 7 rangs à 3 divisions, de Bois à Challenger",
          "Stats de match et écran Profil",
          "39 succès à débloquer",
          "Deux nouvelles équipes : Real Pandrid et Borussia Tigermund",
        ],
      },
    ],
    screens: [
      "Un match en cours",
      "En ligne : salons et partie rapide",
      "Tactique : rôles et placements",
      "Ligue : 16 équipes puis playoffs",
      "Profil : bilan et derniers matchs",
      "Menu principal avec ton rang",
    ],
    heroTitle: <>Une seconde vie pour <span className="title-gold">Pet Soccer</span></>,
    heroText:
      "Le mod communautaire du jeu de foot animalier de 2002 : matchs en ligne, classement Elo, vraies tactiques, mode Ligue, mode Survie, succès et une IA bien plus coriace.",
    ladder: "Classement",
    heroAlt: "Un match en cours dans Pet Soccer Online",
    server: "Serveur…",
    installSub: "Deux minutes, et tu es sur le terrain.",
    install: "Installation",
    featuresSub: "Tout ce que le mod ajoute au jeu d'origine.",
    featuresTitle: "Ce que le mod ajoute",
    screensTitle: "En images",
    totals: ["Joueurs classés", "Matchs joués", "Buts marqués"],
    allLadder: "Tout le classement →",
    noPlayer: "Pas encore de joueur classé.",
    allMatches: "Tous les matchs →",
    latest: "Derniers matchs",
    noMatch: "Aucun match pour le moment.",
  },
  {
    en: {
      features: [
        {
          title: "Online",
          items: [
            "Private rooms with a 4-letter code to play with friends",
            "Ranked quick match: Elo-based matchmaking queue",
            "Direct connection between games, server relay as a fallback",
            "30-second half-time break to rethink your tactics",
          ],
        },
        {
          title: "Game modes",
          items: [
            "League: 16 teams, then double-elimination playoffs",
            "Survival: round after round, the AI climbs to level 10 and beyond",
            "The original modes are still there",
          ],
        },
        {
          title: "Gameplay",
          items: [
            "Tactics screen: roles, formations, positions for each situation",
            "Runs in behind, one-twos, through balls",
            "Expert, Master and Legend difficulties",
            "“Soft” offside, team stats that really matter",
          ],
        },
        {
          title: "Progression",
          items: [
            "Elo ladder: 7 ranks with 3 divisions each, from Wood to Challenger",
            "Match stats and a Profile screen",
            "39 achievements to unlock",
            "Two new teams: Real Pandrid and Borussia Tigermund",
          ],
        },
      ],
      screens: [
        "A match in progress",
        "Online: rooms and quick match",
        "Tactics: roles and positions",
        "League: 16 teams, then playoffs",
        "Profile: record and latest matches",
        "Main menu showing your rank",
      ],
      heroTitle: <>A second life for <span className="title-gold">Pet Soccer</span></>,
      heroText:
        "The community mod for the 2002 animal football game: online matches, an Elo ladder, real tactics, League mode, Survival mode, achievements and a much tougher AI.",
      ladder: "Ladder",
      heroAlt: "A match in progress in Pet Soccer Online",
      server: "Server…",
      installSub: "Two minutes and you're on the pitch.",
      install: "Installation",
      featuresSub: "Everything the mod adds to the original game.",
      featuresTitle: "What the mod adds",
      screensTitle: "Screenshots",
      totals: ["Ranked players", "Matches played", "Goals scored"],
      allLadder: "Full ladder →",
      noPlayer: "No ranked players yet.",
      allMatches: "All matches →",
      latest: "Latest matches",
      noMatch: "No matches yet.",
    },
    pl: {
      features: [
        {
          title: "Online",
          items: [
            "Prywatne pokoje z 4-literowym kodem do gry ze znajomymi",
            "Szybka gra rankingowa: kolejka dobierana według Elo",
            "Bezpośrednie połączenie między grami, a w razie potrzeby przez serwer",
            "30 sekund przerwy w połowie meczu na zmianę taktyki",
          ],
        },
        {
          title: "Tryby gry",
          items: [
            "Liga: 16 drużyn, potem play-offy z podwójną eliminacją",
            "Przetrwanie: runda za rundą, SI rośnie do poziomu 10 i wyżej",
            "Oryginalne tryby nadal są dostępne",
          ],
        },
        {
          title: "Rozgrywka",
          items: [
            "Ekran Taktyki: role, ustawienia, pozycje w każdej sytuacji",
            "Wyjścia na wolne pole, klepki, prostopadłe podania",
            "Poziomy trudności Ekspert, Mistrz i Legenda",
            "„Łagodny” spalony, statystyki drużyn, które naprawdę mają znaczenie",
          ],
        },
        {
          title: "Postępy",
          items: [
            "Ranking Elo: 7 rang po 3 dywizje, od Drewna do Challengera",
            "Statystyki meczów i ekran Profilu",
            "39 osiągnięć do odblokowania",
            "Dwie nowe drużyny: Real Pandrid i Borussia Tigermund",
          ],
        },
      ],
      screens: [
        "Trwający mecz",
        "Online: pokoje i szybka gra",
        "Taktyka: role i ustawienie",
        "Liga: 16 drużyn, potem play-offy",
        "Profil: bilans i ostatnie mecze",
        "Menu główne z twoją rangą",
      ],
      heroTitle: <>Drugie życie <span className="title-gold">Pet Soccer</span></>,
      heroText:
        "Społecznościowy mod do zwierzęcej piłki nożnej z 2002 roku: mecze online, ranking Elo, prawdziwa taktyka, tryb Ligi, tryb Przetrwania, osiągnięcia i dużo trudniejsza SI.",
      ladder: "Ranking",
      heroAlt: "Trwający mecz w Pet Soccer Online",
      server: "Serwer…",
      installSub: "Dwie minuty i jesteś na boisku.",
      install: "Instalacja",
      featuresSub: "Wszystko, co mod dodaje do oryginalnej gry.",
      featuresTitle: "Co dodaje mod",
      screensTitle: "Galeria",
      totals: ["Gracze w rankingu", "Rozegrane mecze", "Strzelone gole"],
      allLadder: "Cały ranking →",
      noPlayer: "Nie ma jeszcze graczy w rankingu.",
      allMatches: "Wszystkie mecze →",
      latest: "Ostatnie mecze",
      noMatch: "Na razie brak meczów.",
    },
  },
);

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/", { absolute: DESC[lang].homeTitle, description: DESC[lang].home });
}

/** Données structurées (schema.org) de l'accueil : le site et le jeu, pour les moteurs de recherche. */
function jsonLd(lang: Lang) {
  const url = `${SITE_URL}${href(lang, "/")}`;
  return {
    "@context": "https://schema.org",
    "@graph": [
      { "@type": "WebSite", "@id": `${SITE_URL}/#website`, url: SITE_URL, name: SITE_NAME, inLanguage: LANGS },
      {
        "@type": "VideoGame",
        name: SITE_NAME,
        url,
        description: DESC[lang].home,
        image: `${SITE_URL}${OG_IMAGE.url}`,
        inLanguage: lang,
        genre: ["Sports", "Football"],
        gamePlatform: "PC",
        operatingSystem: "Windows",
        applicationCategory: "Game",
        playMode: ["SinglePlayer", "MultiPlayer"],
        isAccessibleForFree: true,
        offers: { "@type": "Offer", price: 0, priceCurrency: "EUR" },
        sameAs: [`https://github.com/${REPO}`, DISCORD_URL, ...SOCIAL_URLS],
      },
    ],
  };
}

export default async function Home() {
  const lang = await getLang();
  const t = T[lang];
  return (
    <div className="space-y-20">
      <script
        type="application/ld+json"
        // « < » échappé : le JSON ne peut pas fermer la balise script
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd(lang)).replace(/</g, "\\u003c") }}
      />
      {/* --- Hero --- */}
      <section className="relative grid items-center gap-10 pt-4 lg:grid-cols-[1.05fr_1fr]">
        <div className="anim-rise">
          <div className="hidden sm:block">
            <LogoOnline width={460} priority />
          </div>
          <div className="sm:hidden">
            <LogoOnline width={300} priority />
          </div>
          <h1 className="title-game mt-6 text-3xl leading-tight sm:text-4xl">
            {t.heroTitle}
          </h1>
          <p className="mt-3 max-w-xl text-lg text-ink-dim">{t.heroText}</p>
          {/* téléchargement seul sur sa ligne, puis classement et Discord côte à côte, quelle que soit la langue */}
          <div className="mt-7 flex flex-col items-start gap-4">
            <Suspense fallback={<DownloadButtonFallback lang={lang} />}>
              <DownloadButton />
            </Suspense>
            <div className="flex flex-wrap gap-4">
              <Link href={href(lang, "/classement")} className="btn-ghost h-16 px-6 font-display text-xl">
                {t.ladder} <ArrowRight className="size-5" aria-hidden />
              </Link>
              <a href={DISCORD_URL} target="_blank" rel="noreferrer" className="btn-ghost h-16 px-6 font-display text-xl">
                <DiscordIcon className="size-6 text-[#8c96ff]" /> Discord
              </a>
            </div>
            <SocialBadges />
          </div>
        </div>

        <div className="relative anim-rise [animation-delay:120ms]">
          <div className="absolute -inset-6 rounded-[2rem] bg-gold-300/10 blur-3xl" aria-hidden />
          <div className="relative rotate-[1.5deg] overflow-hidden rounded-3xl border-4 border-gold-500/70 shadow-[0_20px_60px_rgba(0,0,0,0.55)]">
            <Image src="/img/screens/match.jpg" alt={t.heroAlt} width={1024} height={768} priority className="h-auto w-full" />
          </div>
          <div className="absolute -bottom-5 -left-4 -rotate-3 rounded-2xl border border-line-strong bg-card-strong px-4 py-2.5 shadow-xl">
            <Suspense fallback={<span className="text-sm text-ink-muted">{t.server}</span>}>
              <ServerStatus big />
            </Suspense>
          </div>
        </div>
      </section>

      {/* --- Chiffres --- */}
      <Suspense fallback={<Skeleton className="h-24" />}>
        <Totals />
      </Suspense>

      {/* --- Fonctionnalités --- */}
      <section>
        <SectionTitle sub={t.featuresSub}>{t.featuresTitle}</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {t.features.map((f, i) => {
            const Icon = ICONS[i];
            return (
            <div key={f.title} className="card p-5">
              <div className="mb-3 grid size-12 place-items-center rounded-2xl bg-gradient-to-b from-gold-100 via-gold-500 to-gold-700 text-[#5a2a00] shadow-[0_3px_0_#8c4a00]">
                <Icon className="size-6" strokeWidth={2.5} aria-hidden />
              </div>
              <h3 className="title-game text-xl">{f.title}</h3>
              <ul className="mt-2 space-y-1.5 text-sm text-ink-dim">
                {f.items.map((it) => (
                  <li key={it} className="flex gap-2">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-gold-300" aria-hidden />
                    {it}
                  </li>
                ))}
              </ul>
            </div>
            );
          })}
        </div>
      </section>

      {/* --- Captures --- */}
      <section>
        <SectionTitle>{t.screensTitle}</SectionTitle>
        <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-3">
          {SCREEN_FILES.map((src, i) => ({ src, label: t.screens[i] })).map((s) => (
            <figure key={s.src} className="group overflow-hidden rounded-2xl border border-line bg-black/30">
              <Image src={`/img/screens/${s.src}`} alt={s.label} width={1024} height={768} sizes="(min-width: 1024px) 33vw, 50vw" className="h-auto w-full transition duration-500 group-hover:scale-[1.03]" />
              <figcaption className="px-3 py-2 text-xs font-semibold text-ink-dim sm:text-sm">{s.label}</figcaption>
            </figure>
          ))}
        </div>
      </section>

      {/* --- Aperçu des stats --- */}
      <section className="grid gap-6 lg:grid-cols-[1fr_1.35fr]">
        <Suspense fallback={<Skeleton className="h-96" />}>
          <TopPlayers />
        </Suspense>
        <Suspense fallback={<Skeleton className="h-96" />}>
          <LatestMatches />
        </Suspense>
      </section>
    </div>
  );
}

async function Totals() {
  await connection();
  const lang = await getLang();
  const labels = T[lang].totals;
  const t = await getTotals().catch(() => null);
  if (!t) return null;
  const items = [
    { icon: Users, label: labels[0], value: t.players },
    { icon: Swords, label: labels[1], value: t.matches },
    { icon: Trophy, label: labels[2], value: t.goals },
  ];
  return (
    <section className="grid gap-3 sm:grid-cols-3">
      {items.map((it) => (
        <div key={it.label} className="card flex items-center gap-4 px-5 py-4">
          <it.icon className="size-8 shrink-0 text-gold-300" aria-hidden />
          <div>
            <div className="font-display text-3xl tabular">{num(lang, it.value)}</div>
            <div className="label">{it.label}</div>
          </div>
        </div>
      ))}
    </section>
  );
}

async function TopPlayers() {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const players = await getLeaderboard("", null, 5).catch(() => []);
  return (
    <div className="card p-5">
      <SectionTitle right={<Link href={href(lang, "/classement")} className="text-sm font-bold text-gold-300 hover:underline">{t.allLadder}</Link>}>
        Top 5
      </SectionTitle>
      {players.length === 0 ? (
        <Empty>{t.noPlayer}</Empty>
      ) : (
        <ol className="space-y-2">
          {players.map((p, i) => (
            <li key={p.id}>
              <Link href={href(lang, `/player/${p.id}`)} className="flex items-center gap-3 rounded-2xl border border-line bg-black/15 px-3 py-2.5 transition hover:border-line-strong hover:bg-black/25">
                <span className={`w-6 text-center font-display text-xl ${i === 0 ? "text-gold-300" : i === 1 ? "text-[#d6d6d6]" : i === 2 ? "text-[#cd7f32]" : "text-ink-muted"}`}>{i + 1}</span>
                <RankBadge elo={p.elo} lang={lang} size={34} />
                <span className="min-w-0 flex-1 truncate font-bold"><Tagged name={p.name} tag={p.tag} /></span>
                <TeamLogo animal={p.team} size={26} />
                <span className="w-14 text-right font-display text-lg tabular">{p.elo}</span>
              </Link>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

async function LatestMatches() {
  await connection();
  const lang = await getLang();
  const t = T[lang];
  const res = await getMatches(null, 1, 5).catch(() => null);
  const now = nowSec();
  return (
    <div className="card p-5">
      <SectionTitle right={<Link href={href(lang, "/matches")} className="text-sm font-bold text-gold-300 hover:underline">{t.allMatches}</Link>}>
        {t.latest}
      </SectionTitle>
      {!res || res.rows.length === 0 ? (
        <Empty>{t.noMatch}</Empty>
      ) : (
        <div className="space-y-2">
          {res.rows.map((m) => (
            <MatchLine key={m.id} m={m} now={now} />
          ))}
        </div>
      )}
    </div>
  );
}
