// Patch de la version 3.0 (14 décembre 2026), en tête de la page /patch.
// Chiffres : mods/data/Data/team_stats.scr (Team, Keeper, KeeperNotice, KeeperDistance, KeeperDive), supers.scr
// (FillTime, *PerLetter, SuperKind, SuperBias), difficulty.scr (*_max), notes/online-cup.md, notes/tactics.md.
import { Crosshair, Hand, Shield, Sparkles, TrendingUp, Trophy, Users, Zap } from "lucide-react";
import { SectionTitle, TeamLogo } from "@/components/ui";
import { KEEPER_STATS, KEEPER_STAT_LABEL, TEAM_STATS, TEAM_STAT_LABELS, team } from "@/lib/game";
import { dict, INTL, type Lang } from "@/lib/i18n";

type Stats = [number, number, number];

/** KeeperNotice(0.1, 3) : retard du gardien × max(0,1 ; 1 + (90 − Gardien) × 3 %). */
const noticeMul = (g: number) => Math.max(0.1, 1 + ((90 - g) * 3) / 100);
/** KeeperDive(1), plafonné à 1 : plongeon et saut raccourcis sous 90. */
const diveMul = (g: number) => Math.max(0.5, Math.min(1, 1 + (g - 90) / 100));
/** Retard de base d'un gardien en ligne (KeeperNotice t, online.scr). */
const BASE_DELAY = 0.1;

/** Largeur / hauteur du modèle de chaque gardien (codées dans le jeu, AI*.java). */
const SIZE: Record<number, [number, number]> = {
  0: [59.5, 100], 1: [101, 85], 2: [60, 76], 3: [100, 105], 4: [55, 83.6], 5: [90, 147], 6: [110, 72.5], 7: [62, 88],
  8: [60, 74], 9: [48, 84], 10: [51, 77.4], 11: [45, 57], 12: [59.5, 100], 13: [60, 74], 14: [52, 66], 15: [108, 92],
};
/** Aide retirée en 3.0 : un gardien comptait comme s'il faisait au moins 90 de large et 95 de haut. */
const OLD_MIN_WIDTH = 90;
const OLD_MIN_HEIGHT = 95;

/** Équipes retouchées : stats de la 2.10 → 3.0 (Force, Précision, Réflexe). */
const CHANGED: { animal: number; before: Stats }[] = [
  { animal: 11, before: [84, 106, 97] },
  { animal: 3, before: [100, 84, 83] },
  { animal: 1, before: [105, 85, 82] },
  { animal: 6, before: [95, 89, 89] },
  { animal: 12, before: [105, 89, 90] },
  { animal: 2, before: [80, 90, 100] },
];

/** Jauge SUPER : avant (2.10) / maintenant. */
const SUPER_ROWS = [
  { before: 10, after: 8, unit: true },
  { before: 8, after: 6 },
  { before: 15, after: 12 },
  { before: 8, after: 6 },
];

/** Classé au-delà de Légende : Elo du joueur → niveau de l'IA. */
const OVER_ROWS = [
  { elo: "1800", level: 10 },
  { elo: "1900", level: 10.5 },
  { elo: "2000", level: 11 },
  { elo: "2200", level: 12 },
  { elo: "2400+", level: 13 },
];

const NEW_TEAMS = [14, 15];

