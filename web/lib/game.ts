// Données du jeu (reprises de l'ancien web.py) et petits formats d'affichage, dans les trois langues du site.
import { INTL, type Lang } from "@/lib/i18n";

export interface Team {
  name: string;
  emoji: string;
  color: string;
  logo: string;
}

export const TEAMS: Record<number, Team> = {
  0: { name: "Bearchester United", emoji: "🐻", color: "#8B5E3C", logo: "T_Logo_Bearchester.png" },
  1: { name: "Bullrusia Dortmund", emoji: "🐂", color: "#FFD700", logo: "T_Logo_Bullrusia.png" },
  2: { name: "Deportivo la Chickeno", emoji: "🐓", color: "#E8A020", logo: "T_Logo_Chickena.png" },
  3: { name: "Dynamo Tiranosaurus", emoji: "🦕", color: "#4CAF50", logo: "T_Logo_Dynamo.png" },
  4: { name: "Frogen Leverkusen", emoji: "🐸", color: "#2ECC71", logo: "T_Logo_Frogen.png" },
  5: { name: "Giraffinaikos", emoji: "🦒", color: "#F4A261", logo: "T_Logo_Giraffinaikos.png" },
  6: { name: "Wisla Gorillakov", emoji: "🦍", color: "#6C757D", logo: "T_Logo_Gorilakov.png" },
  7: { name: "Lyon Lions", emoji: "🦁", color: "#E74C3C", logo: "T_Logo_Lions.png" },
  8: { name: "Ajax Panterdam", emoji: "🐆", color: "#E67E22", logo: "T_Logo_Panterdam.png" },
  9: { name: "Shalke Sharks", emoji: "🦈", color: "#3498DB", logo: "T_Logo_Sharks.png" },
  10: { name: "Fc Turtelona", emoji: "🐢", color: "#1ABC9C", logo: "T_Logo_Turtelona.png" },
  11: { name: "As Robots", emoji: "🤖", color: "#9B59B6", logo: "T_Logo_Robots.png" },
  12: { name: "Real Pandrid", emoji: "🐼", color: "#ECF0F1", logo: "T_Logo_Pandrid.png" },
  13: { name: "Borussia Tigermund", emoji: "🐯", color: "#F39C12", logo: "T_Logo_Tigermund.png" },
  14: { name: "Pingu Saint-Germain", emoji: "🐧", color: "#1F2C6E", logo: "T_Logo_PinguSG.png" },
  15: { name: "Juvelephantus", emoji: "🐘", color: "#9AA0AA", logo: "T_Logo_Juvelephantus.png" },
};

/** Stats en vigueur (mods/data/Data/team_stats.scr) : Force, Précision, Réflexe. 90 = neutre. */
export type TeamStats = [number, number, number];
export const TEAM_STATS: Record<number, TeamStats> = {
  0: [95, 95, 90], 1: [105, 89, 82], 2: [80, 90, 97], 3: [100, 90, 83], 4: [86, 86, 100], 5: [90, 88, 80], 6: [95, 92, 89],
  7: [100, 105, 82], 8: [88, 100, 93], 9: [105, 92, 92], 10: [100, 108, 88], 11: [90, 106, 97], 12: [105, 92, 90], 13: [95, 85, 105],
  14: [86, 96, 98], 15: [114, 88, 83],
};
/** Réflexe du gardien (Keeper(...) dans team_stats.scr, depuis la 3.0). 90 = neutre. */
export const KEEPER_STATS: Record<number, number> = {
  0: 94, 1: 90, 2: 97, 3: 86, 4: 103, 5: 82, 6: 90, 7: 100, 8: 100, 9: 117, 10: 119, 11: 125, 12: 94, 13: 101, 14: 121, 15: 82,
};
export const TEAM_STAT_LABELS: Record<Lang, [string, string, string]> = {
  fr: ["Force", "Précision", "Réflexe"],
  en: ["Power", "Accuracy", "Reflex"],
  pl: ["Siła", "Precyzja", "Refleks"],
};
export const KEEPER_STAT_LABEL: Record<Lang, string> = { fr: "Gardien", en: "Keeper", pl: "Bramkarz" };

const UNKNOWN_TEAM: Team = { name: "?", emoji: "❓", color: "#555", logo: "" };

export function team(idx: number | null | undefined): Team {
  if (idx == null) return UNKNOWN_TEAM;
  return TEAMS[idx] ?? { ...UNKNOWN_TEAM, name: `#${idx}` };
}

