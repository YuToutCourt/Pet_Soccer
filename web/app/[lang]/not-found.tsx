import Link from "next/link";
import { dict, href } from "@/lib/i18n";
import { getLang } from "@/lib/lang";

const T = dict(
  { title: "Hors-jeu !", text: "Cette page n'existe pas, ou ce match et ce joueur sont introuvables.", back: "Retour au vestiaire" },
  {
    en: { title: "Offside!", text: "This page doesn't exist, or that match or player can't be found.", back: "Back to the dressing room" },
    pl: { title: "Spalony!", text: "Ta strona nie istnieje albo nie można znaleźć tego meczu lub gracza.", back: "Powrót do szatni" },
  },
);

export default async function NotFound() {
  const lang = await getLang();
  const t = T[lang];
  return (
    <div className="flex flex-col items-center py-20 text-center">
      <div className="anim-float text-7xl" aria-hidden>⚽</div>
      <h1 className="title-game mt-6 text-4xl">{t.title}</h1>
      <p className="mt-2 text-ink-dim">{t.text}</p>
      <Link href={href(lang, "/")} className="btn-pill mt-8 h-12 px-7 text-lg">{t.back}</Link>
    </div>
  );
}