const V3 = dict(
  {
    metaDesc:
      "Pet Soccer Online 3.0 : deux nouvelles équipes (Pingouin et Éléphant), une stat Gardien pour chaque équipe, des tournois en ligne à 16 joueurs, une IA classée qui monte jusqu'à 2400 Elo, un marquage refait et plus de supers.",
    date: "14 décembre 2026 · version 3.0",
    title: "Pet Soccer Online 3.0",
    intro:
      "La plus grosse mise à jour du mod. Deux nouvelles équipes, les gardiens entièrement repensés, des tournois en ligne, une IA qui continue de monter au-dessus de Légende et des matchs plus animés grâce aux supers.",
    online:
      "La mise à jour se fait toute seule au prochain lancement par le raccourci « Pet Soccer (mod) ». En ligne, la 3.0 ne joue pas avec les versions 2.x : tout le monde doit être à jour.",
    summary: [
      { title: "2 nouvelles équipes", text: "Pingu Saint-Germain et Juvelephantus" },
      { title: "Stat Gardien", text: "Une 4e barre pour chaque équipe" },
      { title: "Tournois en ligne", text: "16 joueurs, poules puis tableau" },
      { title: "IA jusqu'à 2400 Elo", text: "Plus de plafond à Légende" },
    ],
    newTitle: "Deux nouvelles équipes",
    newSub: "Les équipes 15 et 16, avec leurs propres modèles 3D, maillots, logos et joueurs.",
    newTeams: {
      14: {
        role: "Petit et vif, gardien très réactif mais minuscule",
        info: "Petits mais glissants, les pingouins de Saint-Germain filent sur la pelouse comme sur la banquise. Leur gardien a des réflexes d'acier.",
      },
      15: {
        role: "Le plus fort, lent, gardien énorme mais lent à réagir",
        info: "Énormes et inarrêtables, les éléphants de Juvelephantus écrasent tout sur leur passage. Seul leur gardien met du temps à réagir.",
      },
    } as Record<number, { role: string; info: string }>,
    players: "Joueurs",
    keeperTitle: "Gardiens : la taille ne fait plus tout",
    keeperSub: "Nouvelle stat Gardien",
    keeperText: [
      "Jusqu'ici, un gros gardien arrêtait beaucoup plus de tirs qu'un petit, juste grâce à sa taille. La 2.x aidait les petits en les faisant compter comme s'ils mesuraient au moins 90 de large et 95 de haut, mais on voyait parfois le ballon arrêté sans être touché.",
      "Cette aide est retirée : chaque gardien a sa vraie taille. En échange, chaque équipe a une 4e stat, Gardien (90 = neutre). Elle règle le temps de réaction du gardien sur un tir : 3 % plus vif par point au-dessus de 90, 3 % plus lent par point en dessous. Sous 90, le plongeon et le saut sont aussi plus courts (1 % par point).",
      "Sur un tir de loin, le retard compte moins : entier jusqu'à 400 unités de course du ballon, puis de moins en moins, jusqu'à la moitié à partir de 1500.",
    ],
    keeperHead: ["Équipe", "Gardien", "Taille (l × h)", "Réaction en ligne", "Plongeon"],
    keeperNote:
      "Réaction : retard du gardien en ligne (0,1 s pour un gardien à 90) sur un tir de près. Contre l'IA, le retard de base dépend de son niveau, multiplié de la même façon. Taille en italique : agrandie par l'ancienne aide.",
    faster: "plus vif",
    slower: "plus lent",
    full: "normal",
    teamTitle: "Équipes retouchées",
    teamSub: "Après plusieurs séries de matchs IA contre IA avec les nouveaux gardiens.",
    teamNotes: {
      11: "Sans l'aide de taille, son tout petit gardien souffrait : +6 de Force pour frapper plus fort et plus loin, et le gardien le plus réactif du jeu (125), pour compenser un peu sa taille.",
      3: "+6 de Précision. Son gardien large réagit un peu plus tard (78).",
      1: "+4 de Précision. Gardien à 85.",
      6: "+3 de Précision. Gardien à 85 : le mur défensif reste un mur.",
      12: "+3 de Précision. Gardien à 88.",
      2: "Le Poulet allait trop vite : −3 de Réflexe, et un gardien à 97.",
    } as Record<number, string>,
    keeperChip: "Gardien",
    cupTitle: "Tournois en ligne",
    cupSub: "Nouveau : 16 joueurs, une soirée",
    cupText: [
      "Crée un tournoi, donne son code à tes amis (ou laisse-le ouvert) : il démarre quand les 16 places sont prises. Que des humains, pas d'IA.",
      "4 poules de 4 (3 matchs chacun), puis les deux premiers de chaque poule en quarts, demies et finale, au but en or. Tu choisis ton équipe avant chaque match.",
      "Chaque match est une partie classée : ton Elo bouge. Le créateur choisit le délai par tour (10 à 45 minutes, ou aucun) ; un match pas joué à temps est perdu 3-0 par celui qui n'est pas venu.",
    ],
    cupWhere: "En ligne > plus > tournoi",
    rankedTitle: "Classé : l'IA continue au-dessus de Légende",
    rankedSub: "Nouveau dans la 3.0",
    rankedText:
      "Au-dessus de 1800 Elo, l'IA restait bloquée à Légende : peu de points à gagner et des points perdus à chaque nul. Maintenant elle continue de se renforcer avec toi (pressing, passes, placement, marquage), un peu à chaque match, jusqu'à 2400 Elo. Son Elo reste égal au tien : une victoire rapporte environ +16 et un nul ne coûte plus rien.",
    rankedHead: ["Ton Elo", "Niveau de l'IA"],
    rankedNote: "Au-delà de 2400, l'IA ne monte plus. Les gardiens et les feintes restent ceux de Légende, les mêmes pour les deux équipes.",
    otherTitle: "Aussi dans la 3.0",
    markTitle: "IA : marquage refait",
    markText:
      "Les défenseurs de l'IA se répartissent maintenant les attaquants tous ensemble, chacun dans sa zone. Avant, un ailier pouvait rentrer marquer un deuxième attaquant et laisser tout son côté vide.",
    superTitle: "Plus de supers, tirés selon le score",
    superText:
      "La jauge SUPER se remplit plus vite. Et le super tiré dépend du score : l'équipe menée tire plus souvent ses supers pour marquer (tir, feinte, ballon fou, tir double), celle qui mène ses supers défensifs (mur, gel, aimant) : ×1,5 par but d'écart, ×2 au plus.",
    superHead: ["Une lettre (5 lettres = 1 super)", "Avant", "3.0"],
    superRows: ["secondes de possession", "tirs cadrés", "ballons récupérés", "arrêts du gardien"],
    siteTitle: "Site et Discord",
    siteText:
      "Les nouvelles équipes sont partout : classement, méta, fiches des équipes et bot Discord. Les matchs perdus par forfait ne comptent plus dans la méta ni dans les stats par équipe.",
  },
  {
    en: {
      metaDesc:
        "Pet Soccer Online 3.0: two new teams (Penguin and Elephant), a Keeper stat for every team, 16-player online tournaments, ranked AI that keeps rising up to 2400 Elo, reworked marking and more supers.",
      date: "14 December 2026 · version 3.0",
      title: "Pet Soccer Online 3.0",
      intro:
        "The mod's biggest update. Two new teams, completely rethought keepers, online tournaments, an AI that keeps getting stronger above Legend, and livelier matches thanks to supers.",
      online:
        "The update installs itself the next time you launch with the \"Pet Soccer (mod)\" shortcut. Online, 3.0 doesn't play with 2.x versions: everyone must be up to date.",
      summary: [
        { title: "2 new teams", text: "Pingu Saint-Germain and Juvelephantus" },
        { title: "Keeper stat", text: "A 4th bar for every team" },
        { title: "Online tournaments", text: "16 players, groups then knockout" },
        { title: "AI up to 2400 Elo", text: "No more cap at Legend" },
      ],
      newTitle: "Two new teams",
      newSub: "Teams 15 and 16, with their own 3D models, kits, logos and players.",
      newTeams: {
        14: {
          role: "Small and quick, very sharp but tiny keeper",
          info: "Small but slippery, the Saint-Germain penguins glide across the pitch like on an ice floe. Their keeper has lightning reflexes.",
        },
        15: {
          role: "Strongest, slow, huge but slow-reacting keeper",
          info: "Huge and unstoppable, the Juvelephantus elephants flatten everything in their path. Only their keeper is slow to react.",
        },
      },
      players: "Players",
      keeperTitle: "Keepers: size isn't everything any more",
      keeperSub: "New Keeper stat",
      keeperText: [
        "Until now, a big keeper saved far more shots than a small one, just because of his size. 2.x helped small keepers by counting them as at least 90 wide and 95 tall, but sometimes the ball was stopped without being touched.",
        "That help is gone: every keeper has his real size. In exchange, every team has a 4th stat, Keeper (90 = neutral). It sets the keeper's reaction time on a shot: 3% faster per point above 90, 3% slower per point below. Below 90, the dive and jump are also shorter (1% per point).",
        "On a long shot, the delay matters less: full up to 400 units of ball travel, then less and less, down to half from 1500.",
      ],
      keeperHead: ["Team", "Keeper", "Size (w × h)", "Online reaction", "Dive"],
      keeperNote:
        "Reaction: the keeper's delay online (0.1 s for a keeper at 90) on a close-range shot. Against the AI, the base delay depends on its level, multiplied the same way. Size in italics: enlarged by the old help.",
      faster: "faster",
      slower: "slower",
      full: "normal",
      teamTitle: "Team changes",
      teamSub: "After several AI vs AI series with the new keepers.",
      teamNotes: {
        11: "Without the size help, its tiny keeper suffered: +6 Power to shoot harder and further, and the sharpest keeper reflexes in the game (125), to make up a little for his size.",
        3: "+6 Accuracy. Its wide keeper reacts a little later (78).",
        1: "+4 Accuracy. Keeper at 85.",
        6: "+3 Accuracy. Keeper at 85: the defensive wall is still a wall.",
        12: "+3 Accuracy. Keeper at 88.",
        2: "The Chicken was too fast: −3 Reflex, and a keeper at 97.",
      },
      keeperChip: "Keeper",
      cupTitle: "Online tournaments",
      cupSub: "New: 16 players, one evening",
      cupText: [
        "Create a tournament, give its code to your friends (or leave it open): it starts when all 16 places are taken. Humans only, no AI.",
        "4 groups of 4 (3 matches each), then the top two of each group in quarters, semis and final, with golden goal. You pick your team before every match.",
        "Every match is a ranked game: your Elo moves. The creator picks the time per round (10 to 45 minutes, or none); a match not played in time is lost 3-0 by whoever didn't show up.",
      ],
      cupWhere: "Online > more > tournament",
      rankedTitle: "Ranked: the AI keeps going above Legend",
      rankedSub: "New in 3.0",
      rankedText:
        "Above 1800 Elo, the AI stayed stuck at Legend: few points to win and points lost on every draw. Now it keeps getting stronger with you (pressing, passing, positioning, marking), a little every match, up to 2400 Elo. Its Elo stays equal to yours: a win gives about +16 and a draw costs nothing any more.",
      rankedHead: ["Your Elo", "AI level"],
      rankedNote: "Above 2400, the AI stops rising. Keepers and feints stay at Legend, the same for both teams.",
      otherTitle: "Also in 3.0",
      markTitle: "AI: reworked marking",
      markText:
        "The AI defenders now share out the attackers all together, each in his own zone. Before, a winger could cut inside to mark a second striker and leave his whole flank empty.",
      superTitle: "More supers, picked by the score",
      superText:
        "The SUPER gauge fills faster. And the super you get depends on the score: the trailing team more often gets supers to score (shot, feint, crazy ball, double shot), the leading team defensive supers (wall, freeze, magnet): ×1.5 per goal of difference, ×2 at most.",
      superHead: ["One letter (5 letters = 1 super)", "Before", "3.0"],
      superRows: ["seconds of possession", "shots on target", "balls won back", "keeper saves"],
      siteTitle: "Site and Discord",
      siteText:
        "The new teams are everywhere: ladder, meta, team pages and Discord bot. Matches lost by forfeit no longer count in the meta or in per-team stats.",
    },
    pl: {
      metaDesc:
        "Pet Soccer Online 3.0: dwie nowe drużyny (Pingwin i Słoń), statystyka Bramkarz dla każdej drużyny, turnieje online dla 16 graczy, SI rankingowa rosnąca aż do 2400 Elo, nowe krycie i więcej superów.",
      date: "14 grudnia 2026 · wersja 3.0",
      title: "Pet Soccer Online 3.0",
      intro:
        "Największa aktualizacja moda. Dwie nowe drużyny, całkowicie przemyślani na nowo bramkarze, turnieje online, SI, która rośnie dalej powyżej Legendy, i żywsze mecze dzięki superom.",
      online:
        "Aktualizacja instaluje się sama przy następnym uruchomieniu skrótem „Pet Soccer (mod)”. Online wersja 3.0 nie gra z wersjami 2.x: wszyscy muszą mieć aktualizację.",
      summary: [
        { title: "2 nowe drużyny", text: "Pingu Saint-Germain i Juvelephantus" },
        { title: "Statystyka Bramkarz", text: "4. pasek dla każdej drużyny" },
        { title: "Turnieje online", text: "16 graczy, grupy i drabinka" },
        { title: "SI do 2400 Elo", text: "Koniec z limitem na Legendzie" },
      ],
      newTitle: "Dwie nowe drużyny",
      newSub: "Drużyny 15 i 16, z własnymi modelami 3D, strojami, herbami i zawodnikami.",
      newTeams: {
        14: {
          role: "Mały i szybki, bramkarz bardzo czujny, ale malutki",
          info: "Mali, ale śliscy: pingwiny z Saint-Germain suną po murawie jak po krze. Ich bramkarz ma błyskawiczny refleks.",
        },
        15: {
          role: "Najsilniejszy, wolny, bramkarz ogromny, ale reaguje późno",
          info: "Ogromne i nie do zatrzymania: słonie z Juvelephantus miażdżą wszystko na swojej drodze. Tylko ich bramkarz reaguje z opóźnieniem.",
        },
      },
      players: "Zawodnicy",
      keeperTitle: "Bramkarze: rozmiar to już nie wszystko",
      keeperSub: "Nowa statystyka Bramkarz",
      keeperText: [
        "Do tej pory duży bramkarz bronił dużo więcej strzałów niż mały, tylko dzięki swojemu rozmiarowi. Wersje 2.x pomagały małym, licząc ich tak, jakby mieli co najmniej 90 szerokości i 95 wysokości, ale czasem piłka zatrzymywała się bez dotknięcia.",
        "Ta pomoc znika: każdy bramkarz ma swój prawdziwy rozmiar. W zamian każda drużyna ma 4. statystykę, Bramkarz (90 = neutralnie). Ustala czas reakcji bramkarza na strzał: 3% szybciej za każdy punkt powyżej 90, 3% wolniej za każdy punkt poniżej. Poniżej 90 parada i skok są też krótsze (1% za punkt).",
        "Przy strzale z daleka opóźnienie liczy się mniej: w całości do 400 jednostek lotu piłki, potem coraz mniej, aż do połowy od 1500.",
      ],
      keeperHead: ["Drużyna", "Bramkarz", "Rozmiar (szer. × wys.)", "Reakcja online", "Parada"],
      keeperNote:
        "Reakcja: opóźnienie bramkarza online (0,1 s dla bramkarza 90) przy strzale z bliska. Przeciw SI bazowe opóźnienie zależy od jej poziomu, mnożone tak samo. Rozmiar kursywą: powiększony przez dawną pomoc.",
      faster: "szybciej",
      slower: "wolniej",
      full: "normalna",
      teamTitle: "Zmienione drużyny",
      teamSub: "Po kilku seriach meczów SI kontra SI z nowymi bramkarzami.",
      teamNotes: {
        11: "Bez pomocy rozmiaru jego malutki bramkarz cierpiał: +6 Siły, by strzelać mocniej i dalej, i najszybszy refleks bramkarza w grze (125), by trochę nadrobić rozmiar.",
        3: "+6 Precyzji. Jego szeroki bramkarz reaguje trochę później (78).",
        1: "+4 Precyzji. Bramkarz 85.",
        6: "+3 Precyzji. Bramkarz 85: defensywny mur dalej jest murem.",
        12: "+3 Precyzji. Bramkarz 88.",
        2: "Kurczak był za szybki: −3 Refleksu i bramkarz 97.",
      },
      keeperChip: "Bramkarz",
      cupTitle: "Turnieje online",
      cupSub: "Nowość: 16 graczy, jeden wieczór",
      cupText: [
        "Utwórz turniej, daj kod znajomym (albo zostaw go otwartym): startuje, gdy zajęte są wszystkie 16 miejsc. Tylko ludzie, bez SI.",
        "4 grupy po 4 (3 mecze każdy), potem dwóch najlepszych z każdej grupy w ćwierćfinałach, półfinałach i finale, ze złotym golem. Drużynę wybierasz przed każdym meczem.",
        "Każdy mecz jest rankingowy: twoje Elo się zmienia. Twórca wybiera czas na rundę (od 10 do 45 minut albo bez limitu); mecz nierozegrany na czas przegrywa 3-0 ten, kto się nie pojawił.",
      ],
      cupWhere: "Online > więcej > turniej",
      rankedTitle: "Rankingowy: SI rośnie dalej powyżej Legendy",
      rankedSub: "Nowość w 3.0",
      rankedText:
        "Powyżej 1800 Elo SI zatrzymywała się na Legendzie: mało punktów do zdobycia i punkty tracone przy każdym remisie. Teraz rośnie dalej razem z tobą (pressing, podania, ustawienie, krycie), trochę po każdym meczu, aż do 2400 Elo. Jej Elo jest równe twojemu: wygrana daje około +16, a remis nic już nie kosztuje.",
      rankedHead: ["Twoje Elo", "Poziom SI"],
      rankedNote: "Powyżej 2400 SI już nie rośnie. Bramkarze i zwody zostają na poziomie Legendy, takie same dla obu drużyn.",
      otherTitle: "Również w 3.0",
      markTitle: "SI: nowe krycie",
      markText:
        "Obrońcy SI dzielą się teraz napastnikami wszyscy razem, każdy w swojej strefie. Wcześniej skrzydłowy mógł zejść do środka, by kryć drugiego napastnika, i zostawić całą flankę pustą.",
      superTitle: "Więcej superów, losowanych według wyniku",
      superText:
        "Pasek SUPER napełnia się szybciej. A wylosowany super zależy od wyniku: przegrywająca drużyna częściej dostaje supery do strzelania (strzał, zwód, szalona piłka, podwójny strzał), prowadząca supery obronne (mur, zamrożenie, magnes): ×1,5 za każdą bramkę różnicy, najwyżej ×2.",
      superHead: ["Jedna litera (5 liter = 1 super)", "Przedtem", "3.0"],
      superRows: ["sekundy posiadania piłki", "celnych strzałów", "odebranych piłek", "obron bramkarza"],
      siteTitle: "Strona i Discord",
      siteText:
        "Nowe drużyny są wszędzie: ranking, meta, strony drużyn i bot Discord. Mecze przegrane walkowerem nie liczą się już do mety ani do statystyk drużyn.",
    },
  },
);

