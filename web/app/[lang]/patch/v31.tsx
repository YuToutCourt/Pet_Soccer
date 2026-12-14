// Patch de la version 3.1 (14 décembre 2026), au-dessus de celui de la 3.0 sur la page /patch.
// Chiffres : notes/tactics.md, section « Défense des centres de l'IA » (séries IA contre IA du 2026-12-14).
import { Shield, Swords, Target } from "lucide-react";
import { dict, type Lang } from "@/lib/i18n";

const V31 = dict(
  {
    date: "14 décembre 2026 · version 3.1",
    title: "Patch 3.1",
    intro: "Une mise à jour courte : l'IA défend mieux les centres, les buts de la tête entrent dans les stats, et le site compare deux joueurs. Elle joue en ligne avec la 3.0.",
    items: [
      {
        title: "L'IA défend les centres",
        text: "Quand l'adversaire centre près de son but, l'IA envoie tout de suite ses deux défenseurs les plus proches au point de chute ; le premier arrivé dégage de la tête. La tête elle-même ne change pas. Contre deux pivots au bord de la surface et un ailier qui centre, les buts de la tête ont été divisés par deux (39 → 18 en 24 matchs IA contre IA), sans rien changer au reste du jeu de l'IA.",
      },
      {
        title: "Buts de la tête",
        text: "Chaque but et chaque tir de la tête est enregistré en ligne : sur le profil (« Buts de la tête »), dans le fil du match et sur la carte des tirs (cercle blanc). Les matchs d'avant la 3.1 n'ont pas cette information.",
      },
      {
        title: "Face-à-face",
        text: "Nouvelle page sur le site : bilan, Elo échangé, moyennes, équipes, tactiques et tirs de deux joueurs l'un contre l'autre. On l'ouvre depuis la section « Adversaires » d'un profil, ou avec « Comparer avec… ».",
      },
    ],
  },
  {
    en: {
      date: "December 14, 2026 · version 3.1",
      title: "Patch 3.1",
      intro: "A short update: the AI defends crosses better, headed goals are now in the stats, and the site compares two players. It plays online with 3.0.",
      items: [
        {
          title: "The AI defends crosses",
          text: "When the opponent crosses near its goal, the AI now sends its two closest defenders to the landing spot straight away; the first one there heads it clear. Headers themselves are unchanged. Against two pivots on the edge of the box and a crossing winger, headed goals were cut in half (39 → 18 over 24 AI vs AI matches), with no change to the rest of the AI's play.",
        },
        {
          title: "Headed goals",
          text: "Every headed goal and shot is recorded online: on profiles (\"Headed goals\"), in the match feed and on the shot map (white ring). Matches before 3.1 don't have this information.",
        },
        {
          title: "Head-to-head",
          text: "New page on the site: record, Elo exchanged, averages, teams, tactics and shots of two players against each other. Open it from the \"Opponents\" section of a profile, or with \"Compare with…\".",
        },
      ],
    },
    pl: {
      date: "14 grudnia 2026 · wersja 3.1",
      title: "Patch 3.1",
      intro: "Krótka aktualizacja: SI lepiej broni dośrodkowań, gole głową trafiają do statystyk, a strona porównuje dwóch graczy. Gra online z wersją 3.0.",
      items: [
        {
          title: "SI broni dośrodkowań",
          text: "Gdy rywal dośrodkowuje w pobliże bramki, SI od razu wysyła dwóch najbliższych obrońców w miejsce, gdzie spadnie piłka; pierwszy wybija ją głową. Same główki się nie zmieniły. Przeciwko dwóm pivotom na skraju pola karnego i dośrodkowującemu skrzydłowemu liczba goli głową spadła o połowę (39 → 18 w 24 meczach SI z SI), bez zmian w reszcie gry SI.",
        },
        {
          title: "Gole głową",
          text: "Każdy gol i strzał głową jest zapisywany online: w profilu („Gole głową”), w przebiegu meczu i na mapie strzałów (biały pierścień). Mecze sprzed 3.1 nie mają tej informacji.",
        },
        {
          title: "Bezpośrednie starcia",
          text: "Nowa strona: bilans, wymienione Elo, średnie, drużyny, taktyki i strzały dwóch graczy przeciwko sobie. Otwiera się z sekcji „Rywale” w profilu albo przez „Porównaj z…”.",
        },
      ],
    },
  },
);

const ICONS = [Shield, Target, Swords];

export function PatchV31({ lang }: { lang: Lang }) {
  const t = V31[lang];
  return (
    <div className="space-y-6">
      <div>
        <span className="chip bg-gold-300/15 text-gold-300">{t.date}</span>
        <h2 className="title-game mt-2 text-4xl sm:text-5xl">{t.title}</h2>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.intro}</p>
      </div>
      <section className="grid gap-4 lg:grid-cols-3">
        {t.items.map(({ title, text }, i) => {
          const Icon = ICONS[i];
          return (
            <article key={title} className="card p-5">
              <div className="flex items-center gap-3">
                <Icon className="size-7 shrink-0 text-gold-300" aria-hidden />
                <h3 className="font-display text-xl leading-tight text-gold-100">{title}</h3>
              </div>
              <p className="mt-3 text-sm text-ink-dim">{text}</p>
            </article>
          );
        })}
      </section>
    </div>
  );
}
