// Langue de la page en cours, pour les composants serveur (segment racine app/[lang]).
import { notFound } from "next/navigation";
import { lang } from "next/root-params";
import { isLang, type Lang } from "@/lib/i18n";

export async function getLang(): Promise<Lang> {
  const l = await lang();
  if (!isLang(l)) notFound();
  return l;
}