export const V3_META_DESC: Record<Lang, string> = { fr: V3.fr.metaDesc, en: V3.en.metaDesc, pl: V3.pl.metaDesc };

const SUMMARY_ICONS = [Sparkles, Hand, Trophy, TrendingUp];
const BAR_MIN = 70;
const BAR_MAX = 130;
const barPct = (v: number) => `${((Math.min(BAR_MAX, Math.max(BAR_MIN, v)) - BAR_MIN) / (BAR_MAX - BAR_MIN)) * 100}%`;

/** Une barre de stat : valeur avant (grise) et après, repère à 90 (neutre). */
function StatBar({ label, before, after }: { label: string; before?: number; after: number }) {
  const d = before === undefined ? 0 : after - before;
  return (
    <div>
      <div className="flex items-baseline justify-between text-sm">
        <span className="font-bold text-ink-dim">{label}</span>
        <span className="tabular">
          {before !== undefined && before !== after && <span className="text-ink-muted">{before} → </span>}
          <span className="font-extrabold text-ink">{after}</span>
          {before !== undefined && (
            <span className={`ml-1.5 inline-block w-8 text-right text-xs font-extrabold ${d > 0 ? "text-win" : d < 0 ? "text-loss" : "text-ink-muted"}`}>
              {d > 0 ? `+${d}` : d < 0 ? `${d}` : "="}
            </span>
          )}
        </span>
      </div>
      <div className="relative mt-1 h-2 overflow-hidden rounded-full bg-black/35">
        {before !== undefined && <div className="absolute inset-y-0 left-0 rounded-full bg-ink/15" style={{ width: barPct(before) }} />}
        <div
          className={`absolute inset-y-0 left-0 rounded-full ${d > 0 ? "bg-win" : d < 0 ? "bg-loss" : "bg-gold-300"}`}
          style={{ width: barPct(after), opacity: 0.85 }}
        />
        <div className="absolute inset-y-0 w-px bg-white/40" style={{ left: barPct(90) }} />
      </div>
    </div>
  );
}

