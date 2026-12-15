// Patch de la version 3.3 (15 décembre 2026), au-dessus de celui de la 3.2 sur la page /patch.
// Têtes : notes/tactics.md (« Têtes moins fortes ») ; vue : mods/art/maps/clear_view.py ; fantôme : PKT_LEAVE.
import { Eye, Ghost, Target } from "lucide-react";
import { dict, type Lang } from "@/lib/i18n";

const V33 = dict(
  {
    date: "15 décembre 2026 · version 3.3",
    title: "Patch 3.3",
    intro: "Les têtes sont moins fortes, deux stades ont une vue dégagée, et le compteur des joueurs en ligne ne compte plus de fantômes. Elle joue en ligne avec la 3.2 ; en ligne, ce sont les réglages de l'hôte qui comptent.",
    items: [
      {
        title: "Têtes moins fortes",
        text: "Dans la surface, une tête ne ratait presque jamais : sa précision suivait celle d'un tir au pied, presque parfaite près du but. Une tête est maintenant 1,6 fois moins précise, en largeur comme en hauteur, et le ballon met 25 % de temps en plus pour arriver : le gardien a le temps de plonger. Pareil pour les joueurs et pour l'IA.",
      },
      {
        title: "Requin et Dino : vue dégagée",
        text: "Sur ces deux stades, les arbres et le décor passaient devant la caméra quand on dézoome. Ceux du côté de la caméra sont retirés ; le fond de l'image garde son décor.",
      },
      {
        title: "Plus de joueur fantôme",
        text: "Quitter le menu en ligne puis y revenir vite comptait un joueur de plus pendant 30 s. Le serveur oublie maintenant tout de suite un jeu qui ferme le menu en ligne.",
      },
    ],
  },
  {
    en: {
      date: "December 15, 2026 · version 3.3",
      title: "Patch 3.3",
      intro: "Headers are weaker, two stadiums get a clear view, and the online player count no longer shows ghosts. It plays online with 3.2; online, the host's settings apply.",
      items: [
        {
          title: "Weaker headers",
          text: "Inside the box, a header almost never missed: its accuracy followed that of a shot, nearly perfect close to goal. A header is now 1.6 times less accurate, in width and height, and the ball takes 25% longer to arrive: the keeper has time to dive. Same for players and for the AI.",
        },
        {
          title: "Shark and Dino: clear view",
          text: "On these two stadiums, trees and scenery got in front of the camera when zooming out. Those on the camera side are removed; the background keeps its scenery.",
        },
        {
          title: "No more ghost players",
          text: "Leaving the online menu and coming back quickly counted one extra player for 30 s. The server now forgets a game as soon as it closes the online menu.",
        },
      ],
    },
    pl: {
      date: "15 grudnia 2026 · wersja 3.3",
      title: "Patch 3.3",
      intro: "Główki są słabsze, dwa stadiony mają lepszy widok, a licznik graczy online nie pokazuje już duchów. Gra online z wersją 3.2; online liczą się ustawienia hosta.",
      items: [
        {
          title: "Słabsze główki",
          text: "W polu karnym główka prawie nigdy nie chybiała: jej celność była jak przy strzale nogą, prawie idealna blisko bramki. Teraz główka jest 1,6 razy mniej celna, w szerokości i wysokości, a piłka leci o 25% dłużej: bramkarz ma czas na rzut. Tak samo dla graczy i dla SI.",
        },
        {
          title: "Rekiny i Dinozaury: lepszy widok",
          text: "Na tych dwóch stadionach drzewa i dekoracje zasłaniały kamerę przy oddalaniu. Te po stronie kamery zostały usunięte; tło zachowuje swoje dekoracje.",
        },
        {
          title: "Koniec graczy-duchów",
          text: "Wyjście z menu online i szybki powrót liczyły jednego gracza więcej przez 30 s. Serwer od razu zapomina grę, która zamyka menu online.",
        },
      ],
    },
  },
);

const ICONS = [Target, Eye, Ghost];

export function PatchV33({ lang }: { lang: Lang }) {
  const t = V33[lang];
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
