// Patch de la version 3.5 (17 décembre 2026), au-dessus de celui de la 3.4 sur la page /patch.
// Stades : ModStadiums (niveaux 21-24) ; reprise : ModOneTouch ; stratégies : ModTactics ; têtes : HeadShotArc (roles.scr).
import { ArrowDownRight, ClipboardList, MapPin, Zap } from "lucide-react";
import { dict, type Lang } from "@/lib/i18n";

const V35 = dict(
  {
    date: "17 décembre 2026 · version 3.5",
    title: "Patch 3.5",
    intro: "Les quatre nouvelles équipes ont enfin leur stade, et on peut reprendre une passe de volée. Elle ne joue pas en ligne avec la 3.4 : la mise à jour se fait toute seule par le raccourci « Pet Soccer (mod) ».",
    items: [
      {
        title: "4 nouveaux stades",
        text: "Panda, Tigre, Pingouin et Éléphant jouent chez eux, avec des décors neufs : jardin de montagne chinois et sa pagode, jungle avec temple et cascade, banquise et son phare, savane au point d'eau avec sa propre musique. En ligne, les 16 stades peuvent être tirés au sort ou choisis.",
      },
      {
        title: "Reprise de volée",
        text: "Appuie sur tir juste avant qu'une passe à ras de terre arrive : ton joueur frappe au contact, sans contrôler. Un peu moins précise et moins rapide qu'un tir arrêté. L'IA le fait aussi près du but.",
      },
      {
        title: "Stratégies nommées",
        text: "Dans l'écran Tactique, tape un nom et clique sur « enregistrer » : rôles et placements de toutes les situations se retrouvent dans la liste, avec les schémas. Jusqu'à 20 stratégies par profil.",
      },
      {
        title: "Têtes plus tendues",
        text: "Près des cages, une tête ne part plus en cloche au-dessus de la barre : elle file plus droit, un peu moins vite qu'un tir au pied, pour laisser sa chance au gardien.",
      },
    ],
  },
  {
    en: {
      date: "December 17, 2026 · version 3.5",
      title: "Patch 3.5",
      intro: "The four new teams finally have their own stadium, and you can hit a pass first time. It doesn't play online with 3.4: the \"Pet Soccer (mod)\" shortcut updates it by itself.",
      items: [
        {
          title: "4 new stadiums",
          text: "Panda, Tiger, Penguin and Elephant play at home, with brand-new scenery: a Chinese mountain garden with its pagoda, a jungle with a temple and a waterfall, an ice floe with its lighthouse, a savanna watering hole with its own music. Online, all 16 stadiums can be drawn at random or picked.",
        },
        {
          title: "One-touch shots",
          text: "Press shoot just before a ground pass arrives: your player strikes it first time, without controlling it. A bit less accurate and slower than a shot after a touch. The AI does it too near goal.",
        },
        {
          title: "Named strategies",
          text: "In the Tactics screen, type a name and click \"save\": roles and positions for every situation show up in the list next to the formations. Up to 20 strategies per profile.",
        },
        {
          title: "Flatter headers",
          text: "Near goal, a header no longer loops over the bar: it flies straighter, a little slower than a shot, so the keeper still has a chance.",
        },
      ],
    },
    pl: {
      date: "17 grudnia 2026 · wersja 3.5",
      title: "Patch 3.5",
      intro: "Cztery nowe drużyny mają wreszcie swój stadion, a podanie można uderzyć z pierwszej piłki. Nie gra online z wersją 3.4: skrót „Pet Soccer (mod)” sam ją zaktualizuje.",
      items: [
        {
          title: "4 nowe stadiony",
          text: "Panda, Tygrys, Pingwin i Słoń grają u siebie, w nowych dekoracjach: chiński ogród w górach z pagodą, dżungla ze świątynią i wodospadem, kra z latarnią morską, sawanna przy wodopoju z własną muzyką. Online wszystkie 16 stadionów można wylosować lub wybrać.",
        },
        {
          title: "Strzał z pierwszej piłki",
          text: "Naciśnij strzał tuż przed przyjściem podania po ziemi: zawodnik uderza od razu, bez przyjęcia. Trochę mniej celnie i wolniej niż po przyjęciu. SI też tak robi pod bramką.",
        },
        {
          title: "Strategie z nazwą",
          text: "Na ekranie Taktyki wpisz nazwę i kliknij „zapisz”: role i ustawienia we wszystkich sytuacjach trafiają na listę obok formacji. Do 20 strategii na profil.",
        },
        {
          title: "Niższe główki",
          text: "Pod bramką główka nie leci już łukiem nad poprzeczką: leci prościej, trochę wolniej niż strzał nogą, żeby bramkarz miał szansę.",
        },
      ],
    },
  },
);

const ICONS = [MapPin, Zap, ClipboardList, ArrowDownRight];

export function PatchV35({ lang }: { lang: Lang }) {
  const t = V35[lang];
  return (
    <div className="space-y-6">
      <div>
        <span className="chip bg-gold-300/15 text-gold-300">{t.date}</span>
        <h2 className="title-game mt-2 text-4xl sm:text-5xl">{t.title}</h2>
        <p className="mt-2 max-w-3xl text-ink-dim">{t.intro}</p>
      </div>
      <section className="grid gap-4 sm:grid-cols-2">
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
