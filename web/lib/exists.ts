// Les pages d'un joueur, d'un match, d'une ligue, d'un tournoi, d'une équipe ou d'un face-à-face qui n'existe pas
// doivent répondre 404. Les pages, elles, ne le savent qu'une fois la page commencée (Suspense, Cache Components) :
// la réponse est déjà partie avec 200 et Next ne peut plus qu'ajouter « noindex ». Le proxy (proxy.ts) pose donc la
// question avant, par une requête légère sur la clé primaire.
import { db } from "./db";
import { TEAMS } from "./game";
import { findPlayerByName } from "./queries";

const INT_MAX = 2147483647; // les identifiants sont des int Postgres

function id(text: string | undefined): number | null {
  if (!text || !/^\d{1,10}$/.test(text)) return null;
  const n = Number(text);
  return n > 0 && n <= INT_MAX ? n : null;
}

async function has(table: "players" | "matches" | "cups", key: number): Promise<boolean> {
  const sql = db();
  const rows = await sql`SELECT 1 FROM ${sql(table)} WHERE id = ${key} LIMIT 1`;
  return rows.length > 0;
}

/**
 * segments : l'adresse sans la langue (« player », « 12 »). false : la page n'existe sûrement pas (404) ;
 * true : elle existe, ou ce n'est pas une page à vérifier. Une erreur de la base est levée : à l'appelant de laisser
 * passer (la page décide alors elle-même, comme avant).
 */
export async function pageExists(segments: string[]): Promise<boolean> {
  const [section, a, b, ...rest] = segments;
  if (rest.length > 0) return true; // adresse que Next ne connaît pas : il répond déjà 404
  switch (section) {
    case "meta":
      // la liste des équipes est dans le code : pas de base
      return a === undefined || b !== undefined || (/^\d+$/.test(a) && Number(a) in TEAMS);
    case "player": {
      if (a === undefined || b !== undefined) return true;
      let raw: string;
      try {
        raw = decodeURIComponent(a);
      } catch {
        return false;
      }
      if (/^\d+$/.test(raw)) {
        const n = id(raw);
        return n !== null && (await has("players", n));
      }
      return (await findPlayerByName(raw)) !== null; // ancien lien /player/<pseudo> : la page redirige
    }
    case "match": {
      if (a === undefined || b !== undefined) return true;
      const n = id(a);
      return n !== null && (await has("matches", n));
    }
    case "ligues": {
      if (a === undefined || b !== undefined) return true;
      const n = id(a);
      if (n === null) return false;
      const sql = db();
      const rows = await sql`SELECT 1 FROM leagues WHERE id = ${n} AND jsonb_typeof(data->'league') = 'object' LIMIT 1`;
      return rows.length > 0;
    }
    case "tournois": {
      if (a === undefined || b !== undefined) return true;
      const n = id(a);
      return n !== null && (await has("cups", n));
    }
    case "h2h": {
      if (a === undefined || b === undefined) return true;
      const na = id(a);
      const nb = id(b);
      if (na === null || nb === null) return false;
      if (na === nb) return true; // la page renvoie au profil
      const sql = db();
      const rows = await sql`SELECT id FROM players WHERE id IN (${na}, ${nb})`;
      return rows.length === 2;
    }
    default:
      return true;
  }
}
