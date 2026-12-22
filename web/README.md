# Site Pet Soccer Online

Présentation du mod, lien de téléchargement (dernière Release GitHub) et statistiques des matchs en ligne :
classement Elo, matchs, détail d'un match, profil joueur, face-à-face entre deux joueurs, méta. Next.js 16 (App Router, Cache Components),
Tailwind CSS 4, Recharts. Lit la base Postgres du serveur de jeu en **lecture seule**.

## En local

```sh
docker compose up -d postgres                 # à la racine du dépôt
python server/seed_demo.py                    # base pet_soccer_demo remplie de faux matchs
cd web
npm install
DATABASE_URL=postgresql://pet-soccer:toor@127.0.0.1:54320/pet_soccer_demo npm run dev
```

Variables : `DATABASE_URL` (sans mot de passe possible), `PGPASSWORD`, `SITE_URL` (adresse publique, lue au build
pour les balises canoniques, hreflang, de partage, `robots.txt` et `sitemap.xml` ; par défaut
https://petsoccer.yutoutcourt.ovh), `GITHUB_TOKEN` (jeton en lecture seule sur `PetSoccerOnline/game` : sans lui, le
bouton Android du site reste sur le fichier déposé dans `downloads/`).

## En production

Service `web` de `docker-compose.yml` : image construite depuis ce dossier (`output: "standalone"`), port 8080.

## Repères

- `lib/queries.ts` : toutes les requêtes SQL ; `lib/game.ts` : équipes, joueurs, rangs, formats.
- Face-à-face : `app/[lang]/h2h/[a]/[b]` (`getHeadToHead`), ouvert depuis la section « Adversaires » du profil
  (`getOpponents`) ou « Comparer avec… » (`PlayerSearch compareWith`). Pas indexé (`robots: noindex`).
- Têtes : `match_events.head` (NULL avant la 3.1) ; profil (« Buts de la tête »), fil du match, carte des tirs
  (cercle blanc), face-à-face.
- `lib/release.ts` : version, taille et téléchargements lus sur l'API GitHub (gardés 1 h en mémoire). Le bouton Android
  lit la dernière Release de `PetSoccerOnline/game` (dépôt privé, avec `GITHUB_TOKEN`) et `app/api/apk/route.ts`
  redirige vers l'adresse signée de l'asset : le fichier ne passe pas par ce serveur.
- Chaque page affiche une coquille statique et ses données en streaming dans un `<Suspense>`, après `connection()`
  (obligatoire avec Cache Components).
- Langues : français, anglais, polonais. Toutes les pages sont sous `app/[lang]/` (`/fr`, `/en`, `/pl`) ; `proxy.ts`
  redirige une adresse sans langue vers le cookie `lang`, sinon la langue du navigateur, sinon le français. Les textes
  sont à côté de leur composant (`const T = dict({ fr }, { en, pl })`, `lib/i18n.ts`) ; le vocabulaire du jeu (rangs,
  rôles, schémas, supers, types de match) est dans `lib/game.ts`. Langue : `getLang()` côté serveur (`lib/lang.ts`),
  `useLang()` côté client (`lib/use-lang.ts`).
- Logo : `public/img/logo-petsoccer.png` est produit par `mods/art/make_site_logo.py` ; « Online » est du texte SVG
  (`components/LogoOnline.tsx`).
