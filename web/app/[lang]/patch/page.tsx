import type { Metadata } from "next";
import type { ReactNode } from "react";
import { ArrowDown, ArrowUp, Crosshair, Equal, Hand, Maximize2, Shield, Swords, Target, Timer, TrendingUp, Trophy, Zap } from "lucide-react";
import { SectionTitle, TeamLogo } from "@/components/ui";
import { team, TEAM_STATS } from "@/lib/game";
import { dict, INTL, type Lang } from "@/lib/i18n";
import { pageMeta } from "@/lib/seo";
import { getLang } from "@/lib/lang";
import { PatchV3, V3_META_DESC } from "./v3";
import { PatchV31 } from "./v31";
import { PatchV32 } from "./v32";
import { PatchV33 } from "./v33";
import { PatchV34 } from "./v34";
import { PatchV35 } from "./v35";

// Stats avant / après (mods/data/Data/team_stats.scr). Ordre : Force, Précision, Réflexe.
type Stats = [number, number, number];
interface TeamPatch {
  animal: number;
  before: Stats;
  after: Stats;
  /** largeur du modèle (hitbox), codée en dur dans le jeu */
  width: number;
  /** bonus de la règle d'équilibrage pour la taille */
  size: number;
  role: string;
  note: string;
}

/** Patch du 25 novembre : chiffres (les textes, rôle et note, sont dans T.teams). */
const PATCH_DATA: Omit<TeamPatch, "role" | "note">[] = [
  { animal: 6, before: [90, 90, 90], after: [100, 80, 85], width: 110, size: 20 },
  { animal: 13, before: [90, 90, 100], after: [100, 80, 95], width: 60, size: 0 },
  { animal: 3, before: [95, 85, 90], after: [100, 84, 85], width: 100, size: 16 },
  { animal: 1, before: [100, 90, 80], after: [110, 80, 82], width: 101, size: 16 },
  { animal: 5, before: [95, 95, 80], after: [95, 91, 80], width: 90, size: 24 },
  { animal: 2, before: [80, 90, 100], after: [80, 90, 100], width: 60, size: 0 },
  { animal: 4, before: [85, 85, 100], after: [86, 86, 100], width: 55, size: -2 },
  { animal: 0, before: [90, 90, 90], after: [95, 95, 90], width: 59.5, size: 0 },
  { animal: 12, before: [100, 85, 85], after: [110, 80, 90], width: 59.5, size: 0 },
  { animal: 7, before: [90, 100, 80], after: [100, 105, 82], width: 62, size: 1 },
  { animal: 8, before: [90, 100, 80], after: [84, 100, 93], width: 60, size: 0 },
  { animal: 9, before: [90, 85, 90], after: [110, 85, 90], width: 48, size: -5 },
  { animal: 11, before: [80, 95, 95], after: [80, 106, 95], width: 45, size: -6 },
  { animal: 10, before: [90, 100, 80], after: [100, 114, 80], width: 51, size: -4 },
];

/** Note globale de la règle d'équilibrage : 10 pour tout le monde après le patch. */
function value(s: Stats, size: number): number {
  return s[0] - 90 + (s[1] - 90) + 2 * (s[2] - 90) + size;
}

const BAR_MIN = 70;
const BAR_MAX = 120;
const barPct = (v: number) => `${((Math.min(BAR_MAX, Math.max(BAR_MIN, v)) - BAR_MIN) / (BAR_MAX - BAR_MIN)) * 100}%`;

// ---------------------------------------------------------------------------------------------------------------
// Patch du 27 novembre 2026 : tout ce qui a changé depuis le 25, après trois séries de matchs IA contre IA
// (notes/meta.md). Réglages : mods/data/Data/team_stats.scr (Effects, ForceEffects, KeeperMinReach, KeeperMinWidth,
// Team) et supers.scr (CatchUp*, GoalLetter). Chiffres de la série 3 : build/meta/serie3.sql (910 matchs).
// ---------------------------------------------------------------------------------------------------------------

/** Points par match de chaque équipe dans la série 3 (910 matchs, 130 par équipe). */
const S3_PPM: Record<number, number> = {
  5: 1.84, 3: 1.8, 2: 1.51, 4: 1.51, 1: 1.42, 6: 1.34, 0: 1.32,
  13: 1.28, 7: 1.25, 12: 1.22, 8: 1.17, 9: 1.16, 11: 1.12, 10: 0.88,
};
/** Bilan de la série 3 : victoires, nuls, défaites. */
const S3_RECORD: Record<number, [number, number, number]> = {
  0: [42, 46, 42], 1: [48, 40, 42], 2: [51, 42, 36], 3: [64, 44, 23], 4: [53, 37, 40], 5: [64, 47, 19], 6: [46, 36, 48],
  7: [41, 40, 49], 8: [39, 35, 56], 9: [37, 40, 53], 10: [26, 37, 68], 11: [38, 32, 60], 12: [36, 50, 43], 13: [43, 38, 49],
};
/** Part des matchs en % : 0 victoires, 1 nuls, 2 défaites. */
const s3pct = (a: number, i: 0 | 1 | 2) => {
  const r = S3_RECORD[a];
  return Math.round((100 * r[i]) / (r[0] + r[1] + r[2]));
};

/** Buts encaissés pour 100 tirs subis dans la série 3 : surtout la taille du gardien. */
const S3_CONCEDED: Record<number, number> = {
  5: 3.2, 3: 3.9, 1: 5.3, 12: 5.6, 0: 5.9, 6: 6.5, 7: 6.6,
  4: 7.1, 9: 7.3, 2: 7.5, 8: 7.5, 13: 8.2, 10: 9.2, 11: 10.1,
};
const S3_RANK = Object.entries(S3_PPM)
  .sort((a, b) => b[1] - a[1])
  .reduce<Record<number, number>>((acc, [a, v], i, arr) => ({ ...acc, [Number(a)]: arr.findIndex((x) => x[1] === v) + 1 }), {});

/** Stats après le patch du 27 novembre (team_stats.scr) : Force, Précision, Réflexe. Le Gorille a changé depuis, en 2.9. */
const CURRENT: Record<number, Stats> = { ...TEAM_STATS, 6: [95, 85, 85] };

/** Retouches faites après la série 3 : la tier list (mesurée avant) devrait bouger dans ce sens. */
const AFTER_S3: Record<number, 1 | -1> = { 3: -1, 5: -1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1 };

/** Hauteur du modèle de chaque animal (gardien), codée en dur dans le jeu. */
const HEIGHT: Record<number, number> = {
  0: 100, 1: 85, 2: 76, 3: 105, 4: 83.6, 5: 147, 6: 72.5, 7: 88, 8: 74, 9: 84, 10: 77.4, 11: 57, 12: 100, 13: 74,
};

const RANGE_PER_POINT = 0.5; // ForceEffects a, % par point au-dessus de 90
const LOB_BASE = 70; // un tir visé plus haut part en lob
const LOB_PER_POINT = 1.5; // ForceEffects c, % par point au-dessus de 90
const KEEPER_MIN = 95; // KeeperMinReach
const KEEPER_MIN_WIDTH = 90; // KeeperMinWidth

const rangePct = (f: number) => Math.max(0, f - 90) * RANGE_PER_POINT;
const lobLimit = (f: number) => LOB_BASE * (1 + (Math.max(0, f - 90) * LOB_PER_POINT) / 100);

/** Équipes dont les stats ont changé depuis le 25 novembre, dans l'ordre d'affichage (notes : T.changes). */
const CHANGED = [5, 3, 10, 11, 9, 8, 12, 1, 6, 13];

// Icônes des listes de T (même ordre)
const OLD_SOURCE_ICONS = [Timer, Trophy, Target, Swords, Hand];
const OLD_SOURCE_NEW = [false, false, true, true, true];
const FINDING_ICONS = [Zap, Shield, TrendingUp, Crosshair];
const NOW_SOURCE_ICONS = [Timer, Target, Swords, Hand, Trophy];
/** Pastille de chaque source de lettre en vigueur : plus rapide pour l'équipe menée, ou supprimée. */
const NOW_SOURCE_BADGE: ("faster" | "removed" | null)[] = ["faster", null, null, null, "removed"];
// Tier list : points par match de la série 3 (une victoire 3 points, un nul 1).
const TIERS = [
  { tier: "S", min: 1.7, color: "#ff5a64" },
  { tier: "A", min: 1.4, color: "#f5a623" },
  { tier: "B", min: 1.2, color: "#ffd84a" },
  { tier: "C", min: 1.0, color: "#5fd38d" },
  { tier: "D", min: 0, color: "#70a6ff" },
];
const CATCH_UP = [
  { mul: 1, possession: 10, shots: "8", recov: "15" },
  { mul: 1.2, possession: 8.3, shots: "7", recov: "13" },
  { mul: 1.4, possession: 7.1, shots: "6", recov: "11" },
];

const b = (children: ReactNode) => <b className="text-ink">{children}</b>;

