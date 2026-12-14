// Référencement : adresse publique du site, et pour chaque page son adresse canonique, ses versions dans les autres
// langues (hreflang) et ses balises de partage (Open Graph). Utilisé par les generateMetadata des pages,
// app/robots.ts et app/sitemap.ts.
import type { Metadata } from "next";
import { dict, href, LANGS, OG_LOCALE, type Lang } from "@/lib/i18n";

/**
 * Adresse publique du site, sans « / » final. Les métadonnées sont calculées au build : sans SITE_URL à ce
 * moment-là, les liens hreflang et les images de partage pointaient vers http://localhost:8080.
 */
export const SITE_URL = (process.env.SITE_URL || "https://petsoccer.yutoutcourt.ovh").replace(/\/+$/, "");
export const SITE_NAME = "Pet Soccer Online";
export const OG_IMAGE = { url: "/img/screens/match.jpg", width: 1024, height: 768 };

/** Descriptions (balise description et partage) des pages principales. */
export const DESC = dict(
  {
    homeTitle: "Pet Soccer Online : le mod multijoueur en ligne de Pet Soccer",
    home: "Le mod communautaire de Pet Soccer (Techland, 2002) : multijoueur en ligne, classement Elo, tactiques, Ligue, Survie et succès. Téléchargement gratuit et statistiques des matchs.",
    classement: "Le classement Elo des joueurs de Pet Soccer Online : rang, Elo, victoires, nuls et défaites, en classé et en solo.",
    matches: "Tous les matchs joués en ligne sur Pet Soccer Online : scores, équipes, buteurs et évolution de l'Elo.",
    meta: "La méta de Pet Soccer Online : taux de sélection et de victoire de chaque équipe, supers et tactiques les plus jouées en ligne.",
    records: "Les records de Pet Soccer Online : plus gros scores, séries de victoires, meilleurs buteurs et matchs les plus fous.",
    ligues: "Les ligues en ligne de Pet Soccer Online : calendrier, classement, résultats et tableau final.",
    tournois: "Les tournois en ligne de Pet Soccer Online : inscrits, tableau à élimination directe, résultats et vainqueurs.",
    direct: "Les matchs de Pet Soccer Online en cours, à suivre en direct : score, temps de jeu et joueurs.",
    team: (name: string) => `${name} dans Pet Soccer Online : victoires, buts, possession, supers et tactiques de l'équipe en match en ligne.`,
    player: (name: string) => `Profil de ${name} sur Pet Soccer Online : Elo, rang, bilan, équipes jouées, carte des tirs et derniers matchs.`,
  },
  {
    en: {
      homeTitle: "Pet Soccer Online: the online multiplayer mod for Pet Soccer",
      home: "The community mod for Pet Soccer (Techland, 2002): online multiplayer, Elo ladder, tactics, League, Survival and achievements. Free download and match statistics.",
      classement: "The Pet Soccer Online Elo ladder: rank, Elo, wins, draws and losses, in ranked and solo play.",
      matches: "Every match played online in Pet Soccer Online: scores, teams, scorers and Elo changes.",
      meta: "The Pet Soccer Online meta: pick and win rates of every team, and the supers and tactics most played online.",
      records: "Pet Soccer Online records: biggest scores, win streaks, top scorers and the wildest matches.",
      ligues: "Pet Soccer Online's online leagues: fixtures, standings, results and the final bracket.",
      tournois: "Pet Soccer Online's online tournaments: entrants, knockout bracket, results and winners.",
      direct: "Pet Soccer Online matches being played right now, live: score, game time and players.",
      team: (name) => `${name} in Pet Soccer Online: the team's wins, goals, possession, supers and tactics in online matches.`,
      player: (name) => `${name}'s Pet Soccer Online profile: Elo, rank, record, teams played, shot map and latest matches.`,
    },
    pl: {
      homeTitle: "Pet Soccer Online: mod do gry wieloosobowej online w Pet Soccer",
      home: "Społecznościowy mod do Pet Soccer (Techland, 2002): gra wieloosobowa online, ranking Elo, taktyka, Liga, Przetrwanie i osiągnięcia. Darmowe pobieranie i statystyki meczów.",
      classement: "Ranking Elo graczy Pet Soccer Online: ranga, Elo, zwycięstwa, remisy i porażki w meczach rankingowych i solo.",
      matches: "Wszystkie mecze rozegrane online w Pet Soccer Online: wyniki, drużyny, strzelcy i zmiany Elo.",
      meta: "Meta Pet Soccer Online: jak często każda drużyna jest wybierana i wygrywa oraz najczęściej używane supery i taktyki.",
      records: "Rekordy Pet Soccer Online: najwyższe wyniki, serie zwycięstw, najlepsi strzelcy i najbardziej szalone mecze.",
      ligues: "Ligi online Pet Soccer Online: terminarz, tabela, wyniki i drabinka finałowa.",
      tournois: "Turnieje online Pet Soccer Online: uczestnicy, drabinka pucharowa, wyniki i zwycięzcy.",
      direct: "Mecze Pet Soccer Online rozgrywane w tej chwili, na żywo: wynik, czas gry i gracze.",
      team: (name) => `${name} w Pet Soccer Online: zwycięstwa, gole, posiadanie piłki, supery i taktyka drużyny w meczach online.`,
      player: (name) => `Profil gracza ${name} w Pet Soccer Online: Elo, ranga, bilans, drużyny, mapa strzałów i ostatnie mecze.`,
    },
  },
);

interface PageMeta {
  /** Titre de la page, complété par « · Pet Soccer Online » (sauf absolute). */
  title?: string;
  /** Titre complet, sans le suffixe : pour l'accueil. */
  absolute?: string;
  description?: string;
}

/**
 * Métadonnées d'une page : canonique dans sa langue, versions fr / en / pl et x-default (l'adresse sans langue,
 * que proxy.ts redirige vers la langue du visiteur), et Open Graph complet (une page qui définit openGraph
 * remplace entièrement celui du layout).
 */
export function pageMeta(lang: Lang, path: string, { title, absolute, description }: PageMeta): Metadata {
  const canonical = href(lang, path);
  const fullTitle = absolute ?? (title ? `${title} · ${SITE_NAME}` : SITE_NAME);
  return {
    title: absolute ? { absolute } : title,
    description,
    alternates: {
      canonical,
      languages: {
        ...Object.fromEntries(LANGS.map((l) => [l, href(l, path)])),
        "x-default": path || "/",
      },
    },
    openGraph: {
      siteName: SITE_NAME,
      title: fullTitle,
      description,
      url: canonical,
      images: [OG_IMAGE],
      locale: OG_LOCALE[lang],
      alternateLocale: LANGS.filter((l) => l !== lang).map((l) => OG_LOCALE[l]),
      type: "website",
    },
  };
}