export function PatchV3({ lang }: { lang: Lang }) {
  const t = V3[lang];
  const labels = TEAM_STAT_LABELS[lang];
  const kLabel = KEEPER_STAT_LABEL[lang];
  const dec = (v: number, d = 2) => v.toLocaleString(INTL[lang], { minimumFractionDigits: 0, maximumFractionDigits: d });
  const keepers = Object.keys(KEEPER_STATS)
    .map(Number)
    .sort((a, b) => KEEPER_STATS[b] - KEEPER_STATS[a]);

  return (
    <div className="space-y-10">
      <div>
        <span className="chip bg-gold-300/15 text-gold-300">{t.date}</span>
        <h1 className="title-game mt-2 text-4xl sm:text-5xl">{t.title}</h1>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.intro}</p>
        <p className="mt-2 max-w-3xl text-sm text-ink-muted">{t.online}</p>
      </div>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {t.summary.map(({ title, text }, i) => {
          const Icon = SUMMARY_ICONS[i];
          return (
            <div key={title} className="card flex items-center gap-3 p-4">
              <Icon className="size-7 shrink-0 text-gold-300" aria-hidden />
              <div>
                <h2 className="font-display text-lg leading-tight text-gold-100">{title}</h2>
                <p className="text-sm text-ink-dim">{text}</p>
              </div>
            </div>
          );
        })}
      </section>

      <section>
        <SectionTitle sub={t.newSub}>{t.newTitle}</SectionTitle>
        <div className="grid gap-4 lg:grid-cols-2">
          {NEW_TEAMS.map((a) => {
            const tm = team(a);
            const s = TEAM_STATS[a];
            const nt = t.newTeams[a];
            return (
              <article key={a} className="card flex flex-col p-5" style={{ borderTopColor: tm.color, borderTopWidth: 3 }}>
                <div className="flex items-center gap-4">
                  <TeamLogo animal={a} size={72} />
                  <div className="min-w-0 flex-1">
                    <span className="chip bg-win/15 text-win">NEW</span>
                    <h3 className="mt-1 truncate font-display text-2xl leading-tight text-ink">{tm.name}</h3>
                    <p className="text-sm font-bold text-ink-muted">{nt.role}</p>
                  </div>
                </div>
                <p className="mt-3 text-sm text-ink-dim">{nt.info}</p>
                <div className="mt-4 space-y-2.5">
                  {labels.map((l, i) => <StatBar key={l} label={l} after={s[i]} />)}
                  <StatBar label={kLabel} after={KEEPER_STATS[a]} />
                </div>
                <p className="mt-4 text-xs text-ink-muted">
                  {lang === "fr" ? "Taille" : lang === "en" ? "Size" : "Rozmiar"} {dec(SIZE[a][0])} × {dec(SIZE[a][1])}
                </p>
              </article>
            );
          })}
        </div>
      </section>

      <section className="card p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Hand className="size-5 shrink-0 text-gold-300" aria-hidden />
          <h2 className="font-display text-xl text-gold-100">{t.keeperTitle}</h2>
          <span className="chip bg-win/15 text-win">{t.keeperSub}</span>
        </div>
        {t.keeperText.map((x, i) => <p key={i} className="mt-2 max-w-4xl text-sm text-ink-dim">{x}</p>)}
        <div className="mt-4 overflow-x-auto">
          <table className="data-table data-table-compact">
            <thead>
              <tr>
                {t.keeperHead.map((h, i) => <th key={h} className={i === 0 ? "" : "text-right"}>{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {keepers.map((a) => {
                const g = KEEPER_STATS[a];
                const m = noticeMul(g);
                const dv = diveMul(g);
                const [w, h] = SIZE[a];
                const pct = Math.round(Math.abs(1 - m) * 100);
                return (
                  <tr key={a}>
                    <td>
                      <span className="flex items-center gap-2">
                        <TeamLogo animal={a} size={22} />
                        <span className="font-bold text-ink">{team(a).name}</span>
                      </span>
                    </td>
                    <td className={`tabular text-right font-extrabold ${g > 90 ? "text-win" : g < 90 ? "text-loss" : "text-ink"}`}>{g}</td>
                    <td className="tabular text-right text-ink-dim">
                      <span className={w < OLD_MIN_WIDTH ? "italic" : ""}>{dec(w)}</span> ×{" "}
                      <span className={h < OLD_MIN_HEIGHT ? "italic" : ""}>{dec(h)}</span>
                    </td>
                    <td className="tabular text-right">
                      <span className="font-bold text-gold-100">{dec(BASE_DELAY * m, 3)} s</span>
                      {pct > 0 && <span className={`ml-1.5 text-xs ${m < 1 ? "text-win" : "text-loss"}`}>{pct} % {m < 1 ? t.faster : t.slower}</span>}
                    </td>
                    <td className={`tabular text-right ${dv < 1 ? "text-loss" : "text-ink-muted"}`}>{dv < 1 ? `−${Math.round((1 - dv) * 100)} %` : t.full}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-ink-muted">{t.keeperNote}</p>
      </section>

      <section>
        <SectionTitle sub={t.teamSub}>{t.teamTitle}</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {CHANGED.map(({ animal: a, before }) => {
            const tm = team(a);
            const s = TEAM_STATS[a];
            return (
              <article key={a} className="card flex flex-col p-4" style={{ borderTopColor: tm.color, borderTopWidth: 3 }}>
                <div className="flex items-center gap-3">
                  <TeamLogo animal={a} size={44} />
                  <h3 className="min-w-0 flex-1 truncate font-display text-lg leading-tight text-ink">{tm.name}</h3>
                  <span className="chip bg-ink/10 text-ink-dim" title={kLabel}>
                    {t.keeperChip} {KEEPER_STATS[a]}
                  </span>
                </div>
                <div className="mt-4 space-y-2.5">
                  {labels.map((l, i) => <StatBar key={l} label={l} before={before[i]} after={s[i]} />)}
                </div>
                <p className="mt-4 flex-1 text-sm text-ink-dim">{t.teamNotes[a]}</p>
              </article>
            );
          })}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <div className="flex flex-wrap items-center gap-2">
            <Trophy className="size-5 shrink-0 text-gold-300" aria-hidden />
            <h2 className="font-display text-xl text-gold-100">{t.cupTitle}</h2>
            <span className="chip bg-win/15 text-win">{t.cupSub}</span>
          </div>
          {t.cupText.map((x, i) => <p key={i} className="mt-2 text-sm text-ink-dim">{x}</p>)}
          <p className="mt-3 flex items-center gap-2 text-sm font-bold text-ink">
            <Users className="size-4 text-gold-300" aria-hidden />
            {t.cupWhere}
          </p>
        </div>

        <div className="card p-5">
          <div className="flex flex-wrap items-center gap-2">
            <TrendingUp className="size-5 shrink-0 text-gold-300" aria-hidden />
            <h2 className="font-display text-xl text-gold-100">{t.rankedTitle}</h2>
            <span className="chip bg-win/15 text-win">{t.rankedSub}</span>
          </div>
          <p className="mt-2 text-sm text-ink-dim">{t.rankedText}</p>
          <div className="mt-4 overflow-x-auto">
            <table className="data-table data-table-compact">
              <thead>
                <tr>
                  <th>{t.rankedHead[0]}</th>
                  <th className="text-right">{t.rankedHead[1]}</th>
                </tr>
              </thead>
              <tbody>
                {OVER_ROWS.map((r) => (
                  <tr key={r.elo}>
                    <td className="tabular font-bold text-ink">{r.elo}</td>
                    <td className="tabular text-right font-bold text-gold-100">{dec(r.level, 1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-ink-muted">{t.rankedNote}</p>
        </div>
      </section>

      <section>
        <SectionTitle>{t.otherTitle}</SectionTitle>
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="card flex gap-3 p-5">
            <Shield className="mt-1 size-5 shrink-0 text-gold-300" aria-hidden />
            <div>
              <h3 className="font-display text-lg text-gold-100">{t.markTitle}</h3>
              <p className="mt-1 text-sm text-ink-dim">{t.markText}</p>
            </div>
          </div>
          <div className="card flex gap-3 p-5">
            <Zap className="mt-1 size-5 shrink-0 text-gold-300" aria-hidden />
            <div className="min-w-0">
              <h3 className="font-display text-lg text-gold-100">{t.superTitle}</h3>
              <p className="mt-1 text-sm text-ink-dim">{t.superText}</p>
              <table className="data-table data-table-compact mt-3">
                <thead>
                  <tr>
                    <th>{t.superHead[0]}</th>
                    <th className="text-right">{t.superHead[1]}</th>
                    <th className="text-right">{t.superHead[2]}</th>
                  </tr>
                </thead>
                <tbody>
                  {SUPER_ROWS.map((r, i) => (
                    <tr key={i}>
                      <td className="text-ink-dim">
                        {t.superRows[i]}
                      </td>
                      <td className="tabular text-right text-ink-muted">{r.before}{r.unit ? " s" : ""}</td>
                      <td className="tabular text-right font-bold text-gold-100">{r.after}{r.unit ? " s" : ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div className="card flex gap-3 p-5">
            <Crosshair className="mt-1 size-5 shrink-0 text-gold-300" aria-hidden />
            <div>
              <h3 className="font-display text-lg text-gold-100">{t.siteTitle}</h3>
              <p className="mt-1 text-sm text-ink-dim">{t.siteText}</p>
            </div>
          </div>
        </div>
      </section>

    </div>
  );
}
