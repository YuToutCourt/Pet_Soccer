// Langues du site : français (d'origine), anglais, polonais. Chaque page vit sous /fr, /en ou /pl (app/[lang]).
// Ce module sert aux composants serveur comme aux composants client ; la langue de la requête se lit côté serveur
// avec getLang() (lib/lang.ts) et côté client avec useLang() (lib/use-lang.ts).

export const LANGS = ["fr", "en", "pl"] as const;
export type Lang = (typeof LANGS)[number];
export const DEFAULT_LANG: Lang = "fr";
/** Cookie posé par proxy.ts à chaque page vue : la dernière langue choisie. */
export const LANG_COOKIE = "lang";

export const LANG_NAMES: Record<Lang, string> = { fr: "Français", en: "English", pl: "Polski" };

export function isLang(v: unknown): v is Lang {
  return typeof v === "string" && (LANGS as readonly string[]).includes(v);
}

/** Locale Intl de chaque langue (nombres, dates, pluriels). */
export const INTL: Record<Lang, string> = { fr: "fr-FR", en: "en-GB", pl: "pl-PL" };
export const OG_LOCALE: Record<Lang, string> = { fr: "fr_FR", en: "en_GB", pl: "pl_PL" };

/** Chemin du site dans une langue : href(lang, "/classement") → "/en/classement". */
export function href(lang: Lang, path: string): string {
  if (path === "/" || path === "") return `/${lang}`;
  return `/${lang}${path.startsWith("/") ? path : `/${path}`}`;
}

/** Retire le préfixe de langue d'un chemin : "/pl/meta/3" → "/meta/3". */
export function stripLang(path: string): string {
  const m = /^\/(fr|en|pl)(?=\/|$)/.exec(path);
  return m ? path.slice(m[0].length) || "/" : path;
}

/** Nombre formaté dans la langue (séparateur de milliers, décimales). */
export function num(lang: Lang, n: number, digits?: number): string {
  return n.toLocaleString(INTL[lang], digits == null ? undefined : { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** Formes du pluriel : one / other (fr, en), et few / many en polonais (2-4 / 5+ : « 2 mecze », « 5 meczów »). */
export interface PluralForms {
  one: string;
  other: string;
  few?: string;
  many?: string;
}

const rules = Object.fromEntries(LANGS.map((l) => [l, new Intl.PluralRules(INTL[l])])) as Record<Lang, Intl.PluralRules>;

/** Le mot accordé au nombre, sans le nombre : plural("pl", 3, { one: "mecz", few: "mecze", many: "meczów", other: "meczu" }). */
export function plural(lang: Lang, n: number, f: PluralForms): string {
  const cat = rules[lang].select(n);
  if (cat === "one") return f.one;
  if (cat === "few") return f.few ?? f.other;
  if (cat === "many") return f.many ?? f.other;
  return f.other;
}

/** « 3 matchs », « 1 match », « 5 meczów ». */
export function count(lang: Lang, n: number, f: PluralForms): string {
  return `${num(lang, n)} ${plural(lang, n, f)}`;
}

/**
 * Textes d'un composant dans les trois langues. Le français fixe la forme : l'anglais et le polonais doivent avoir
 * exactement les mêmes clés (et les mêmes signatures pour les fonctions).
 */
export function dict<T>(fr: T, others: { en: NoInfer<T>; pl: NoInfer<T> }): Record<Lang, T> {
  return { fr, ...others };
}
