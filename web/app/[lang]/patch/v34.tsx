// Patch de la version 3.4 (16 décembre 2026), au-dessus de celui de la 3.3 sur la page /patch.
// Remises en jeu : ModSetPiece (SetPieceWait de online.scr) ; arbitres : EAnimals.SelectReferee ; version : ModNet.
import { Flag, RefreshCw, Timer } from "lucide-react";
import { dict, type Lang } from "@/lib/i18n";

const V34 = dict(
  {
    date: "16 décembre 2026 · version 3.4",
    title: "Patch 3.4",
    intro: "Plus personne ne bloque une remise en jeu en ligne, et les quatre nouvelles équipes arbitrent aussi. Elle joue en ligne avec la 3.3 ; en ligne, ce sont les réglages de l'hôte qui comptent.",
    items: [
      {
        title: "Remises en jeu : 10 s maximum",
        text: "En ligne, un joueur pouvait faire attendre l'autre sans fin sur une touche, un corner ou un dégagement. Au bout de 10 secondes, la passe part toute seule vers le coéquipier que l'IA aurait choisi.",
      },
      {
        title: "Nouveaux arbitres",
        text: "Panda, Tigre, Pingouin et Éléphant peuvent maintenant arbitrer un match, comme les douze équipes d'origine. Ils passent aussi dans l'écran de démo.",
      },
      {
        title: "Mise à jour plus claire",
        text: "Quand ton mod n'est pas à jour, ou pas à la même version que celui de ton ami, le message dit quoi faire : relancer le jeu par le raccourci « Pet Soccer (mod) », qui le met à jour.",
      },
    ],
  },
  {
    en: {
      date: "December 16, 2026 · version 3.4",
      title: "Patch 3.4",
      intro: "Nobody can stall a restart online anymore, and the four new teams referee too. It plays online with 3.3; online, the host's settings apply.",
      items: [
        {
          title: "Restarts: 10 s max",
          text: "Online, a player could keep the other waiting forever on a throw-in, a corner or a goal kick. After 10 seconds, the pass goes by itself to the teammate the AI would have picked.",
        },
        {
          title: "New referees",
          text: "Panda, Tiger, Penguin and Elephant can now referee a match, like the twelve original teams. They also show up in the demo screen.",
        },
        {
          title: "Clearer update message",
          text: "When your mod is out of date, or not the same version as your friend's, the message tells you what to do: restart the game from the \"Pet Soccer (mod)\" shortcut, which updates it.",
        },
      ],
    },
    pl: {
      date: "16 grudnia 2026 · wersja 3.4",
      title: "Patch 3.4",
      intro: "Nikt już nie zablokuje wznowienia gry online, a cztery nowe drużyny też sędziują. Gra online z wersją 3.3; online liczą się ustawienia hosta.",
      items: [
        {
          title: "Wznowienia: maks. 10 s",
          text: "Online gracz mógł w nieskończoność kazać czekać drugiemu przy aucie, rzucie rożnym lub wybiciu od bramki. Po 10 sekundach podanie idzie samo do kolegi, którego wybrałaby SI.",
        },
        {
          title: "Nowi sędziowie",
          text: "Panda, Tygrys, Pingwin i Słoń mogą teraz sędziować mecz, jak dwanaście oryginalnych drużyn. Pojawiają się też w ekranie demo.",
        },
        {
          title: "Jaśniejsza aktualizacja",
          text: "Gdy twój mod jest nieaktualny albo w innej wersji niż mod znajomego, komunikat mówi, co zrobić: uruchom grę skrótem „Pet Soccer (mod)”, który go zaktualizuje.",
        },
      ],
    },
  },
);

const ICONS = [Timer, Flag, RefreshCw];

export function PatchV34({ lang }: { lang: Lang }) {
  const t = V34[lang];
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