// Joueurs de chaque équipe (texts.scr, Team<Animal>Players) : index 0 = gardien, 1..6 = joueurs de champ
export const FOOTBALLERS: Record<number, string[]> = {
  0: ["Beartez", "Silvet", "Cabell", "Owel", "Banc", "Honeys", "Furson"],
  1: ["Laman", "Worm", "Hornler", "Picken", "Biboc", "Dudu", "Buller"],
  2: ["Blufon", "Djalima", "Tistan", "Palbo", "Maycray", "Chickaldo", "Beako"],
  3: ["Shokolovsky", "Hoko", "Dmitrozaur", "Kardazaur", "Shevchoktyl", "Rexbrov", "Jurassov"],
  4: ["Bit", "Ziko", "Frogler", "Kissen", "Dissel", "Backlack", "Greenvald"],
  5: ["Nikolipokis", "Vitanodis", "Binasos", "Georgos", "Zebronis", "Giraffis", "Longneck"],
  6: ["Donkdek", "Gorilec", "Franco", "Kos", "Gulavik", "Rabbit", "Monkeysky"],
  7: ["Pupet", "Papaca", "Roaret", "Brucet", "Ardenson", "Clawinho", "Mane"],
  8: ["Glim", "Mixel", "VarDenVan", "Hopsam", "Pantasek", "VanPan", "Pinker"],
  9: ["Shreck", "Halok", "Valbok", "Nec", "Bierteeff", "Snack", "Sharptooth"],
  10: ["Banano", "Pulol", "Rolado", "Sorgi", "Turtelsson", "DeBro", "Shellbo"],
  11: ["Cajax", "Z-B", "Z-G", "R-M", "Batterystuta", "N-S", "R4"],
  12: ["Bambillas", "Hierpanda", "Bamberto Carlos", "Makebambou", "Zipandane", "Pandigo", "Raulpanda"],
  13: ["Tigermann", "Grrrns", "Rawrhl", "Stripicky", "Felinoso", "Kroller", "Rayuraldo"],
  14: ["Donnarumpingu", "Marquinpingu", "Banquisio", "Kimpingbembe", "Verrattoiseau", "Mbappingu", "Neymanchot"],
  15: ["Buffanton", "Chiellefant", "Bonuccorne", "Pirlophant", "Trompezeguet", "Del Pachyderme", "Ronaldefense"],
};

export function footballerName(animal: number | null | undefined, num: number | null | undefined): string {
  if (animal == null || num == null) return "?";
  return FOOTBALLERS[animal]?.[num] ?? "?";
}

export const ROLES: Record<Lang, Record<string, string>> = {
  fr: {
    LIBERO: "Libéro", STOPPEUR: "Stoppeur", DEFENSEUR: "Défenseur", LATERAL: "Latéral",
    MILIEU: "Milieu", AILIER: "Ailier", ATTAQUANT: "Attaquant", PIVOT: "Pivot",
    // jeu d'origine (mod v13) : le moteur ne connaît que défenseurs et attaquants
    ORIGINE_DEF: "Défenseur (origine)", ORIGINE_ATT: "Attaquant (origine)",
  },
  en: {
    LIBERO: "Libero", STOPPEUR: "Stopper", DEFENSEUR: "Defender", LATERAL: "Full-back",
    MILIEU: "Midfielder", AILIER: "Winger", ATTAQUANT: "Striker", PIVOT: "Pivot",
    ORIGINE_DEF: "Defender (original)", ORIGINE_ATT: "Striker (original)",
  },
  pl: {
    LIBERO: "Libero", STOPPEUR: "Stoper", DEFENSEUR: "Obrońca", LATERAL: "Boczny obrońca",
    MILIEU: "Pomocnik", AILIER: "Skrzydłowy", ATTAQUANT: "Napastnik", PIVOT: "Pivot",
    ORIGINE_DEF: "Obrońca (oryginał)", ORIGINE_ATT: "Napastnik (oryginał)",
  },
};
export const SCHEMES: Record<Lang, Record<string, string>> = {
  fr: { ORIGINE: "Jeu d'origine", EQUILIBRE: "Équilibre", BETON: "Béton", CONTRE: "Contre", INDIVIDUEL: "Individuel", ATTAQUE: "Attaque" },
  en: { ORIGINE: "Original game", EQUILIBRE: "Balanced", BETON: "Park the bus", CONTRE: "Counter", INDIVIDUEL: "Man marking", ATTAQUE: "Attack" },
  pl: { ORIGINE: "Gra oryginalna", EQUILIBRE: "Równowaga", BETON: "Beton", CONTRE: "Kontra", INDIVIDUEL: "Krycie indywidualne", ATTAQUE: "Atak" },
};
/** Types de super (Team.m_nSuperType, notes/supers.md). */
export const SUPERS: Record<Lang, Record<number, string>> = {
  fr: { 0: "Tir", 1: "Feinte", 2: "Vitesse", 3: "Mur", 4: "Gel", 5: "Ballon fou", 6: "Aimant", 7: "Tir double" },
  en: { 0: "Shot", 1: "Feint", 2: "Speed", 3: "Wall", 4: "Freeze", 5: "Crazy ball", 6: "Magnet", 7: "Double shot" },
  pl: { 0: "Strzał", 1: "Zwód", 2: "Szybkość", 3: "Mur", 4: "Zamrożenie", 5: "Szalona piłka", 6: "Magnes", 7: "Podwójny strzał" },
};
export const KIND_KEYS = ["ranked", "private", "league", "cup"] as const;
export type Kind = (typeof KIND_KEYS)[number];
export const KINDS: Record<Lang, Record<string, string>> = {
  fr: { ranked: "Classé", private: "Salon privé", league: "Ligue", cup: "Tournoi" },
  en: { ranked: "Ranked", private: "Private room", league: "League", cup: "Tournament" },
  pl: { ranked: "Rankingowy", private: "Prywatny pokój", league: "Liga", cup: "Turniej" },
};
export function parseKind(v: unknown): string | null {
  return typeof v === "string" && (KIND_KEYS as readonly string[]).includes(v) ? v : null;
}

