// Réseaux sociaux du jeu (TikTok, Instagram, YouTube) : icônes, liens du pied de page et pastilles de l'accueil.

export const SOCIALS = [
  {
    name: "TikTok",
    url: "https://www.tiktok.com/@petsocceronline",
    color: "#ff4f7a",
    path: "M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5.8 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z",
  },
  {
    name: "Instagram",
    url: "https://www.instagram.com/petsocceronline/",
    color: "#f77fbe",
    path: "M12 2.16c3.2 0 3.58.01 4.85.07 3.25.15 4.77 1.69 4.92 4.92.06 1.27.07 1.65.07 4.85s-.01 3.58-.07 4.85c-.15 3.23-1.66 4.77-4.92 4.92-1.27.06-1.64.07-4.85.07s-3.58-.01-4.85-.07c-3.26-.15-4.77-1.7-4.92-4.92-.06-1.27-.07-1.64-.07-4.85s.01-3.58.07-4.85C2.38 3.92 3.9 2.38 7.15 2.23 8.42 2.17 8.8 2.16 12 2.16zM12 0C8.74 0 8.33.01 7.05.07 2.7.27.27 2.69.07 7.05.01 8.33 0 8.74 0 12s.01 3.67.07 4.95c.2 4.36 2.62 6.78 6.98 6.98 1.28.06 1.69.07 4.95.07s3.67-.01 4.95-.07c4.35-.2 6.78-2.62 6.98-6.98.06-1.28.07-1.69.07-4.95s-.01-3.67-.07-4.95C23.73 2.7 21.31.27 16.95.07 15.67.01 15.26 0 12 0zm0 5.84a6.16 6.16 0 1 0 0 12.32 6.16 6.16 0 0 0 0-12.32zM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm6.4-11.85a1.44 1.44 0 1 0 0 2.88 1.44 1.44 0 0 0 0-2.88z",
  },
  {
    name: "YouTube",
    url: "https://www.youtube.com/@PetSoccerOnline",
    color: "#ff5a5a",
    path: "M23.5 6.19a3.02 3.02 0 0 0-2.12-2.14C19.5 3.55 12 3.55 12 3.55s-7.5 0-9.38.5A3.02 3.02 0 0 0 .5 6.19C0 8.07 0 12 0 12s0 3.93.5 5.81a3.02 3.02 0 0 0 2.12 2.14c1.88.5 9.38.5 9.38.5s7.5 0 9.38-.5a3.02 3.02 0 0 0 2.12-2.14C24 15.93 24 12 24 12s0-3.93-.5-5.81zM9.55 15.57V8.43L15.82 12l-6.27 3.57z",
  },
] as const;

export const SOCIAL_URLS = SOCIALS.map((s) => s.url);

export function SocialIcon({ path, className }: { path: string; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden>
      <path d={path} />
    </svg>
  );
}

/** Liens texte + icône, pour le pied de page. */
export function SocialLinks() {
  return (
    <>
      {SOCIALS.map((s) => (
        <a key={s.name} href={s.url} className="inline-flex items-center gap-2 font-bold text-ink-dim hover:text-gold-300" target="_blank" rel="noreferrer">
          <SocialIcon path={s.path} className="size-4" /> {s.name}
        </a>
      ))}
    </>
  );
}

/** Pastilles rondes, pour l'accueil. */
export function SocialBadges() {
  return (
    <div className="flex gap-3">
      {SOCIALS.map((s) => (
        <a
          key={s.name}
          href={s.url}
          target="_blank"
          rel="noreferrer"
          aria-label={s.name}
          title={s.name}
          style={{ color: s.color }}
          className="grid size-12 place-items-center rounded-full border border-line-strong bg-card-strong transition hover:-translate-y-0.5 hover:border-gold-300"
        >
          <SocialIcon path={s.path} className="size-6" />
        </a>
      ))}
    </div>
  );
}
