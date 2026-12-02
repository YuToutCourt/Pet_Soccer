"use client";

// Langue de la page en cours, pour les composants client : fournie par le layout racine (LangProvider), car elle est
// connue dès la construction de la coquille statique (useParams() rendrait les pages à paramètres dynamiques).
import { createContext, createElement, useContext, type ReactNode } from "react";
import { DEFAULT_LANG, type Lang } from "@/lib/i18n";

const LangContext = createContext<Lang>(DEFAULT_LANG);

export function LangProvider({ lang, children }: { lang: Lang; children: ReactNode }) {
  return createElement(LangContext.Provider, { value: lang }, children);
}

export function useLang(): Lang {
  return useContext(LangContext);
}