export const SHOT_RESULTS: Record<string, { color: string }> = {
  goal: { color: "#5fd38d" },
  saved: { color: "#f5a623" },
  blocked: { color: "#a8abb8" },
  missed: { color: "#ff5a64" },
};
export const SHOT_LABELS: Record<Lang, Record<string, string>> = {
  fr: { goal: "But", saved: "Arrêté", blocked: "Contré", missed: "À côté" },
  en: { goal: "Goal", saved: "Saved", blocked: "Blocked", missed: "Missed" },
  pl: { goal: "Gol", saved: "Obroniony", blocked: "Zablokowany", missed: "Niecelny" },
};

export interface Rank {
  min: number;
  name: string;
  color: string;
  badge: string;
}

/** Rangs du jeu (data/elo.scr), du plus haut au plus bas. Chaque rang sauf le premier de la liste (Challenger)
 *  a DIVISIONS divisions de taille égale : Bois 3 (0), Bois 2 (100), Bois 1 (200), Bronze 3 (300)… */
export const RANKS: Rank[] = [
  { min: 1800, name: "Challenger", color: "#e654d6", badge: "T_Rank_Challenger.png" },
  { min: 1500, name: "Diamant", color: "#70a6ff", badge: "T_Rank_Diamant.png" },
  { min: 1200, name: "Platine", color: "#78e6cc", badge: "T_Rank_Platine.png" },
  { min: 900, name: "Or", color: "#ffd700", badge: "T_Rank_Or.png" },
  { min: 600, name: "Argent", color: "#c0c0c0", badge: "T_Rank_Argent.png" },
  { min: 300, name: "Bronze", color: "#cd7f32", badge: "T_Rank_Bronze.png" },
  { min: 0, name: "Bois", color: "#a67c52", badge: "T_Rank_Bois.png" },
];

/** Nom affiché d'un rang (Rank.name reste l'identifiant, en français, aussi utilisé dans les adresses). */
export const RANK_NAMES: Record<Lang, Record<string, string>> = {
  fr: { Challenger: "Challenger", Diamant: "Diamant", Platine: "Platine", Or: "Or", Argent: "Argent", Bronze: "Bronze", Bois: "Bois" },
  en: { Challenger: "Challenger", Diamant: "Diamond", Platine: "Platinum", Or: "Gold", Argent: "Silver", Bronze: "Bronze", Bois: "Wood" },
  pl: { Challenger: "Challenger", Diamant: "Diament", Platine: "Platyna", Or: "Złoto", Argent: "Srebro", Bronze: "Brąz", Bois: "Drewno" },
};
export function rankName(r: Rank, lang: Lang): string {
  return RANK_NAMES[lang][r.name] ?? r.name;
}

export const DIVISIONS = 3;

/** Victoires d'affilée en classé à partir desquelles le joueur est « en feu » (classement, profil). */
export const STREAK_MIN = 3;