const T = dict(
  {
    metaTitle: "Notes de patch",
    metaDesc:
      "Patch du 27 novembre après trois séries de matchs IA contre IA : la Force sert enfin, les petits gardiens sont aidés, la jauge SUPER aide l'équipe menée, 10 équipes retouchées et la tier list.",
    // Sources de lettres de la jauge SUPER (mods/data/Data/supers.scr : FillTime, ShotsPerLetter, RecoveriesPerLetter, SavesPerLetter)
    oldSources: [
      { title: "10 s de possession", note: "Comme avant : les passes ne coupent pas la possession." },
      { title: "1 but", note: "Comme avant, sauf un but sur super tir." },
      { title: "8 tirs cadrés", note: "Arrêtés par le gardien ou marqués. Un tir à côté, contré ou sur le poteau ne compte pas, le super tir non plus." },
      { title: "15 ballons récupérés", note: "Chaque ballon repris à l’adversaire : tacle ou interception." },
      { title: "8 arrêts", note: "Chaque arrêt de ton gardien." },
    ],
    teams: {
      6: { role: "Mur défensif", note: "La plus grosse hitbox du jeu avec des stats neutres : le Gorille ralentit et vise moins bien, mais frappe plus fort." },
      13: { role: "Puissant et rapide", note: "Vitesse maximale sans aucun défaut : il perd un peu de vitesse et de précision et gagne en frappe." },
      3: { role: "Costaud", note: "Très large, il récupérait trop de ballons : il ralentit." },
      1: { role: "Gros tireur", note: "Encore plus de puissance, des tirs moins cadrés." },
      5: { role: "Jeu aérien", note: "Elle capte les ballons hauts que personne d’autre n’atteint et, en gardienne, arrête les tirs hauts sans sauter. Elle le paie en précision." },
      2: { role: "Rapide", note: "Déjà dans la cible : aucun changement." },
      4: { role: "Rapide", note: "Petit coup de pouce aux tirs." },
      0: { role: "Polyvalent", note: "Rien de spécial avant, un peu meilleur partout maintenant." },
      12: { role: "Puissant", note: "Retrouve sa vitesse et frappe encore plus fort." },
      7: { role: "Finisseur", note: "Était identique à la Panthère et à la Tortue : devient le meilleur buteur." },
      8: { role: "Vive et précise", note: "Beaucoup plus rapide, frappe moins forte." },
      9: { role: "Frappeur", note: "Petite hitbox et stats moyennes : il devient une vraie menace de loin." },
      11: { role: "Petit et précis", note: "La plus petite hitbox : il compense par une précision au-delà de 100." },
      10: { role: "Tireuse d'élite", note: "Lente et petite, l'équipe la plus faible : ses tirs sont maintenant les plus précis du jeu." },
    } as Record<number, { role: string; note: string }>,
    changes: {
      5: "Première des séries 1 et 3, avec une gardienne presque imbattable (3,2 buts pour 100 tirs subis). Elle perd sa portée de tir bonus (Force 90) et 3 points de Précision : il faut construire le jeu pour marquer.",
      3: "Toujours dans le trio de tête, porté par son gardien (3,9 buts pour 100 tirs). Il perd 2 points de Réflexe.",
      10: "Dernière des trois séries (20 % de victoires et 52 % de défaites en série 3). Trop lente pour profiter de sa précision : elle échange 6 points de Précision contre 8 points de Réflexe.",
      11: "Le plus petit gardien du jeu (10,1 buts pour 100 tirs, le pire taux). Il frappe plus fort et va plus vite, et son gardien est aidé en hauteur comme en largeur.",
      9: "Dernier de la série 1 malgré sa Force 110, qui ne lui rapportait rien. 5 points passent dans la Précision, puis +2 en Précision et en Réflexe après la série 3.",
      8: "En bas du classement de la série 3 (30 % de victoires, 43 % de défaites). Elle gagne 4 points de Force : ses tirs partent plus fort.",
      12: "5 points de Force passent dans la Précision, puis 4 de plus après la série 3, où il n’était que 10e. Il reste un puissant : il tire de plus loin que la base.",
      1: "Toujours le gros tireur : il tire de 7,5 % plus loin et frappe plus souvent droit en hauteur, mais 5 points de Force vont à la Précision.",
      6: "Avant-dernier de la série 1, avec un petit gardien. 5 points de Force passent dans la Précision et son gardien profite de l’aide aux petits gardiens.",
      13: "Tirs trop peu cadrés et gardien parmi les plus faibles : 5 points de Force passent dans la Précision.",
    } as Record<number, string>,
    findings: [
      {
        title: "La Force ne servait à rien",
        text: "Elle ne faisait qu’accélérer le ballon. Les équipes à Force 110 avaient même le plus bas taux de buts sur tirs cadrés (30 %, contre 39 % pour la Tortue et la Panthère).",
      },
      {
        title: "Le gardien, c’est la taille",
        text: "Sur 100 tirs subis, la Girafe encaisse 3,2 buts et le Dino 3,9, la Tortue 9,2 et le Robot 10,1, presque dans l’ordre de la taille du modèle. Même après l’aide aux petits gardiens, c’est ce qui sépare le haut du bas du classement.",
      },
      {
        title: "Les supers font boule de neige",
        text: "L’équipe qui lance le plus de supers gagnait 70 % de ses matchs et n’en perdait que 4,5 %. Chaque but donnait en plus une lettre à l’équipe qui marque. Menée de 2 buts, une équipe n’évitait la défaite que 11 % du temps.",
      },
      {
        title: "Les tirs dans l’axe partaient toujours du même côté",
        text: "Un bug d’origine : l’écart d’un tir droit au centre était toujours dans le même sens. Les tirs d’un côté du but marquaient 8,5 %, ceux de l’autre côté 5,1 %.",
      },
    ],
    // Sources de lettres en vigueur (supers.scr)
    nowSources: [
      { title: "10 s de possession", note: "Comme avant. Plus rapide pour une équipe menée (voir le tableau)." },
      { title: "8 tirs cadrés", note: "Arrêtés par le gardien ou marqués. Le super tir ne compte pas." },
      { title: "15 ballons récupérés", note: "Tacle ou interception." },
      { title: "8 arrêts", note: "Chaque arrêt de ton gardien." },
      { title: "Un but", note: "Ne donne plus de lettre : marquer suffit comme récompense." },
    ],
    badges: { faster: "plus rapide si menée", removed: "supprimé" },
    catchUp: ["À égalité ou devant", "Mené de 1 but", "Mené de 2 buts ou plus"],
    tiers: ["Au-dessus du lot", "Très solides", "Dans la moyenne", "En retrait", "À la traîne"],
    stats: [
      { label: "Force", hint: "puissance des tirs" },
      { label: "Précision", hint: "écart des tirs" },
      { label: "Réflexe", hint: "vitesse" },
    ],
    noTeam: "Aucune équipe",
    tierTip: (name: string, r: [number, number, number], move: 1 | -1 | undefined) =>
      `${name} : ${r[0]} victoires, ${r[1]} nuls, ${r[2]} défaites en série 3${move ? (move > 0 ? ", renforcée depuis" : ", affaiblie depuis") : ""}`,
    wl: (w: number, l: number) => `${w} % V · ${l} % D`,
    stronger: "▲ renforcée",
    weaker: "▼ affaiblie",
    date: "27 novembre 2026",
    title: "Notes de patch",
    intro:
      "Depuis le patch du 25 novembre, trois séries de matchs IA contre IA ont été jouées, chaque équipe contre toutes les autres (910 matchs pour la dernière). Elles ont montré que la Force ne servait à rien, que la taille du gardien décidait de beaucoup trop de matchs et qu’une équipe menée ne revenait presque jamais. Ce patch corrige ces trois points, un vieux bug de tir, et retouche 10 équipes sur 14.",
    online:
      "En ligne, les deux joueurs doivent avoir la nouvelle version du mod pour jouer ensemble. Les valeurs des équipes seront encore ajustées si la prochaine série de matchs le demande.",
    findingsSub: "Sur les séries de matchs IA contre IA jouées depuis le 25 novembre.",
    findingsTitle: "Ce que la méta a montré",
    gameSub: "Ce qui change pour toutes les équipes.",
    gameTitle: "Changements de jeu",
    forceTitle: "La Force, enfin utile",
    force: [
      <>
        {b("Portée de tir")} : au-dessus de Force 90, chaque point permet de tirer 0,5 % plus loin (+7,5 % à Force 105). En
        dessous de 90, la portée reste celle d’origine : pas de pénalité.
      </>,
      <>
        {b("Tirs droits en hauteur")} : au-dessus de Force 90, une partie des tirs qui partaient en lob part maintenant en tir
        droit et haut, plus dur à lire pour le gardien. L’effet reste faible : environ un tir de loin sur dix pour un gros
        tireur.
      </>,
      <>La précision ne change pas avec la Force : un tir de loin reste aussi dispersé.</>,
    ],
    accuracyTitle: "Précision et vitesse",
    accuracy: [
      <>Un point de Précision réduit maintenant l’écart des tirs de {b("2,5 %")} au lieu de 2 %. Un point de Réflexe donne {b("0,7 %")} de vitesse au lieu de 0,8 %.</>,
      <>Sur la méta, un point de Réflexe valait bien deux points de Précision : le Réflexe reste compté double dans l’équilibrage.</>,
    ],
    keeperTitle: "Aide aux petits gardiens",
    keeper: [
      <>
        Pour les arrêts, un gardien compte maintenant comme s’il mesurait au moins {b(KEEPER_MIN)} de haut (ballons hauts,
        décision de sauter) et {b(KEEPER_MIN_WIDTH)} de large (ballons sur le côté). Le Robot, le Requin, la Tortue, la
        Panthère et les autres petits gardiens arrêtent plus de tirs.
      </>,
      <>Seul le gardien en profite : la hitbox, le tacle et la réception des joueurs de champ ne changent pas.</>,
    ],
    axisTitle: "Correction : tirs dans l’axe",
    axis: "Un tir droit visé au centre du but s’écartait toujours du même côté. Il part maintenant d’un côté ou de l’autre au hasard : les deux côtés du but ont le même taux de buts.",
    changedSub: "Barre pâle : 25 novembre. Barre pleine : maintenant.",
    changedTitle: "Équipes modifiées depuis le 25 novembre",
    badgeNote: (
      <>
        Le badge donne la {b("place de l’équipe sur 14")} dans la série 3 (vert : dans les 4 premières, rouge : dans les 5
        dernières), et la barre du bas son bilan sur ses 130 matchs. Mesuré avant les dernières retouches.
      </>
    ),
    place: (n: number) => `${n}${n === 1 ? "re" : "e"} sur 14`,
    placeTip: "Place de l’équipe dans la série 3 (910 matchs)",
    unchanged: (list: string) => `${list} gardent leurs stats du 25 novembre.`,
    tierSub:
      "Mesurée sur la série 3 (910 matchs, IA de niveau 7 et 8, 130 matchs par équipe). Les flèches montrent les équipes retouchées depuis : elles devraient monter ou descendre d’un cran à la prochaine série.",
    tierNote:
      "V : part de matchs gagnés, D : part de matchs perdus (le reste, ce sont des nuls). Les équipes sont rangées comme au classement d’un championnat : une victoire rapporte 3 points, un nul 1. Avec 130 matchs par équipe, le hasard suffit à faire bouger une équipe de quelques pourcents : deux équipes voisines se valent.",
    superSub: "Pour qu’une équipe menée puisse revenir, sans que le super devienne facile à avoir.",
    superTitle: "Jauge SUPER",
    catchTitle: "Rattrapage de l’équipe menée",
    catchText:
      "Une équipe menée remplit sa jauge 20 % plus vite par but de retard, jamais plus de 40 %. Ça vaut pour la possession comme pour les actions. Il faut toujours 5 lettres : sur une mi-temps entière à un but de retard, ça fait environ une demi-lettre de plus.",
    catchHead: ["Score", "Jauge", "Possession", "Tirs cadrés / arrêts", "Récupérations"],
    noGolden: "Pas de rattrapage au but en or.",
    letterFor: "Une lettre pour…",
    // patch précédent
    oldChip: "25 novembre 2026 · patch précédent",
    oldTitle: "Rééquilibrage des équipes",
    oldIntro:
      "Les 14 équipes sont rééquilibrées. Certaines stats valaient beaucoup plus que d’autres, et la taille des animaux, qui compte énormément pour récupérer le ballon, n’était pas prise en compte. La jauge SUPER est aussi gardée à la mi-temps, et de nouvelles actions la remplissent (en bas de la page).",
    oldCards: [
      {
        title: "La taille compte",
        text: "Chaque animal a sa hitbox, de 45 (Robot) à 110 de large (Gorille). Plus elle est large, plus le joueur attrape le ballon et tacle de loin : le Gorille contrôle le ballon 50 à 60 % plus loin que le Robot, et tacle 25 % plus loin. Les gros animaux paient maintenant cet avantage en vitesse ou en précision.",
      },
      {
        title: "La vitesse compte double",
        text: "Le Réflexe sert aux 7 joueurs pendant tout le match, la Force et la Précision seulement au moment de tirer. Un point de Réflexe vaut donc deux points des autres stats.",
      },
      {
        title: "Au-delà de 100",
        text: "Les petites équipes peuvent dépasser 100 pour compenser. La Précision passe de 3 % à 2 % d’effet par point, et vitesse de 0.5 à 0.8 pour qu’une Précision de 114 reste humaine : les tirs de la Tortue s’écartent deux fois moins que la moyenne.",
      },
    ],
    byTeamSub: "Barre pâle : avant. Barre pleine : après. Équilibre : la note globale de l’équipe (stats + taille) avant le patch, comparée à la cible.",
    byTeam: "Équipe par équipe",
    ruleTitle: "La règle",
    rule: "Pour chaque équipe : (Force − 90) + (Précision − 90) + 2 × (Réflexe − 90) + bonus de taille = 10. Le bonus de taille vaut 0,8 par point de rayon au-dessus de 30, avec 12 points de plus pour la hauteur de la Girafe. Ces poids viennent d’estimations : ils seront ajustés selon les résultats des matchs en ligne (voir la page Méta).",
    oldSuperSub: "La jauge ne se vide plus à la mi-temps, et la possession n’est plus le seul moyen de la remplir.",
    keptTitle: "Gardée à la mi-temps",
    kept: "Avant, toutes les lettres disparaissaient au changement de côté. Maintenant chaque équipe garde ses lettres et le super qu’elle avait tiré. Un super complet en fin de 1re mi-temps reste utilisable en 2e mi-temps. La jauge ne repart à zéro qu’au début d’un match.",
    reserveTitle: "Pas de réserve",
    reserve: "Les seuils sont volontairement hauts pour que le super reste rare. Rien ne se compte quand la jauge est pleine, pendant un super ou au but en or : impossible de stocker des lettres d’avance.",
    letters: "5 lettres (S‑U‑P‑E‑R) font un super. Les compteurs continuent d’une mi-temps à l’autre.",
    isNew: "nouveau",
    balance: { weaker: "Affaiblie", stronger: "Renforcée", adjusted: "Ajustée" },
    gapTip: (gap: string) => `Écart à la cible avant le patch : ${gap}`,
    sizeBonus: "bonus taille",
    record: ["victoires", "nuls", "défaites"],
    recordTip: (r: [number, number, number], n: number) => `Série 3 : ${r[0]} victoires, ${r[1]} nuls, ${r[2]} défaites sur ${n} matchs`,
  },
  {
    en: {
      metaTitle: "Patch notes",
      metaDesc:
        "27 November patch after three series of AI vs AI matches: Power finally matters, small goalkeepers get help, the SUPER gauge helps the trailing team, 10 teams tweaked and the tier list.",
      oldSources: [
        { title: "10 s of possession", note: "As before: passes don't break possession." },
        { title: "1 goal", note: "As before, except a goal from a super shot." },
        { title: "8 shots on target", note: "Saved by the goalkeeper or scored. A shot that's off target, blocked or hits the post doesn't count, and neither does the super shot." },
        { title: "15 balls won back", note: "Every ball taken from the opponent: tackle or interception." },
        { title: "8 saves", note: "Every save by your goalkeeper." },
      ],
      teams: {
        6: { role: "Defensive wall", note: "The biggest hitbox in the game with neutral stats: the Gorilla slows down and aims worse, but shoots harder." },
        13: { role: "Powerful and fast", note: "Top speed with no weakness at all: it loses a bit of speed and accuracy and gains shot power." },
        3: { role: "Bulky", note: "Very wide, it won back too many balls: it slows down." },
        1: { role: "Big shooter", note: "Even more power, less accurate shots." },
        5: { role: "Aerial game", note: "It catches high balls nobody else can reach and, in goal, stops high shots without jumping. It pays for it in accuracy." },
        2: { role: "Fast", note: "Already on target: no change." },
        4: { role: "Fast", note: "A small boost to shooting." },
        0: { role: "All-rounder", note: "Nothing special before, now a little better everywhere." },
        12: { role: "Powerful", note: "Gets its speed back and shoots even harder." },
        7: { role: "Finisher", note: "Was identical to the Panther and the Turtle: becomes the best scorer." },
        8: { role: "Quick and accurate", note: "Much faster, weaker shots." },
        9: { role: "Striker", note: "Small hitbox and average stats: it becomes a real long-range threat." },
        11: { role: "Small and accurate", note: "The smallest hitbox: it makes up for it with accuracy above 100." },
        10: { role: "Sharpshooter", note: "Slow and small, the weakest team: its shots are now the most accurate in the game." },
      },
      changes: {
        5: "Top of series 1 and 3, with an almost unbeatable goalkeeper (3.2 goals per 100 shots faced). It loses its bonus shot range (Power 90) and 3 Accuracy points: it has to build play to score.",
        3: "Still in the top three, carried by its goalkeeper (3.9 goals per 100 shots). It loses 2 Reflex points.",
        10: "Last in all three series (20 % wins and 52 % losses in series 3). Too slow to make use of its accuracy: it trades 6 Accuracy points for 8 Reflex points.",
        11: "The smallest goalkeeper in the game (10.1 goals per 100 shots, the worst rate). It shoots harder and runs faster, and its goalkeeper gets help both in height and width.",
        9: "Last in series 1 despite its Power 110, which brought it nothing. 5 points move to Accuracy, then +2 Accuracy and Reflex after series 3.",
        8: "Near the bottom of series 3 (30 % wins, 43 % losses). It gains 4 Power points: its shots are harder.",
        12: "5 Power points move to Accuracy, then 4 more after series 3, where it was only 10th. It stays a power team: it shoots from further than the baseline.",
        1: "Still the big shooter: it shoots 7.5 % further and more often hits straight and high, but 5 Power points go to Accuracy.",
        6: "Second to last in series 1, with a small goalkeeper. 5 Power points move to Accuracy and its goalkeeper benefits from the help for small goalkeepers.",
        13: "Too few shots on target and one of the weakest goalkeepers: 5 Power points move to Accuracy.",
      },
      findings: [
        {
          title: "Power was useless",
          text: "It only made the ball go faster. Teams with Power 110 even had the lowest goals-per-shot-on-target rate (30 %, against 39 % for the Turtle and the Panther).",
        },
        {
          title: "Goalkeeping is about size",
          text: "Per 100 shots faced, the Giraffe concedes 3.2 goals and the Dino 3.9, the Turtle 9.2 and the Robot 10.1, almost in order of model size. Even after the help for small goalkeepers, this is what separates the top from the bottom of the table.",
        },
        {
          title: "Supers snowball",
          text: "The team using the most supers won 70 % of its matches and lost only 4.5 %. On top of that, every goal gave a letter to the scoring team. Two goals down, a team avoided defeat only 11 % of the time.",
        },
        {
          title: "Central shots always drifted the same way",
          text: "An original bug: the spread of a straight shot aimed at the centre always went the same way. Shots to one side of the goal scored 8.5 %, those to the other side 5.1 %.",
        },
      ],
      nowSources: [
        { title: "10 s of possession", note: "As before. Faster for a team that's behind (see the table)." },
        { title: "8 shots on target", note: "Saved by the goalkeeper or scored. The super shot doesn't count." },
        { title: "15 balls won back", note: "Tackle or interception." },
        { title: "8 saves", note: "Every save by your goalkeeper." },
        { title: "A goal", note: "No longer gives a letter: scoring is reward enough." },
      ],
      badges: { faster: "faster when behind", removed: "removed" },
      catchUp: ["Level or ahead", "1 goal behind", "2 or more goals behind"],
      tiers: ["Above the rest", "Very solid", "Average", "Lagging", "Trailing"],
      stats: [
        { label: "Power", hint: "shot strength" },
        { label: "Accuracy", hint: "shot spread" },
        { label: "Reflex", hint: "speed" },
      ],
      noTeam: "No team",
      tierTip: (name, r, move) =>
        `${name}: ${r[0]} wins, ${r[1]} draws, ${r[2]} losses in series 3${move ? (move > 0 ? ", strengthened since" : ", weakened since") : ""}`,
      wl: (w, l) => `${w} % W · ${l} % L`,
      stronger: "▲ strengthened",
      weaker: "▼ weakened",
      date: "27 November 2026",
      title: "Patch notes",
      intro:
        "Since the 25 November patch, three series of AI vs AI matches have been played, every team against every other (910 matches in the last one). They showed that Power was useless, that goalkeeper size decided far too many matches and that a team that fell behind almost never came back. This patch fixes those three points and an old shooting bug, and tweaks 10 of the 14 teams.",
      online:
        "Online, both players need the new version of the mod to play together. Team values will be adjusted again if the next series of matches calls for it.",
      findingsSub: "From the AI vs AI match series played since 25 November.",
      findingsTitle: "What the meta showed",
      gameSub: "What changes for every team.",
      gameTitle: "Gameplay changes",
      forceTitle: "Power, finally useful",
      force: [
        <>
          {b("Shot range")}: above Power 90, each point lets you shoot 0.5 % further (+7.5 % at Power 105). Below 90, range stays
          as in the original game: no penalty.
        </>,
        <>
          {b("Straight high shots")}: above Power 90, some shots that used to go out as lobs now go straight and high, which is
          harder for the goalkeeper to read. The effect is small: about one long shot in ten for a big shooter.
        </>,
        <>Accuracy doesn&apos;t change with Power: a long shot is just as scattered.</>,
      ],
      accuracyTitle: "Accuracy and speed",
      accuracy: [
        <>One Accuracy point now reduces shot spread by {b("2.5 %")} instead of 2 %. One Reflex point gives {b("0.7 %")} speed instead of 0.8 %.</>,
        <>In the meta, one Reflex point was worth a good two Accuracy points: Reflex still counts double in the balancing.</>,
      ],
      keeperTitle: "Help for small goalkeepers",
      keeper: [
        <>
          For saves, a goalkeeper now counts as at least {b(KEEPER_MIN)} tall (high balls, decision to jump) and{" "}
          {b(KEEPER_MIN_WIDTH)} wide (balls to the side). The Robot, the Shark, the Turtle, the Panther and the other small
          goalkeepers stop more shots.
        </>,
        <>Only the goalkeeper benefits: the hitbox, tackling and ball control of outfield players don&apos;t change.</>,
      ],
      axisTitle: "Fix: central shots",
      axis: "A straight shot aimed at the centre of the goal always drifted to the same side. It now goes to one side or the other at random: both sides of the goal have the same scoring rate.",
      changedSub: "Faded bar: 25 November. Solid bar: now.",
      changedTitle: "Teams changed since 25 November",
      badgeNote: (
        <>
          The badge shows the {b("team's place out of 14")} in series 3 (green: in the top 4, red: in the bottom 5), and the
          bottom bar its record over its 130 matches. Measured before the latest tweaks.
        </>
      ),
      place: (n) => `${n}${n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th"} of 14`,
      placeTip: "Team's place in series 3 (910 matches)",
      unchanged: (list) => `${list} keep their 25 November stats.`,
      tierSub:
        "Measured on series 3 (910 matches, level 7 and 8 AI, 130 matches per team). The arrows show the teams tweaked since: they should move up or down a notch in the next series.",
      tierNote:
        "W: share of matches won, L: share of matches lost (the rest are draws). Teams are ranked like a league table: a win is worth 3 points, a draw 1. With 130 matches per team, chance alone can move a team by a few percent: two neighbouring teams are equally good.",
      superSub: "So that a trailing team can come back, without the super becoming easy to get.",
      superTitle: "SUPER gauge",
      catchTitle: "Catch-up for the trailing team",
      catchText:
        "A team that's behind fills its gauge 20 % faster per goal of deficit, never more than 40 %. This applies to possession as well as to actions. It still takes 5 letters: over a whole half one goal down, that's about half a letter more.",
      catchHead: ["Score", "Gauge", "Possession", "Shots on target / saves", "Recoveries"],
      noGolden: "No catch-up during golden goal.",
      letterFor: "A letter for…",
      oldChip: "25 November 2026 · previous patch",
      oldTitle: "Team rebalance",
      oldIntro:
        "All 14 teams are rebalanced. Some stats were worth much more than others, and the size of the animals, which matters enormously for winning the ball, wasn't taken into account. The SUPER gauge is also kept at half-time, and new actions fill it (at the bottom of the page).",
      oldCards: [
        {
          title: "Size matters",
          text: "Each animal has its own hitbox, from 45 (Robot) to 110 wide (Gorilla). The wider it is, the further away the player can catch the ball and tackle: the Gorilla controls the ball 50 to 60 % further than the Robot, and tackles 25 % further. Big animals now pay for this advantage in speed or accuracy.",
        },
        {
          title: "Speed counts double",
          text: "Reflex helps all 7 players throughout the match, Power and Accuracy only when shooting. One Reflex point is therefore worth two points of the other stats.",
        },
        {
          title: "Beyond 100",
          text: "Small teams can go above 100 to compensate. Accuracy goes from 3 % to 2 % effect per point, and speed from 0.5 to 0.8, so that an Accuracy of 114 stays human: the Turtle's shots spread half as much as average.",
        },
      ],
      byTeamSub: "Faded bar: before. Solid bar: after. Balance: the team's overall rating (stats + size) before the patch, compared to the target.",
      byTeam: "Team by team",
      ruleTitle: "The rule",
      rule: "For each team: (Power − 90) + (Accuracy − 90) + 2 × (Reflex − 90) + size bonus = 10. The size bonus is 0.8 per point of radius above 30, with 12 extra points for the Giraffe's height. These weights are estimates: they will be adjusted based on the results of online matches (see the Meta page).",
      oldSuperSub: "The gauge no longer empties at half-time, and possession is no longer the only way to fill it.",
      keptTitle: "Kept at half-time",
      kept: "Before, all letters disappeared when the teams switched sides. Now each team keeps its letters and the super it had drawn. A full super at the end of the 1st half can still be used in the 2nd half. The gauge only resets at the start of a match.",
      reserveTitle: "No stockpiling",
      reserve: "The thresholds are deliberately high so that the super stays rare. Nothing counts while the gauge is full, during a super or in golden goal: you can't store letters in advance.",
      letters: "5 letters (S‑U‑P‑E‑R) make a super. The counters carry over from one half to the next.",
      isNew: "new",
      balance: { weaker: "Weakened", stronger: "Strengthened", adjusted: "Adjusted" },
      gapTip: (gap) => `Gap to the target before the patch: ${gap}`,
      sizeBonus: "size bonus",
      record: ["wins", "draws", "losses"],
      recordTip: (r, n) => `Series 3: ${r[0]} wins, ${r[1]} draws, ${r[2]} losses in ${n} matches`,
    },
    pl: {
      metaTitle: "Informacje o patchu",
      metaDesc:
        "Patch z 27 listopada po trzech seriach meczów SI kontra SI: Siła wreszcie się liczy, mali bramkarze dostają pomoc, pasek SUPER pomaga przegrywającym, 10 drużyn poprawionych i tier lista.",
      oldSources: [
        { title: "10 s posiadania piłki", note: "Jak wcześniej: podania nie przerywają posiadania." },
        { title: "1 gol", note: "Jak wcześniej, z wyjątkiem gola z superstrzału." },
        { title: "8 celnych strzałów", note: "Obronione przez bramkarza albo zakończone golem. Strzał niecelny, zablokowany lub w słupek się nie liczy, superstrzał też nie." },
        { title: "15 odebranych piłek", note: "Każda piłka odebrana rywalowi: wślizg lub przechwyt." },
        { title: "8 obron", note: "Każda obrona twojego bramkarza." },
      ],
      teams: {
        6: { role: "Defensywny mur", note: "Największy hitbox w grze przy neutralnych statystykach: Goryl zwalnia i gorzej celuje, ale mocniej strzela." },
        13: { role: "Silny i szybki", note: "Maksymalna szybkość bez żadnych wad: traci trochę szybkości i precyzji, zyskuje siłę strzału." },
        3: { role: "Masywny", note: "Bardzo szeroki, odbierał za dużo piłek: zwalnia." },
        1: { role: "Mocny strzelec", note: "Jeszcze więcej siły, mniej celne strzały." },
        5: { role: "Gra w powietrzu", note: "Łapie wysokie piłki, do których nikt inny nie sięga, a w bramce broni wysokie strzały bez skakania. Płaci za to precyzją." },
        2: { role: "Szybka", note: "Już w celu: bez zmian." },
        4: { role: "Szybka", note: "Mały plus do strzałów." },
        0: { role: "Wszechstronny", note: "Wcześniej nic szczególnego, teraz trochę lepszy we wszystkim." },
        12: { role: "Silny", note: "Odzyskuje szybkość i strzela jeszcze mocniej." },
        7: { role: "Snajper pola karnego", note: "Był identyczny jak Pantera i Żółw: zostaje najlepszym strzelcem." },
        8: { role: "Zwinna i precyzyjna", note: "Dużo szybsza, słabsze strzały." },
        9: { role: "Strzelec", note: "Mały hitbox i przeciętne statystyki: staje się prawdziwym zagrożeniem z dystansu." },
        11: { role: "Mały i precyzyjny", note: "Najmniejszy hitbox: nadrabia precyzją powyżej 100." },
        10: { role: "Snajperka", note: "Wolna i mała, najsłabsza drużyna: jej strzały są teraz najcelniejsze w grze." },
      },
      changes: {
        5: "Pierwsza w seriach 1 i 3, z niemal nie do pokonania bramkarką (3,2 gola na 100 strzałów rywali). Traci bonusowy zasięg strzału (Siła 90) i 3 punkty Precyzji: żeby strzelić, musi budować akcje.",
        3: "Nadal w ścisłej czołówce, dzięki bramkarzowi (3,9 gola na 100 strzałów). Traci 2 punkty Refleksu.",
        10: "Ostatnia we wszystkich trzech seriach (20 % zwycięstw i 52 % porażek w serii 3). Zbyt wolna, by wykorzystać precyzję: oddaje 6 punktów Precyzji za 8 punktów Refleksu.",
        11: "Najmniejszy bramkarz w grze (10,1 gola na 100 strzałów, najgorszy wynik). Strzela mocniej i biega szybciej, a jego bramkarz dostaje pomoc i na wysokość, i na szerokość.",
        9: "Ostatni w serii 1 mimo Siły 110, która nic mu nie dawała. 5 punktów przechodzi do Precyzji, a po serii 3 dochodzi +2 do Precyzji i Refleksu.",
        8: "W dole tabeli serii 3 (30 % zwycięstw, 43 % porażek). Zyskuje 4 punkty Siły: jej strzały są mocniejsze.",
        12: "5 punktów Siły przechodzi do Precyzji, a po serii 3, w której był dopiero 10., kolejne 4. Pozostaje silną drużyną: strzela z dalszej odległości niż bazowo.",
        1: "Nadal mocny strzelec: strzela o 7,5 % dalej i częściej uderza prosto i wysoko, ale 5 punktów Siły idzie do Precyzji.",
        6: "Przedostatni w serii 1, z małym bramkarzem. 5 punktów Siły przechodzi do Precyzji, a jego bramkarz korzysta z pomocy dla małych bramkarzy.",
        13: "Za mało celnych strzałów i jeden z najsłabszych bramkarzy: 5 punktów Siły przechodzi do Precyzji.",
      },
      findings: [
        {
          title: "Siła była bezużyteczna",
          text: "Tylko przyspieszała piłkę. Drużyny z Siłą 110 miały wręcz najniższy odsetek goli z celnych strzałów (30 %, wobec 39 % u Żółwia i Pantery).",
        },
        {
          title: "Bramkarz to kwestia wzrostu",
          text: "Na 100 strzałów rywali Żyrafa traci 3,2 gola, Dinozaur 3,9, Żółw 9,2, a Robot 10,1, prawie w kolejności wielkości modelu. Nawet po pomocy dla małych bramkarzy to właśnie dzieli górę i dół tabeli.",
        },
        {
          title: "Supery napędzają się same",
          text: "Drużyna, która użyła więcej superów, wygrywała 70 % meczów i przegrywała tylko 4,5 %. Do tego każdy gol dawał literę strzelającej drużynie. Przegrywając dwoma golami, drużyna unikała porażki tylko w 11 % przypadków.",
        },
        {
          title: "Strzały w środek zawsze uciekały w tę samą stronę",
          text: "Błąd z oryginalnej gry: odchylenie prostego strzału w środek bramki zawsze szło w tę samą stronę. Strzały w jedną stronę bramki dawały 8,5 % goli, w drugą 5,1 %.",
        },
      ],
      nowSources: [
        { title: "10 s posiadania piłki", note: "Jak wcześniej. Szybciej dla przegrywającej drużyny (patrz tabela)." },
        { title: "8 celnych strzałów", note: "Obronione przez bramkarza albo zakończone golem. Superstrzał się nie liczy." },
        { title: "15 odebranych piłek", note: "Wślizg lub przechwyt." },
        { title: "8 obron", note: "Każda obrona twojego bramkarza." },
        { title: "Gol", note: "Nie daje już litery: sam gol jest wystarczającą nagrodą." },
      ],
      badges: { faster: "szybciej przy stracie", removed: "usunięte" },
      catchUp: ["Remis lub prowadzenie", "Strata 1 gola", "Strata 2 goli lub więcej"],
      tiers: ["Ponad stawką", "Bardzo solidne", "Średnia", "W tyle", "Na szarym końcu"],
      stats: [
        { label: "Siła", hint: "moc strzałów" },
        { label: "Precyzja", hint: "rozrzut strzałów" },
        { label: "Refleks", hint: "szybkość" },
      ],
      noTeam: "Brak drużyn",
      tierTip: (name, r, move) =>
        `${name}: zwycięstwa ${r[0]}, remisy ${r[1]}, porażki ${r[2]} w serii 3${move ? (move > 0 ? ", od tego czasu wzmocniona" : ", od tego czasu osłabiona") : ""}`,
      wl: (w, l) => `${w} % Z · ${l} % P`,
      stronger: "▲ wzmocniona",
      weaker: "▼ osłabiona",
      date: "27 listopada 2026",
      title: "Informacje o patchu",
      intro:
        "Od patcha z 25 listopada rozegrano trzy serie meczów SI kontra SI, każda drużyna z każdą (910 meczów w ostatniej). Pokazały, że Siła była bezużyteczna, że wzrost bramkarza decydował o zbyt wielu meczach i że przegrywająca drużyna prawie nigdy nie odrabiała strat. Ten patch poprawia te trzy rzeczy oraz stary błąd strzałów i zmienia 10 z 14 drużyn.",
      online:
        "Online obaj gracze muszą mieć nową wersję moda, żeby grać razem. Wartości drużyn będą jeszcze poprawiane, jeśli wymaga tego kolejna seria meczów.",
      findingsSub: "Na podstawie serii meczów SI kontra SI rozegranych od 25 listopada.",
      findingsTitle: "Co pokazała meta",
      gameSub: "Co zmienia się dla wszystkich drużyn.",
      gameTitle: "Zmiany w rozgrywce",
      forceTitle: "Siła wreszcie przydatna",
      force: [
        <>
          {b("Zasięg strzału")}: powyżej Siły 90 każdy punkt pozwala strzelać o 0,5 % dalej (+7,5 % przy Sile 105). Poniżej 90
          zasięg zostaje taki jak w oryginale: bez kary.
        </>,
        <>
          {b("Proste wysokie strzały")}: powyżej Siły 90 część strzałów, które wcześniej szły lobem, leci teraz prosto i wysoko,
          co trudniej odczytać bramkarzowi. Efekt jest niewielki: mniej więcej jeden strzał z dystansu na dziesięć u mocnego
          strzelca.
        </>,
        <>Precyzja nie zmienia się wraz z Siłą: strzał z daleka jest tak samo rozproszony.</>,
      ],
      accuracyTitle: "Precyzja i szybkość",
      accuracy: [
        <>Punkt Precyzji zmniejsza teraz rozrzut strzałów o {b("2,5 %")} zamiast 2 %. Punkt Refleksu daje {b("0,7 %")} szybkości zamiast 0,8 %.</>,
        <>W mecie punkt Refleksu był wart dobre dwa punkty Precyzji: Refleks nadal liczy się podwójnie w balansie.</>,
      ],
      keeperTitle: "Pomoc dla małych bramkarzy",
      keeper: [
        <>
          Przy obronach bramkarz liczy się teraz tak, jakby miał co najmniej {b(KEEPER_MIN)} wzrostu (wysokie piłki, decyzja o
          skoku) i {b(KEEPER_MIN_WIDTH)} szerokości (piłki z boku). Robot, Rekin, Żółw, Pantera i inni mali bramkarze bronią
          więcej strzałów.
        </>,
        <>Korzysta na tym tylko bramkarz: hitbox, wślizgi i przyjęcie piłki zawodników z pola się nie zmieniają.</>,
      ],
      axisTitle: "Poprawka: strzały w środek",
      axis: "Prosty strzał w środek bramki zawsze odchylał się w tę samą stronę. Teraz leci losowo w jedną albo drugą: obie strony bramki dają tyle samo goli.",
      changedSub: "Blady pasek: 25 listopada. Pełny pasek: teraz.",
      changedTitle: "Drużyny zmienione od 25 listopada",
      badgeNote: (
        <>
          Plakietka pokazuje {b("miejsce drużyny na 14")} w serii 3 (zielona: w pierwszej czwórce, czerwona: w ostatniej piątce),
          a dolny pasek jej bilans ze 130 meczów. Zmierzone przed ostatnimi poprawkami.
        </>
      ),
      place: (n) => `${n}. miejsce z 14`,
      placeTip: "Miejsce drużyny w serii 3 (910 meczów)",
      unchanged: (list) => `${list} zachowują statystyki z 25 listopada.`,
      tierSub:
        "Zmierzona na serii 3 (910 meczów, SI na poziomie 7 i 8, 130 meczów na drużynę). Strzałki pokazują drużyny poprawione od tego czasu: w kolejnej serii powinny przesunąć się o stopień w górę lub w dół.",
      tierNote:
        "Z: odsetek wygranych meczów, P: odsetek przegranych (reszta to remisy). Drużyny są ułożone jak w tabeli ligowej: zwycięstwo daje 3 punkty, remis 1. Przy 130 meczach na drużynę sam przypadek potrafi przesunąć drużynę o kilka procent: dwie sąsiednie drużyny są sobie równe.",
      superSub: "Żeby przegrywająca drużyna mogła odrobić straty, a super nie stał się łatwy do zdobycia.",
      superTitle: "Pasek SUPER",
      catchTitle: "Pomoc dla przegrywającej drużyny",
      catchText:
        "Przegrywająca drużyna napełnia pasek o 20 % szybciej za każdego straconego gola różnicy, maksymalnie o 40 %. Dotyczy to zarówno posiadania piłki, jak i akcji. Nadal potrzeba 5 liter: przez całą połowę przy stracie jednego gola daje to mniej więcej pół litery więcej.",
      catchHead: ["Wynik", "Pasek", "Posiadanie", "Celne strzały / obrony", "Odbiory"],
      noGolden: "Brak pomocy przy złotym golu.",
      letterFor: "Litera za…",
      oldChip: "25 listopada 2026 · poprzedni patch",
      oldTitle: "Nowy balans drużyn",
      oldIntro:
        "Wszystkie 14 drużyn dostało nowy balans. Niektóre statystyki były warte dużo więcej niż inne, a wielkość zwierząt, która bardzo liczy się przy odbiorze piłki, nie była brana pod uwagę. Pasek SUPER zostaje też zachowany w przerwie, a napełniają go nowe akcje (na dole strony).",
      oldCards: [
        {
          title: "Wielkość ma znaczenie",
          text: "Każde zwierzę ma swój hitbox, od 45 (Robot) do 110 szerokości (Goryl). Im jest szerszy, tym z dalszej odległości zawodnik łapie piłkę i wchodzi wślizgiem: Goryl przyjmuje piłkę o 50–60 % dalej niż Robot i wchodzi wślizgiem o 25 % dalej. Duże zwierzęta płacą teraz za tę przewagę szybkością lub precyzją.",
        },
        {
          title: "Szybkość liczy się podwójnie",
          text: "Refleks pomaga wszystkim 7 zawodnikom przez cały mecz, Siła i Precyzja tylko przy strzale. Punkt Refleksu jest więc wart dwa punkty pozostałych statystyk.",
        },
        {
          title: "Powyżej 100",
          text: "Małe drużyny mogą przekroczyć 100, żeby to nadrobić. Precyzja daje teraz 2 % zamiast 3 % na punkt, a szybkość 0,8 zamiast 0,5, żeby Precyzja 114 pozostała ludzka: strzały Żółwia mają o połowę mniejszy rozrzut niż średnia.",
        },
      ],
      byTeamSub: "Blady pasek: przed. Pełny pasek: po. Balans: ogólna ocena drużyny (statystyki + wielkość) przed patchem w porównaniu z celem.",
      byTeam: "Drużyna po drużynie",
      ruleTitle: "Zasada",
      rule: "Dla każdej drużyny: (Siła − 90) + (Precyzja − 90) + 2 × (Refleks − 90) + bonus za wielkość = 10. Bonus za wielkość to 0,8 za każdy punkt promienia powyżej 30, plus 12 punktów za wzrost Żyrafy. Te wagi to szacunki: będą poprawiane na podstawie wyników meczów online (patrz strona Meta).",
      oldSuperSub: "Pasek nie opróżnia się już w przerwie, a posiadanie piłki nie jest jedynym sposobem, by go napełnić.",
      keptTitle: "Zachowany w przerwie",
      kept: "Wcześniej wszystkie litery znikały przy zmianie stron. Teraz każda drużyna zachowuje swoje litery i wylosowany super. Pełny super pod koniec 1. połowy można wykorzystać w 2. połowie. Pasek zeruje się dopiero na początku meczu.",
      reserveTitle: "Bez zapasów",
      reserve: "Progi są celowo wysokie, żeby super pozostał rzadki. Nic się nie liczy, gdy pasek jest pełny, w trakcie supera ani przy złotym golu: nie da się zbierać liter na zapas.",
      letters: "5 liter (S‑U‑P‑E‑R) daje super. Liczniki przechodzą z jednej połowy na drugą.",
      isNew: "nowość",
      balance: { weaker: "Osłabiona", stronger: "Wzmocniona", adjusted: "Dopasowana" },
      gapTip: (gap) => `Odchylenie od celu przed patchem: ${gap}`,
      sizeBonus: "bonus za wielkość",
      record: ["zwycięstwa", "remisy", "porażki"],
      recordTip: (r, n) => `Seria 3: zwycięstwa ${r[0]}, remisy ${r[1]}, porażki ${r[2]} na ${n} meczów`,
    },
  },
);

