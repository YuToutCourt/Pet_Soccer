// Toute adresse sans page, et celles que proxy.ts sait introuvables (joueur, match... absents de la base) : la page
// « Hors-jeu ! » de not-found.tsx, dans la langue de l'adresse. notFound() part avant que la réponse commence : 404.
import { notFound } from "next/navigation";

export default function NotFoundCatchAll(): never {
  notFound();
}