export function rankOf(elo: number): Rank {
  return RANKS.find((r) => elo >= r.min) ?? RANKS[RANKS.length - 1];
}

/** Palier précis : rang, division (3, 2, 1 ; 0 pour Challenger), bornes [min, max[ et badge de la division. */
export interface Tier {
  rank: Rank;
  division: number;
  label: string;
  min: number;
  max: number;
  badge: string;
}

/** Image d'un badge de rang dans la langue de la page : le nom du rang est écrit dessus. Les badges anglais et
 *  polonais sont dans /img/ranks/<langue>/ (copies de mods/data/Data/Menu/logos/<langue>, make_rank_logos.py). */
export function rankImg(badge: string, lang: Lang): string {
  return lang === "fr" ? `/img/ranks/${badge}` : `/img/ranks/${lang}/${badge}`;
}

export function tierOf(elo: number, lang: Lang): Tier {
  const rank = rankOf(elo);
  const i = RANKS.indexOf(rank);
  if (i === 0) return { rank, division: 0, label: rankName(rank, lang), min: rank.min, max: Infinity, badge: rank.badge };
  const width = (RANKS[i - 1].min - rank.min) / DIVISIONS;
  const pos = Math.max(0, Math.min(DIVISIONS - 1, Math.floor((elo - rank.min) / width)));
  const division = DIVISIONS - pos;
  return {
    rank, division, label: `${rankName(rank, lang)} ${division}`,
    min: rank.min + pos * width, max: rank.min + (pos + 1) * width,
    badge: rank.badge.replace(".png", `_${division}.png`),
  };
}

/** Palier suivant (null au sommet). */
export function nextTier(elo: number, lang: Lang): Tier | null {
  const t = tierOf(elo, lang);
  return t.max === Infinity ? null : tierOf(t.max, lang);
}

/** Tous les seuils de division (pour les traits de la courbe d'Elo). */
export function divisionLines(): number[] {
  const out: number[] = [];
  for (let i = 1; i < RANKS.length; i++) {
    const width = (RANKS[i - 1].min - RANKS[i].min) / DIVISIONS;
    for (let d = 1; d < DIVISIONS; d++) out.push(RANKS[i].min + d * width);
  }
  return out;
}

// --- formats ---

export function pct(a: number | null | undefined, b: number | null | undefined): number {
  return b ? Math.round((100 * (a ?? 0)) / b) : 0;
}

/** Score en % : une victoire vaut 1, un nul ½. 50 % = équilibré. */
export function score(w: number, d: number, n: number): number {
  return pct(w + d / 2, n);
}

export function fmtDate(ts: number | null | undefined, lang: Lang): string {
  if (!ts) return "?";
  return new Date(ts * 1000).toLocaleString(INTL[lang], {
    day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Paris",
  });
}

export function fmtDay(ts: number | null | undefined, lang: Lang): string {
  if (!ts) return "?";
  return new Date(ts * 1000).toLocaleDateString(INTL[lang], { day: "numeric", month: "short", timeZone: "Europe/Paris" });
}

const AGO: Record<Lang, (n: number, unit: "s" | "min" | "h" | "d") => string> = {
  fr: (n, u) => `il y a ${n} ${u === "d" ? "j" : u}`,
  en: (n, u) => `${n} ${u} ago`,
  pl: (n, u) => `${n} ${u === "h" ? "godz." : u === "d" ? (n === 1 ? "dzień" : "dni") : u} temu`,
};

/** « yu#a3f9 » en texte simple (attributs, infobulles) ; le pseudo seul sans tag. */
export function fmtName(name: string, tag: string | null | undefined): string {
  return tag ? `${name}#${tag}` : name;
}

export function fmtAgo(ts: number | null | undefined, now: number, lang: Lang): string {
  if (!ts) return "?";
  const d = now - ts;
  const ago = AGO[lang];
  if (d < 60) return ago(Math.max(0, Math.floor(d)), "s");
  if (d < 3600) return ago(Math.floor(d / 60), "min");
  if (d < 86400) return ago(Math.floor(d / 3600), "h");
  return ago(Math.floor(d / 86400), "d");
}

export function fmtDelta(d: number | null | undefined): string {
  if (!d) return "±0";
  return d > 0 ? `+${d}` : `${d}`;
}

/** Heure courante en secondes. Pour les composants serveur rendus à la requête (après `connection()`). */
export function nowSec(): number {
  return Date.now() / 1000;
}