type Texts = (typeof T)["fr"];

export async function generateMetadata(): Promise<Metadata> {
  const lang = await getLang();
  return pageMeta(lang, "/patch", { title: T[lang].metaTitle, description: V3_META_DESC[lang] });
}

const decimal = (lang: Lang, n: number) => n.toLocaleString(INTL[lang], { maximumFractionDigits: 1 });

function TierList({ t }: { t: Texts }) {
  const teams = Object.keys(S3_PPM)
    .map(Number)
    .sort((a, c) => S3_PPM[c] - S3_PPM[a] || a - c);
  return (
    <div className="card overflow-hidden">
      {TIERS.map((tier, i) => {
        const next = TIERS[i - 1]?.min ?? Infinity;
        const rows = teams.filter((a) => S3_PPM[a] >= tier.min && S3_PPM[a] < next);
        return (
          <div key={tier.tier} className="flex border-b border-line last:border-b-0">
            <div className="flex w-16 shrink-0 flex-col items-center justify-center py-3 sm:w-24" style={{ background: `${tier.color}26`, boxShadow: `inset 4px 0 0 ${tier.color}` }}>
              <span className="font-display text-4xl leading-none" style={{ color: tier.color }}>{tier.tier}</span>
              <span className="mt-1 hidden text-center text-[0.65rem] font-bold uppercase tracking-wide text-ink-muted sm:block">{t.tiers[i]}</span>
            </div>
            <ul className="flex flex-1 flex-wrap items-center gap-2 p-3">
              {rows.length === 0 && <li className="text-sm text-ink-muted">{t.noTeam}</li>}
              {rows.map((a) => {
                const move = AFTER_S3[a];
                return (
                  <li key={a} className="flex items-center gap-2 rounded-xl border border-line bg-black/25 py-1.5 pl-1.5 pr-3" title={t.tierTip(team(a).name, S3_RECORD[a], move)}>
                    <TeamLogo animal={a} size={34} />
                    <span className="min-w-0">
                      <span className="block font-bold leading-tight text-ink">{team(a).name}</span>
                      <span className="block text-xs text-ink-muted tabular">
                        {t.wl(s3pct(a, 0), s3pct(a, 2))}
                        {move === 1 && <span className="ml-1.5 font-bold text-win">{t.stronger}</span>}
                        {move === -1 && <span className="ml-1.5 font-bold text-loss">{t.weaker}</span>}
                      </span>
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </div>
  );
}

function patchOf(t: Texts, animal: number): TeamPatch {
  const d = PATCH_DATA.find((p) => p.animal === animal)!;
  return { ...d, ...t.teams[animal] };
}

function PatchNow({ lang, t, title }: { lang: Lang; t: Texts; title: string }) {
  const patchCards: TeamPatch[] = CHANGED.map((a) => {
    const old = patchOf(t, a);
    return { ...old, before: old.after, after: CURRENT[a], note: t.changes[a] };
  });
  const unchanged = PATCH_DATA.filter((p) => !CHANGED.includes(p.animal)).map((p) => team(p.animal).name);

  return (
    <div className="space-y-8">
      <div>
        <span className="chip bg-gold-300/15 text-gold-300">{t.date}</span>
        <h2 className="title-game mt-2 text-3xl">{title}</h2>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.intro}</p>
        <p className="mt-2 max-w-3xl text-sm text-ink-muted">{t.online}</p>
      </div>

      <section>
        <SectionTitle sub={t.findingsSub}>{t.findingsTitle}</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2">
          {t.findings.map(({ title, text }, i) => {
            const Icon = FINDING_ICONS[i];
            return (
              <div key={title} className="card flex gap-3 p-5">
                <Icon className="mt-1 size-5 shrink-0 text-gold-300" aria-hidden />
                <div>
                  <h3 className="font-display text-lg text-gold-100">{title}</h3>
                  <p className="mt-1 text-sm text-ink-dim">{text}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section>
        <SectionTitle sub={t.gameSub}>{t.gameTitle}</SectionTitle>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.forceTitle}</h3>
            <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-ink-dim">
              {t.force.map((x, i) => <li key={i}>{x}</li>)}
            </ul>
          </div>
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.accuracyTitle}</h3>
            {t.accuracy.map((x, i) => <p key={i} className="mt-2 text-sm text-ink-dim">{x}</p>)}
          </div>
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.keeperTitle}</h3>
            {t.keeper.map((x, i) => <p key={i} className="mt-2 text-sm text-ink-dim">{x}</p>)}
          </div>
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.axisTitle}</h3>
            <p className="mt-2 text-sm text-ink-dim">{t.axis}</p>
          </div>
        </div>
      </section>

      <section>
        <SectionTitle sub={t.changedSub}>{t.changedTitle}</SectionTitle>
        <p className="mb-4 rounded-xl border border-line bg-black/20 px-4 py-2.5 text-sm text-ink-dim">{t.badgeNote}</p>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {patchCards.map((p) => (
            <TeamCard
              key={p.animal}
              p={p}
              t={t}
              lang={lang}
              chip={{
                label: t.place(S3_RANK[p.animal]),
                cls: `normal-case ${S3_RANK[p.animal] <= 4 ? "bg-win/15 text-win" : S3_RANK[p.animal] >= 10 ? "bg-loss/15 text-loss" : "bg-draw/15 text-draw"}`,
                title: t.placeTip,
              }}
              record={S3_RECORD[p.animal]}
            />
          ))}
        </div>
        <p className="mt-3 text-sm text-ink-muted">
          {t.unchanged(new Intl.ListFormat(INTL[lang], { type: "conjunction" }).format(unchanged))}
        </p>
      </section>

      <section>
        <SectionTitle sub={t.tierSub}>Tier list</SectionTitle>
        <TierList t={t} />
        <p className="mt-3 text-sm text-ink-muted">{t.tierNote}</p>
      </section>

      <section>
        <SectionTitle sub={t.superSub}>{t.superTitle}</SectionTitle>
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.catchTitle}</h3>
            <p className="mt-2 text-sm text-ink-dim">{t.catchText}</p>
            <div className="mt-4 overflow-x-auto">
              <table className="data-table data-table-compact">
                <thead>
                  <tr>
                    <th>{t.catchHead[0]}</th>
                    <th className="text-right">{t.catchHead[1]}</th>
                    <th className="text-right">{t.catchHead[2]}</th>
                    <th className="text-right">{t.catchHead[3]}</th>
                    <th className="text-right">{t.catchHead[4]}</th>
                  </tr>
                </thead>
                <tbody>
                  {CATCH_UP.map((c, i) => (
                    <tr key={i}>
                      <td className="font-bold text-ink">{t.catchUp[i]}</td>
                      <td className="tabular text-right">×{decimal(lang, c.mul)}</td>
                      <td className="tabular text-right">{decimal(lang, c.possession)} s</td>
                      <td className="tabular text-right">{c.shots}</td>
                      <td className="tabular text-right">{c.recov}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-ink-muted">{t.noGolden}</p>
          </div>

          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.letterFor}</h3>
            <ul className="mt-3 space-y-2.5">
              {t.nowSources.map(({ title, note }, i) => {
                const Icon = NOW_SOURCE_ICONS[i];
                const badge = NOW_SOURCE_BADGE[i];
                return (
                  <li key={title} className="flex gap-3 rounded-lg bg-black/20 p-3">
                    <Icon className="mt-0.5 size-5 shrink-0 text-gold-300" aria-hidden />
                    <div className="min-w-0">
                      <p className="font-bold text-ink">
                        <span className={badge === "removed" ? "text-ink-muted line-through" : undefined}>{title}</span>
                        {badge && (
                          <span className={`chip ml-2 ${badge === "removed" ? "bg-loss/15 text-loss" : "bg-win/15 text-win"}`}>
                            {t.badges[badge]}
                          </span>
                        )}
                      </p>
                      <p className="mt-0.5 text-sm text-ink-dim">{note}</p>
                    </div>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}

/** Taille du gardien : celle du modèle, ou le minimum en vert quand l’aide aux petits gardiens joue. */
function KeeperDim({ real, min, lang }: { real: number; min: number; lang: Lang }) {
  if (real >= min) return <>{decimal(lang, real)}</>;
  return (
    <span title={`${decimal(lang, real)} → ${min}`} className="font-bold text-win">
      {min}
    </span>
  );
}

// ---------------------------------------------------------------------------------------------------------------
// Patch du 11 décembre 2026 : versions 2.9 à 2.9.5 (mods/release-notes.md, notes/difficulty.md, docs/rang-solo.md).
// Réglages : mods/data/Data/difficulty.scr (GKNoticeTime_level, AIShotDeviation), ai_params.scr (MaxShotDeviation,
// FeintChance_level), team_stats.scr (FeintChance, Effects, Gorilla, Tiger) ; code : Strategy.GetShotDescription.
// ---------------------------------------------------------------------------------------------------------------

/** Écart des tirs (multiplicateur) : toi, l'IA avant la 2.9.4 (gauche-droite, hauteur), l'IA maintenant. */
const SHOT_ROWS: { you: number; aiX: number; aiY: number }[] = [
  { you: 0.9, aiX: 1, aiY: 1 },
  { you: 0.6, aiX: 1, aiY: 1 },
  { you: 0.6, aiX: 0.85, aiY: 1 },
  { you: 0.6, aiX: 0.7, aiY: 1 },
  { you: 0.6, aiX: 0.55, aiY: 1 },
  { you: 0.6, aiX: 0.4, aiY: 1 },
];
/** Retard du gardien (s) aux niveaux 5 à 10 : avant la 2.9 (0 = réflexe parfait), maintenant. */
const GK_ROWS: { before: number; after: number }[] = [
  { before: 0, after: 0.22 },
  { before: 0, after: 0.17 },
  { before: 0, after: 0.13 },
  { before: 0, after: 0.1 },
  { before: 0, after: 0.08 },
  { before: 0, after: 0.06 },
];
const DEC_ICONS = [TrendingUp, Zap, Target, Swords];
/** Gorille retouché en 2.9 (team_stats.scr), carte comme celles du 27 novembre. */
const DEC_GORILLA = { animal: 6, before: [95, 85, 85] as Stats, after: TEAM_STATS[6], width: 110, size: 20 };
/** Tigre retouché en 2.9.5 : Réflexe 95 → 105. */
const DEC_TIGER = { animal: 13, before: [95, 85, 95] as Stats, after: TEAM_STATS[13], width: 60, size: 0 };

const DEC = dict(
  {
    metaDesc:
      "Patch du 11 décembre (2.9 à 2.9.5) : l'IA tire avec les stats de son équipe, les gardiens n'ont plus de réflexe parfait, l'IA classée suit ton Elo en douceur, feintes à 60 % pour tous, Tigre plus rapide.",
    date: "11 décembre 2026 · versions 2.9 à 2.9.5",
    intro:
      "Ce patch rend le solo plus juste : l'IA ne doit pas gagner grâce à des réflexes ou des tirs impossibles pour un humain, mais par son jeu (pressing, passes, placement, marquage). Elle tire maintenant comme toi, ses gardiens ont un vrai temps de réaction, et les feintes réussissent autant pour tout le monde.",
    online:
      "La mise à jour se fait toute seule au prochain lancement par le raccourci « Pet Soccer (mod) ». La 2.9.5 joue en ligne avec toutes les 2.9.",
    shotTitle: "L'IA tire comme toi",
    shotSub: "Nouveau dans la 2.9.4",
    shotText: [
      "Le jeu d'origine donnait aux tirs de l'IA un écart plus grand que les tiens : jusqu'en Platine, l'IA visait moins bien qu'un joueur humain avec la même équipe. En Expert, Maître et Légende, le mod lui donnait ensuite un bonus de précision, mais seulement de gauche à droite.",
      "Maintenant, l'IA a exactement le même écart que toi, puis la Précision de son équipe : une Tortue de l'IA vise aussi droit qu'une Tortue jouée par toi, à tous les niveaux.",
    ],
    shotHead: ["Rang (Classé)", "Toi", "IA avant", "IA maintenant"],
    shotRanks: ["Bois 3", "Argent 3 à Platine 3", "Platine 2", "Expert (Platine 1)", "Maître (Diamant 2)", "Légende (Challenger)"],
    shotNote: "Multiplicateur de l'écart des tirs (plus petit = plus précis). « IA avant » : gauche-droite / hauteur. Les matchs en ligne ne changent pas : les deux équipes y sont jouées par des humains.",
    gkTitle: "Gardiens : fini le réflexe parfait",
    gkSub: "Nouveau dans la 2.9",
    gkText: [
      "Dès le niveau 5, le gardien de l'IA réagissait instantanément à tes tirs. Il a maintenant un petit temps de réaction, qui baisse avec le niveau sans jamais tomber à zéro.",
      "Sur un tir de près, le gardien attend tout ce retard ; sur un tir de loin, il part au dernier moment utile plus la moitié du retard. En Classé, ton gardien a le même retard quand l'IA tire. En ligne, les deux gardiens ont 0,1\u00a0s.",
    ],
    gkHead: ["Niveau de l'IA", "Avant", "Maintenant"],
    gkLevels: ["5", "6", "7", "Expert (8)", "Maître (9)", "Légende (10)"],
    gkNote: "Niveaux 1 à 4 inchangés : 0,9 / 0,7 / 0,5 / 0,3 s.",
    perfect: "aucun",
    otherTitle: "Aussi dans ce patch",
    others: [
      { title: "Classé : l'IA suit ton Elo en douceur", text: "Le niveau de l'IA vaut 1 + ton Elo ÷ 200 (ex. 650 Elo → niveau 4,25), au lieu de sauter d'un cran tous les 200 Elo. L'IA devient un peu plus forte à chaque victoire.", tag: "2.9" },
      { title: "Feintes : 60 % pour tout le monde", text: "Avant, la réussite dépendait du niveau : 99 % pour toi et 1 % pour l'IA au niveau 1, 25 % pour toi et 85 % pour l'IA en Légende. Maintenant 60 % contre un joueur de champ, pour tout le monde, en solo comme en ligne. Le gardien, lui, ne se fait jamais feinter.", tag: "2.9.1" },
      { title: "La Précision compte un peu plus", text: "Pour toutes les équipes, chaque point de Précision réduit l'écart des tirs de 2,6 % au lieu de 2,5 %.", tag: "2.9" },
      { title: "Et encore", text: "En ligne, stade tiré au hasard. L'IA garde le ballon un instant après un contrôle de la poitrine. Passes en profondeur lobées mieux dosées. Ligue : logos au classement et tableau des playoffs refait.", tag: "2.9 – 2.9.1" },
    ],
    teamTitle: "Équipes retouchées",
    teamSub: "Équilibrage de la 2.9 et de la 2.9.5",
    gorillaNote: "Le mur défensif gagne 4 points de Précision et 4 de Réflexe : environ 9 % d’écart de tir en moins et 3 % de vitesse en plus.",
    tigerNote: "Le Tigre gagne 10 points de Réflexe : environ 7 % de vitesse en plus. En ligne dès le 11 décembre, en solo avec la 2.9.5.",
    novTitle: "Équilibrage des équipes",
  },
  {
    en: {
      metaDesc:
        "11 December patch (2.9 to 2.9.5): the AI shoots with its team's stats, keepers no longer have perfect reflexes, ranked AI follows your Elo smoothly, 60% feints for everyone, faster Tiger.",
      date: "11 December 2026 · versions 2.9 to 2.9.5",
      intro:
        "This patch makes solo play fairer: the AI shouldn't win with reflexes or shots no human could match, but with its play (pressing, passing, positioning, marking). It now shoots like you, its keepers have a real reaction time, and feints succeed as often for everyone.",
      online:
        "The update installs itself the next time you launch with the \"Pet Soccer (mod)\" shortcut. 2.9.5 plays online with every 2.9 version.",
      shotTitle: "The AI shoots like you",
      shotSub: "New in 2.9.4",
      shotText: [
        "The original game gave the AI's shots a wider spread than yours: up to Platinum, the AI aimed worse than a human player with the same team. In Expert, Master and Legend, the mod then gave it an accuracy bonus, but only left to right.",
        "Now the AI has exactly the same spread as you, then its team's Accuracy: an AI Turtle aims as straight as a Turtle you control, at every level.",
      ],
      shotHead: ["Rank (Ranked)", "You", "AI before", "AI now"],
      shotRanks: ["Wood 3", "Silver 3 to Platinum 3", "Platinum 2", "Expert (Platinum 1)", "Master (Diamond 2)", "Legend (Challenger)"],
      shotNote: "Shot spread multiplier (lower = more accurate). \"AI before\": left-right / height. Online matches don't change: both teams are played by humans there.",
      gkTitle: "Keepers: no more perfect reflexes",
      gkSub: "New in 2.9",
      gkText: [
        "From level 5, the AI keeper reacted instantly to your shots. It now has a small reaction time, which goes down with the level but never reaches zero.",
        "On a close-range shot, the keeper waits the whole delay; on a long shot, he moves at the last useful moment plus half the delay. In Ranked, your keeper has the same delay when the AI shoots. Online, both keepers have 0.1\u00a0s.",
      ],
      gkHead: ["AI level", "Before", "Now"],
      gkLevels: ["5", "6", "7", "Expert (8)", "Master (9)", "Legend (10)"],
      gkNote: "Levels 1 to 4 unchanged: 0.9 / 0.7 / 0.5 / 0.3 s.",
      perfect: "none",
      otherTitle: "Also in this patch",
      others: [
        { title: "Ranked: the AI follows your Elo smoothly", text: "The AI level is 1 + your Elo ÷ 200 (e.g. 650 Elo → level 4.25), instead of jumping one step every 200 Elo. The AI gets a little stronger with every win.", tag: "2.9" },
        { title: "Feints: 60% for everyone", text: "Before, success depended on the level: 99% for you and 1% for the AI at level 1, 25% for you and 85% for the AI in Legend. Now 60% against an outfield player, for everyone, solo and online. The keeper is never fooled by a feint.", tag: "2.9.1" },
        { title: "Accuracy counts a bit more", text: "For every team, each Accuracy point cuts shot spread by 2.6% instead of 2.5%.", tag: "2.9" },
        { title: "And more", text: "Online, random stadium. The AI keeps the ball for a moment after a chest control. Better-weighted lobbed through balls. League: logos in the table and a redesigned playoff bracket.", tag: "2.9 – 2.9.1" },
      ],
      teamTitle: "Team changes",
      teamSub: "Balance in 2.9 and 2.9.5",
      gorillaNote: "The defensive wall gains 4 Accuracy and 4 Reflex: about 9% less shot spread and 3% more speed.",
      tigerNote: "The Tiger gains 10 Reflex: about 7% more speed. Online from 11 December, in solo with 2.9.5.",
      novTitle: "Team balance",
    },
    pl: {
      metaDesc:
        "Patch z 11 grudnia (2.9–2.9.5): SI strzela ze statystykami swojej drużyny, bramkarze nie mają już idealnego refleksu, SI rankingowa płynnie podąża za twoim Elo, zwody 60% dla wszystkich, szybszy Tygrys.",
      date: "11 grudnia 2026 · wersje 2.9–2.9.5",
      intro:
        "Ten patch sprawia, że gra solo jest uczciwsza: SI nie powinna wygrywać refleksem ani strzałami nieosiągalnymi dla człowieka, tylko swoją grą (pressing, podania, ustawienie, krycie). Teraz strzela tak jak ty, jej bramkarze mają prawdziwy czas reakcji, a zwody udają się tak samo często każdemu.",
      online:
        "Aktualizacja instaluje się sama przy następnym uruchomieniu skrótem „Pet Soccer (mod)”. Wersja 2.9.5 gra online ze wszystkimi wersjami 2.9.",
      shotTitle: "SI strzela tak jak ty",
      shotSub: "Nowość w 2.9.4",
      shotText: [
        "Oryginalna gra dawała strzałom SI większy rozrzut niż twoim: aż do Platyny SI celowała gorzej niż człowiek grający tą samą drużyną. Na poziomach Ekspert, Mistrz i Legenda mod dawał jej potem premię do celności, ale tylko w poziomie.",
        "Teraz SI ma dokładnie taki sam rozrzut jak ty, a potem Celność swojej drużyny: Żółw SI celuje tak samo prosto jak Żółw, którym grasz ty, na każdym poziomie.",
      ],
      shotHead: ["Ranga (Rankingowy)", "Ty", "SI przedtem", "SI teraz"],
      shotRanks: ["Drewno 3", "Srebro 3 – Platyna 3", "Platyna 2", "Ekspert (Platyna 1)", "Mistrz (Diament 2)", "Legenda (Challenger)"],
      shotNote: "Mnożnik rozrzutu strzałów (mniej = celniej). „SI przedtem”: lewo-prawo / wysokość. Mecze online się nie zmieniają: obie drużyny prowadzą tam ludzie.",
      gkTitle: "Bramkarze: koniec z idealnym refleksem",
      gkSub: "Nowość w 2.9",
      gkText: [
        "Od poziomu 5 bramkarz SI reagował na twoje strzały natychmiast. Teraz ma mały czas reakcji, który maleje z poziomem, ale nigdy nie spada do zera.",
        "Przy strzale z bliska bramkarz czeka cały ten czas; przy strzale z daleka rusza w ostatniej przydatnej chwili plus połowa opóźnienia. W trybie Rankingowym twój bramkarz ma to samo opóźnienie, gdy strzela SI. Online obaj bramkarze mają 0,1\u00a0s.",
      ],
      gkHead: ["Poziom SI", "Przedtem", "Teraz"],
      gkLevels: ["5", "6", "7", "Ekspert (8)", "Mistrz (9)", "Legenda (10)"],
      gkNote: "Poziomy 1–4 bez zmian: 0,9 / 0,7 / 0,5 / 0,3 s.",
      perfect: "brak",
      otherTitle: "Również w tym patchu",
      others: [
        { title: "Rankingowy: SI płynnie podąża za twoim Elo", text: "Poziom SI to 1 + twoje Elo ÷ 200 (np. 650 Elo → poziom 4,25), zamiast skoku o stopień co 200 Elo. SI staje się trochę silniejsza po każdym zwycięstwie.", tag: "2.9" },
        { title: "Zwody: 60% dla wszystkich", text: "Wcześniej skuteczność zależała od poziomu: 99% dla ciebie i 1% dla SI na poziomie 1, 25% dla ciebie i 85% dla SI na Legendzie. Teraz 60% przeciw zawodnikowi z pola, dla wszystkich, solo i online. Bramkarza nie da się zwieść.", tag: "2.9.1" },
        { title: "Celność liczy się trochę bardziej", text: "W każdej drużynie każdy punkt Celności zmniejsza rozrzut strzałów o 2,6% zamiast 2,5%.", tag: "2.9" },
        { title: "I jeszcze", text: "Online losowy stadion. SI zatrzymuje piłkę na chwilę po przyjęciu na klatkę. Lepiej dozowane podania lobem za obronę. Liga: herby w tabeli i nowa drabinka play-offów.", tag: "2.9 – 2.9.1" },
      ],
      teamTitle: "Zmienione drużyny",
      teamSub: "Balans w 2.9 i 2.9.5",
      gorillaNote: "Defensywny mur zyskuje 4 punkty Celności i 4 Refleksu: około 9% mniejszy rozrzut strzałów i 3% większa szybkość.",
      tigerNote: "Tygrys zyskuje 10 punktów Refleksu: około 7% większa szybkość. Online od 11 grudnia, solo od wersji 2.9.5.",
      novTitle: "Balans drużyn",
    },
  },
);

function PatchDec({ lang, t, nov, title }: { lang: Lang; t: (typeof DEC)["fr"]; nov: Texts; title: string }) {
  const n = (v: number) => v.toLocaleString(INTL[lang], { minimumFractionDigits: v === 1 ? 1 : 2, maximumFractionDigits: 2 });
  return (
    <div className="space-y-8">
      <div>
        <span className="chip bg-gold-300/15 text-gold-300">{t.date}</span>
        <h2 className="title-game mt-2 text-3xl">{title}</h2>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.intro}</p>
        <p className="mt-2 max-w-3xl text-sm text-ink-muted">{t.online}</p>
      </div>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <div className="flex items-center gap-2">
            <Crosshair className="size-5 shrink-0 text-gold-300" aria-hidden />
            <h2 className="font-display text-xl text-gold-100">{t.shotTitle}</h2>
            <span className="chip bg-win/15 text-win">{t.shotSub}</span>
          </div>
          {t.shotText.map((x, i) => <p key={i} className="mt-2 text-sm text-ink-dim">{x}</p>)}
          <div className="mt-4 overflow-x-auto">
            <table className="data-table data-table-compact">
              <thead>
                <tr>
                  <th>{t.shotHead[0]}</th>
                  <th className="text-right">{t.shotHead[1]}</th>
                  <th className="text-right">{t.shotHead[2]}</th>
                  <th className="text-right">{t.shotHead[3]}</th>
                </tr>
              </thead>
              <tbody>
                {SHOT_ROWS.map((r, i) => (
                  <tr key={i}>
                    <td className="font-bold text-ink">{t.shotRanks[i]}</td>
                    <td className="tabular text-right">{n(r.you)}</td>
                    <td className="tabular text-right text-ink-muted">{n(r.aiX)} / {n(r.aiY)}</td>
                    <td className="tabular text-right font-bold text-gold-100">{n(r.you)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-ink-muted">{t.shotNote}</p>
        </div>

        <div className="card p-5">
          <div className="flex items-center gap-2">
            <Hand className="size-5 shrink-0 text-gold-300" aria-hidden />
            <h2 className="font-display text-xl text-gold-100">{t.gkTitle}</h2>
            <span className="chip bg-win/15 text-win">{t.gkSub}</span>
          </div>
          {t.gkText.map((x, i) => <p key={i} className="mt-2 text-sm text-ink-dim">{x}</p>)}
          <div className="mt-4 overflow-x-auto">
            <table className="data-table data-table-compact">
              <thead>
                <tr>
                  <th>{t.gkHead[0]}</th>
                  <th className="text-right">{t.gkHead[1]}</th>
                  <th className="text-right">{t.gkHead[2]}</th>
                </tr>
              </thead>
              <tbody>
                {GK_ROWS.map((r, i) => (
                  <tr key={i}>
                    <td className="font-bold text-ink">{t.gkLevels[i]}</td>
                    <td className="tabular text-right text-ink-muted">{r.before === 0 ? t.perfect : `${n(r.before)} s`}</td>
                    <td className="tabular text-right font-bold text-gold-100">{n(r.after)} s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-ink-muted">{t.gkNote}</p>
        </div>
      </section>

      <section>
        <SectionTitle sub={t.teamSub}>{t.teamTitle}</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <TeamCard p={{ ...DEC_GORILLA, role: nov.teams[6].role, note: t.gorillaNote }} t={nov} lang={lang} chip={{ label: nov.stronger, cls: "normal-case bg-win/15 text-win" }} />
          <TeamCard p={{ ...DEC_TIGER, role: nov.teams[13].role, note: t.tigerNote }} t={nov} lang={lang} chip={{ label: nov.stronger, cls: "normal-case bg-win/15 text-win" }} />
        </div>
      </section>

      <section>
        <SectionTitle>{t.otherTitle}</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {t.others.map(({ title: h, text, tag }, i) => {
            const Icon = DEC_ICONS[i];
            return (
              <div key={h} className="card flex gap-3 p-5">
                <Icon className="mt-1 size-5 shrink-0 text-gold-300" aria-hidden />
                <div>
                  <span className="chip bg-ink/10 text-ink-muted">{tag}</span>
                  <h3 className="mt-1 font-display text-lg text-gold-100">{h}</h3>
                  <p className="mt-1 text-sm text-ink-dim">{text}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}

export default async function Page() {
  const lang = await getLang();
  const t = T[lang];
  return (
    <div className="space-y-14">
      <PatchV35 lang={lang} />
      <div className="border-t border-white/10 pt-10">
        <PatchV34 lang={lang} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <PatchV33 lang={lang} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <PatchV32 lang={lang} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <PatchV31 lang={lang} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <PatchV3 lang={lang} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <PatchDec lang={lang} t={DEC[lang]} nov={t} title={t.title} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <PatchNow lang={lang} t={t} title={DEC[lang].novTitle} />
      </div>
      <div className="border-t border-white/10 pt-10">
        <OldPatch lang={lang} t={t} />
      </div>
    </div>
  );
}

function OldPatch({ lang, t }: { lang: Lang; t: Texts }) {
  return (
    <div className="space-y-8">
      <div>
        <span className="chip bg-ink/10 text-ink-muted">{t.oldChip}</span>
        <h2 className="title-game mt-2 text-3xl">{t.oldTitle}</h2>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.oldIntro}</p>
      </div>

      <section className="grid gap-4 md:grid-cols-3">
        {t.oldCards.map((c) => (
          <div key={c.title} className="card p-5">
            <h2 className="font-display text-xl text-gold-100">{c.title}</h2>
            <p className="mt-2 text-sm text-ink-dim">{c.text}</p>
          </div>
        ))}
      </section>

      <section>
        <SectionTitle sub={t.byTeamSub}>{t.byTeam}</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {PATCH_DATA.map((p) => (
            <TeamCard key={p.animal} p={patchOf(t, p.animal)} t={t} lang={lang} />
          ))}
        </div>
      </section>

      <section className="card p-5 text-sm text-ink-dim">
        <h2 className="font-display text-xl text-gold-100">{t.ruleTitle}</h2>
        <p className="mt-2">{t.rule}</p>
      </section>

      <section>
        <SectionTitle sub={t.oldSuperSub}>{t.superTitle}</SectionTitle>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.keptTitle}</h3>
            <p className="mt-2 text-sm text-ink-dim">{t.kept}</p>
          </div>
          <div className="card p-5">
            <h3 className="font-display text-xl text-gold-100">{t.reserveTitle}</h3>
            <p className="mt-2 text-sm text-ink-dim">{t.reserve}</p>
          </div>
        </div>

        <div className="card mt-4 p-5">
          <h3 className="font-display text-xl text-gold-100">{t.letterFor}</h3>
          <p className="mt-1 text-sm text-ink-dim">{t.letters}</p>
          <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {t.oldSources.map(({ title, note }, i) => {
              const Icon = OLD_SOURCE_ICONS[i];
              return (
                <li key={title} className="flex gap-3 rounded-lg bg-black/20 p-3">
                  <Icon className="mt-0.5 size-5 shrink-0 text-gold-300" aria-hidden />
                  <div className="min-w-0">
                    <p className="font-bold text-ink">
                      {title}
                      {OLD_SOURCE_NEW[i] && <span className="chip ml-2 bg-win/15 text-win">{t.isNew}</span>}
                    </p>
                    <p className="mt-0.5 text-sm text-ink-dim">{note}</p>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      </section>
    </div>
  );
}

function TeamCard({ p, t, lang, chip, record }: { p: TeamPatch; t: Texts; lang: Lang; chip?: { label: string; cls: string; title?: string }; record?: [number, number, number] }) {
  const tm = team(p.animal);
  const gap = 10 - value(p.before, p.size);
  const balance =
    gap <= -3
      ? { label: t.balance.weaker, cls: "bg-loss/15 text-loss", Icon: ArrowDown }
      : gap >= 3
        ? { label: t.balance.stronger, cls: "bg-win/15 text-win", Icon: ArrowUp }
        : { label: t.balance.adjusted, cls: "bg-draw/15 text-draw", Icon: Equal };

  return (
    <article className="card flex flex-col p-4" style={{ borderTopColor: tm.color, borderTopWidth: 3 }}>
      <div className="flex items-center gap-3">
        <TeamLogo animal={p.animal} size={44} />
        <div className="min-w-0 flex-1">
          <h3 className="truncate font-display text-lg leading-tight text-ink">{tm.name}</h3>
          <p className="text-xs font-bold text-ink-muted">{p.role}</p>
        </div>
        {chip ? (
          <span className={`chip ${chip.cls}`} title={chip.title}>
            {chip.label}
          </span>
        ) : (
          <span className={`chip ${balance.cls}`} title={t.gapTip(`${gap > 0 ? "+" : ""}${gap}`)}>
            <balance.Icon className="size-3" aria-hidden />
            {balance.label}
          </span>
        )}
      </div>

      <div className="mt-4 space-y-2.5">
        {t.stats.map((s, i) => {
          const before = p.before[i];
          const a = p.after[i];
          const d = a - before;
          return (
            <div key={s.label}>
              <div className="flex items-baseline justify-between text-sm">
                <span className="font-bold text-ink-dim">
                  {s.label} <span className="text-xs font-normal text-ink-muted">· {s.hint}</span>
                </span>
                <span className="tabular">
                  <span className="text-ink-muted">{before} → </span>
                  <span className="font-extrabold text-ink">{a}</span>
                  <span className={`ml-1.5 inline-block w-8 text-right text-xs font-extrabold ${d > 0 ? "text-win" : d < 0 ? "text-loss" : "text-ink-muted"}`}>
                    {d > 0 ? `+${d}` : d < 0 ? `${d}` : "="}
                  </span>
                </span>
              </div>
              <div className="relative mt-1 h-2 overflow-hidden rounded-full bg-black/35">
                <div className="absolute inset-y-0 left-0 rounded-full bg-ink/15" style={{ width: barPct(before) }} />
                <div
                  className={`absolute inset-y-0 left-0 rounded-full ${d > 0 ? "bg-win" : d < 0 ? "bg-loss" : "bg-gold-300"}`}
                  style={{ width: barPct(a), opacity: 0.85 }}
                />
                {/* repère 100 */}
                <div className="absolute inset-y-0 w-px bg-white/40" style={{ left: barPct(100) }} />
              </div>
            </div>
          );
        })}
      </div>

      <p className="mt-4 flex-1 text-sm text-ink-dim">{p.note}</p>

      {record && <RecordBar record={record} t={t} />}

      <div className="mt-3 flex items-center gap-1.5 text-xs text-ink-muted">
        <Maximize2 className="size-3.5" aria-hidden />
        <span>
          Hitbox <span className="font-bold text-ink-dim tabular">{decimal(lang, p.width)}</span>
          {p.size !== 0 && (
            <span className="tabular"> · {t.sizeBonus} {p.size > 0 ? `+${p.size}` : p.size}</span>
          )}
        </span>
      </div>
    </article>
  );
}

/** Bilan d'une série : victoires, nuls, défaites, en barre et en %. */
function RecordBar({ record, t }: { record: [number, number, number]; t: Texts }) {
  const n = record[0] + record[1] + record[2];
  const parts = [
    { label: t.record[0], v: record[0], cls: "bg-win", text: "text-win" },
    { label: t.record[1], v: record[1], cls: "bg-draw", text: "text-draw" },
    { label: t.record[2], v: record[2], cls: "bg-loss", text: "text-loss" },
  ];
  return (
    <div className="mt-3" title={t.recordTip(record, n)}>
      <div className="flex h-1.5 gap-0.5 overflow-hidden rounded-full">
        {parts.map((x) => <span key={x.label} className={x.cls} style={{ width: `${(100 * x.v) / n}%` }} />)}
      </div>
      <div className="mt-1 flex justify-between text-xs font-bold tabular">
        {parts.map((x) => (
          <span key={x.label} className={x.text}>{Math.round((100 * x.v) / n)} % {x.label}</span>
        ))}
      </div>
    </div>
  );
}
