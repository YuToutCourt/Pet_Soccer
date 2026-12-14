# Tests et intégration continue

Chaque service a ses tests, rangés par type. La CI (GitHub Actions, `.github/workflows/`) lance chaque famille dans
un job à part : un échec n'en cache pas un autre.

| Service | Unitaires | Intégration (Postgres) | Fonctionnels / navigateur |
|---|---|---|---|
| Serveur de jeu (`server/`) | `tests/unit` : protocole, salons, ligues (comparées à `ModLeague.java`), règles d'équipe, fichiers du jeu, Elo, limites par IP | `tests/integration` : `store.py` et `seed_demo.py` sur une vraie base | `tests/functional` : `server.py` lancé, faux jeux qui parlent le vrai protocole (salons, partie rapide, Elo, forfaits, ligue en ligne, anti-triche, redémarrage) |
| Bot Discord (`discord_bot/`) | `tests/unit` : textes des trois langues, embeds, commandes et résultats postés, sans jeton ni Discord | `tests/integration` : `data.py` sur une base remplie par `server/store.py` | |
| Site (`web/`) | `tests/unit` (Vitest) : `lib/` (i18n, jeu, ligues, téléchargement, version), `proxy.ts`, `/api/download` | `tests/integration` (Vitest) : toutes les requêtes de `lib/queries.ts`, `/api/players`, `/api/status` | `e2e` (Playwright) : toutes les pages en `/fr`, `/en`, `/pl` sur le build de production et la base de démonstration |
| Mod (`mods/`) | `tests` : `check_texts.py` (textes des trois langues, polices, clés utilisées par le Java et les menus) | | |

## Base de test

Les tests d'intégration et fonctionnels utilisent une base Postgres **de test** : jamais celle des joueurs. Son nom
doit contenir « test » (`server/testdb.py` refuse sinon), et elle est vidée à chaque lancement.

```sh
docker compose up -d postgres      # le Postgres de docker-compose.yml, port 54320 (mot de passe dans .env)
```

Adresse : `TEST_DATABASE_URL`, par défaut `postgresql://pet-soccer:$POSTGRES_PASSWORD@127.0.0.1:54320/pet_soccer_test`
(`POSTGRES_PASSWORD` vaut `toor` s'il n'est pas défini). Les e2e du site ont leur propre base, `E2E_DATABASE_URL`, par
défaut `pet_soccer_e2e_test` sur le même Postgres.

Sans base joignable, ces tests sont **sautés** (avec un message) ; avec `REQUIRE_DB=1` (la CI), ils **échouent**.

## Serveur de jeu

```sh
cd server
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest                      # tout
python -m pytest tests/unit           # sans base ni réseau
python -m pytest tests/integration    # store.py sur la base de test
python -m pytest tests/functional     # server.py lancé sur un port libre, environ 2 min
```

`tests/unit/test_league.py` compile `mods/java/ModLeague.java` avec un JDK (`tools/jdk8`, `JAVA_HOME` ou `javac` du
PATH) pour comparer les ligues du jeu et du serveur ; sans JDK, ce test est sauté. En cas d'échec d'un test
fonctionnel, le journal du serveur est affiché.

## Bot Discord

```sh
cd discord_bot
pip install -r requirements.txt -r requirements-dev.txt -r ../server/requirements.txt
python -m pytest tests/unit           # sans jeton ni connexion à Discord
python -m pytest tests/integration    # data.py sur la base de test
```

Les tests unitaires vérifient aussi que les équipes, joueurs, rangs et le vocabulaire de `texts.py` sont les mêmes
que ceux de `web/lib/game.ts`.

## Site

Node 22 et Python (avec `psycopg`, `pip install -r server/requirements.txt`) : les données de test sont écrites par le
code du serveur de jeu. `PYTHON` choisit l'interpréteur (`python3` par défaut).

```sh
cd web
npm ci
npm test                              # unitaires (Vitest)
npm run test:integration              # requêtes et routes sur la base de test (tests/fixtures/fill_db.py)
npx playwright install chromium       # une fois
npm run build && npm run test:e2e     # navigateur, sur le serveur standalone du build
npm run lint && npm run typecheck
```

Les e2e remplissent `E2E_DATABASE_URL` avec `e2e/seed.py` (`server/seed_demo.py`, plus une ligue finie et une ligue
en cours), puis font tourner de faux matchs en direct pendant les tests (`e2e/seed.py --live`). Rapport :
`npx playwright show-report`. `E2E_NO_SEED=1` garde la base telle quelle (relancer plus vite).

## Mod

```sh
cd mods
python -m pytest
```

`check_texts.py` attend des textes en CRLF, ce que donne une extraction sous Windows ; le test les remet en CRLF dans
un dossier temporaire avant le contrôle, pour tourner aussi sous Linux.

Non testé en CI, faute de pouvoir le faire sous Linux sans le jeu :

- la compilation du mod complet (`mods/build.ps1`) : il faut `code.pak` et le JRE du jeu (non versionnés), et
  PowerShell ; seule `ModLeague.java` est compilée, par `test_league.py` ;
- l'installeur (`mods/installer/test_installer.py`) : il lance `install.ps1` avec Windows PowerShell sur une copie
  de `game_pristine` et le paquet `build/PetSoccerMod.zip` ;
- `mods/online-test.ps1` : deux vrais jeux qui se connectent au serveur.

## Vérification du code

```sh
pip install ruff==0.17.7
ruff check .                                                                   # tout le Python
ruff check --select F server/tests discord_bot/tests mods/tests web/tests web/e2e   # les tests, plus strict
```

## Workflows de la CI

| Workflow | Jobs |
|---|---|
| Qualité (`quality.yml`) | ruff ; ESLint, TypeScript et build de production du site |
| Tests (`tests.yml`) | serveur (unitaires avec JDK 8, intégration, fonctionnels), bot (unitaires, intégration), site (unitaires, intégration, Playwright avec rapport en artefact si échec), mod |
| Sécurité (`security.yml`) | CodeQL (Python, TypeScript, workflows), `npm audit` et `pip-audit` ; chaque lundi en plus |
| Images Docker (`docker.yml`) | build des trois images (sans les tests dedans), puis la pile `docker compose` : le site répond et voit le statut écrit par le serveur de jeu |
| Conflits (`merge-conflicts.yml`) | étiquette « merge conflict » sur les pull requests à rebaser |
| Workflows (`workflows.yml`) | actionlint et zizmor sur les workflows eux-mêmes |

Les dépendances (pip, npm, actions, images Docker) sont mises à jour par Dependabot (`.github/dependabot.yml`).
