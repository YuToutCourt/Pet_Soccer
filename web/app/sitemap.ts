// /sitemap.xml : les pages fixes et les fiches d'équipe, dans chaque langue avec leurs versions hreflang.
// Profils, matchs, ligues et tournois viennent de la base, qui n'est pas lue au build : les moteurs les trouvent par les liens.
import type { MetadataRoute } from "next";
import { TEAMS } from "@/lib/game";
import { href, LANGS } from "@/lib/i18n";
import { SITE_URL } from "@/lib/seo";

const PAGES: { path: string; priority: number; changeFrequency: "hourly" | "daily" | "weekly" }[] = [
  { path: "/", priority: 1, changeFrequency: "daily" },
  { path: "/classement", priority: 0.9, changeFrequency: "hourly" },
  { path: "/matches", priority: 0.8, changeFrequency: "hourly" },
  { path: "/meta", priority: 0.7, changeFrequency: "daily" },
  { path: "/records", priority: 0.6, changeFrequency: "daily" },
  { path: "/ligues", priority: 0.6, changeFrequency: "daily" },
  { path: "/tournois", priority: 0.6, changeFrequency: "daily" },
  { path: "/direct", priority: 0.5, changeFrequency: "hourly" },
  { path: "/patch", priority: 0.6, changeFrequency: "weekly" },
  ...Object.keys(TEAMS).map((id) => ({ path: `/meta/${id}`, priority: 0.5, changeFrequency: "daily" as const })),
];

export default function sitemap(): MetadataRoute.Sitemap {
  return PAGES.flatMap(({ path, priority, changeFrequency }) => {
    const languages = Object.fromEntries(LANGS.map((l) => [l, `${SITE_URL}${href(l, path)}`]));
    return LANGS.map((lang) => ({
      url: `${SITE_URL}${href(lang, path)}`,
      changeFrequency,
      priority,
      alternates: { languages: { ...languages, "x-default": `${SITE_URL}${path}` } },
    }));
  });
}
