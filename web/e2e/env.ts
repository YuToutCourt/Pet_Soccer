// Base des tests e2e : jamais celle des joueurs (le nom contient « test », e2e/seed.py la vide).
export const E2E_DATABASE_URL =
  process.env.E2E_DATABASE_URL ?? `postgresql://pet-soccer:${process.env.POSTGRES_PASSWORD ?? "toor"}@127.0.0.1:54320/pet_soccer_e2e_test`;
