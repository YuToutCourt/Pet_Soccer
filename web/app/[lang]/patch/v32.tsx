// Patch de la version 3.2 (15 décembre 2026), au-dessus de celui de la 3.1 sur la page /patch.
// Chiffres : notes/tactics.md, section « Interception des passes par l'IA » (série IA contre IA du 2026-12-15) ;
// relais : notes/online.md, section « Relais d'appoint ».
import { Globe, Scissors } from "lucide-react";
import { dict, type Lang } from "@/lib/i18n";

const V32 = dict(
  {
    date: "15 décembre 2026 · version 3.2",
    title: "Patch 3.2",
    intro: "Une mise à jour courte : l'IA coupe les passes, et les matchs en ligne sans liaison directe peuvent passer par un relais plus proche. Elle joue en ligne avec la 3.1.",
    items: [
      {
        title: "L'IA coupe les passes",
        text: "À partir du niveau 6 (en Classé, vers 800 Elo), l'IA lit une partie des passes. Sur une passe adverse, le joueur qui arrive le premier sur la trajectoire va la couper ; sur ses propres passes lentes ou menacées, le receveur vient au-devant du ballon au lieu de l'attendre. Plus le niveau est haut, plus elle en lit, jusqu'à toutes au niveau 10. En IA contre IA : environ 6 coupes par match, dont 85 % réussies.",
      },
      {
        title: "Un relais à Francfort",
        text: "Quand deux joueurs ne peuvent pas se joindre en direct (4G/5G, certaines box), tout le match passait par le serveur, en France. Il peut maintenant passer par un relais à Francfort, plus proche des joueurs d'Europe de l'Est. Le jeu mesure le ping de chaque chemin (direct, serveur, Francfort) et prend le plus rapide, tout seul. Il faut que les deux joueurs aient la 3.2.",
      },
    ],
  },
  {
    en: {
      date: "December 15, 2026 · version 3.2",
      title: "Patch 3.2",
      intro: "A short update: the AI cuts passes, and online matches without a direct link can go through a closer relay. It plays online with 3.1.",
      items: [
        {
          title: "The AI cuts passes",
          text: "From level 6 (around 800 Elo in Ranked), the AI reads some of the passes. On an opponent's pass, the player who can reach the passing lane first goes to cut it; on its own slow or threatened passes, the receiver comes to meet the ball instead of waiting for it. The higher the level, the more passes it reads, up to all of them at level 10. In AI vs AI: about 6 cuts per match, 85% of them successful.",
        },
        {
          title: "A relay in Frankfurt",
          text: "When two players can't connect directly (4G/5G, some routers), the whole match used to go through the server in France. It can now go through a relay in Frankfurt, closer to players in Eastern Europe. The game measures the ping of each path (direct, server, Frankfurt) and picks the fastest one on its own. Both players need 3.2.",
        },
      ],
    },
    pl: {
      date: "15 grudnia 2026 · wersja 3.2",
      title: "Patch 3.2",
      intro: "Krótka aktualizacja: SI przecina podania, a mecze online bez połączenia bezpośredniego mogą iść przez bliższy przekaźnik. Gra online z wersją 3.1.",
      items: [
        {
          title: "SI przecina podania",
          text: "Od poziomu 6 (w meczach rankingowych od około 800 Elo) SI czyta część podań. Przy podaniu rywala zawodnik, który pierwszy dotrze na linię podania, idzie je przeciąć; przy własnych wolnych lub zagrożonych podaniach odbierający wychodzi do piłki zamiast na nią czekać. Im wyższy poziom, tym więcej podań czyta, aż do wszystkich na poziomie 10. W meczach SI z SI: około 6 przechwytów na mecz, 85% udanych.",
        },
        {
          title: "Przekaźnik we Frankfurcie",
          text: "Gdy dwóch graczy nie może połączyć się bezpośrednio (4G/5G, niektóre routery), cały mecz szedł przez serwer we Francji. Teraz może iść przez przekaźnik we Frankfurcie, bliżej graczy z Europy Wschodniej. Gra mierzy ping każdej drogi (bezpośrednio, serwer, Frankfurt) i sama wybiera najszybszą. Obaj gracze muszą mieć wersję 3.2.",
        },
      ],
    },
  },
);

const ICONS = [Scissors, Globe];

export function PatchV32({ lang }: { lang: Lang }) {
  const t = V32[lang];
  return (
    <div className="space-y-6">
      <div>
        <span className="chip bg-gold-300/15 text-gold-300">{t.date}</span>
        <h2 className="title-game mt-2 text-4xl sm:text-5xl">{t.title}</h2>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.intro}</p>
      </div>
      <section className="grid gap-4 lg:grid-cols-2">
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
