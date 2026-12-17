# Tournoi en ligne (2026-12-14)

16 joueurs humains, 4 poules de 4, puis les deux premiers de chaque poule en quarts, demies et finale. Pas d'IA :
chaque match oppose deux joueurs. L'équipe n'est pas attachée au joueur : il choisit la sienne avant chaque match.
Uniquement en ligne, gardé par le serveur comme la ligue en ligne (`notes/online-league.md`), dont il reprend le
fonctionnement des matchs entre amis.

## Règles choisies par l'utilisateur (2026-12-14)

| Sujet | Choix |
|---|---|
| Format | 4 poules de 4 (3 matchs chacun), puis top 2 → quarts, demies, finale |
| Lancement | Seulement quand les 16 places sont prises |
| Rythme | En direct (une soirée) : délai court par tour, choisi par le créateur (10, 15, 20 par défaut, 30, 45 min, aucun) |
| Équipes | Entièrement libres à chaque match, même l'équipe de l'adversaire (deux tenues) |
| Elo | Chaque match est une partie classée : Elo en ligne, forfait si on quitte en cours |

Choix pris par défaut (à confirmer par l'utilisateur) :
- Poules tirées par **chapeaux d'Elo en ligne** : les 4 meilleurs dans 4 poules différentes, etc.
- Poules : 3 points la victoire, 1 le nul ; égalité : points, différence, buts marqués, puis les mêmes critères entre
  les seuls joueurs à égalité, puis un tirage au sort fait au départ.
- Tableau : 1A-2B, 1C-2D, 1B-2A, 1D-2C (les deux premiers d'une poule ne se croisent qu'en finale). But en or ; un
  match nul (interrompu) est à rejouer. Pas de petite finale.
- Un tour à la fois : le suivant s'ouvre quand tous les matchs du tour sont tranchés.
- **Délai dépassé** : un match pas joué est perdu 3-0 par celui qui n'a pas cliqué « jouer » pendant le tour.
  Aucun des deux, ou les deux : forfait des deux (en poule : défaite des deux, 0-0, pas de point ; dans le tableau :
  le mieux classé en poule passe). Un match en cours dans un salon est épargné.
- Le créateur peut **passer** le tour (mêmes règles que le délai) et **déclarer forfait** un joueur (clic sur son
  nom). Un joueur qui quitte ou est déclaré forfait perd tous ses matchs suivants 3-0.
- Le premier nommé du match est l'hôte (il simule le match, son stade est tiré au hasard comme en partie classée).
- Créateur parti avant le départ : le tournoi est fermé. Après : un autre joueur devient créateur.
- Un tournoi fini reste visible 24 h.

## Serveur

| Fichier | Rôle |
|---|---|
| `server\cup.py` | Logique seule : tirage, calendrier des poules, classement, tableau, forfaits, délais. |
| `server\cups.py` | Les tournois : commandes, délais, ce que voit chacun, base (table `cups`, une ligne JSON par tournoi). |
| `server\rooms.py` | `Lobby.cup_play` (salon classé entre les deux joueurs), `Room.cup`, `settle` passe le score au tournoi ; genre `cup` dans `matches` et `live_matches`. |
| `server\protocol.py` | `PKT_CUP` (31), `PKT_CUP_INFO` (38), `CP_*`, `LGE_NOT_FULL` (12), `INFO_CUP` (8), `LIVE_CUP` (2). |
| `server\tests\unit\test_cup.py` | Logique : 3000 tournois au hasard de 4, 8 et 16 joueurs, cas choisis, paquet relu. |
| `server\tests\functional\test_server.py` | « tournoi en ligne », « tournoi gardé » : tournoi à 4 par le réseau (salons, délais, passer, finale nulle rejouée, base). |

Options : `--cup-size` (16 ; 4 ou 8 pour les tests : 1 ou 2 poules, finale ou demies directement), `--cup-code`
(code imposé), `--cup-minute` (secondes par minute de délai).

### Paquets

`PKT_CUP` (jeu → serveur) : en-tête des paquets de salon, commande (octet), puis la suite. Redite jusqu'à la réponse.

| Commande | Suite | Rôle |
|---|---|---|
| 0 `CP_SYNC` | — | Je regarde mon tournoi (une fois par seconde devant l'écran) |
| 1 `CP_CREATE` | délai (int, minutes), mi-temps (octet) | Crée un tournoi (code de 4 lettres) |
| 2 `CP_JOIN` | code | Entre (code vide : le dernier tournoi ouvert) |
| 3 `CP_START` | — | Le créateur lance (tournoi complet, sinon `LGE_NOT_FULL`) |
| 4 `CP_LEAVE` | — | Sort ; après le départ, ses matchs sont perdus par forfait |
| 5 `CP_PLAY` | clé (int) | J'attends l'adversaire (3 fois par seconde) ; compte aussi comme « présent » pour le délai |
| 6 `CP_SKIP` | — | Le créateur ferme le tour |
| 7 `CP_FORFEIT` | index du joueur (octet) | Le créateur déclare forfait un joueur |

`PKT_CUP_INFO` : numéro, issue (`LGE_*` de la ligue), présent, puis code, drapeaux (`LGF_*`), version, délai, mi-temps,
taille, secondes avant la fin du délai (-1), tour (255 avant le départ), nombre de tours, poules, mon index, ma clé
(short, -1), champion ; les joueurs (nom, drapeaux `LGM_*`, poule, place, joués, gagnés, nuls, perdus, pour, contre,
points) ; les matchs (A, B, buts de A, de B, état, tour, poule, vainqueur d'un double forfait ; 255 = aucun). Tout le
tournoi à chaque réponse : environ 600 octets à 16.

**Clé d'un match** : son index dans la liste des matchs (0 à 23 : poules, 24 à 30 : tableau).

## Jeu

| Classe | Rôle |
|---|---|
| `ModOnlineCup` | Dialogue avec le serveur, mon tournoi, l'attente de l'adversaire et le salon du match. |
| `MenuOnlineCup` | Écran 27 (`_UI_ONLINE_CUP`), `OnlineCup*.scr` généré par `mods/ui/make_online_league_scr.py` (même écran que la ligue, plus `ID_ACTION4`). |
| Branchements | `MenuOnline` (bouton `ID_HOME_CUP` du cadre « plus », `make_online_scr.py`), `ModLobby` (`m_bCupRoom`, paquet 38, `Frame`, `GetHalfSeconds`, `BeginMatch`), `SoccerMainMenuModule` (écran 27, retour après le match), `Match` (but en or dans le tableau), `MenuChooseTeam(Colors)` (retour au tournoi quand `m_bPickTeam`). |

- Le salon d'un match de tournoi porte `INFO_LEAGUE | INFO_CUP` : le jeu le traite comme un salon de ligue (prêt
  d'office, pas de compte à rebours, quitté depuis l'écran « en ligne ») ; `m_bCupRoom` choisit le retour à l'écran
  du tournoi, la durée des mi-temps et le but en or.
- L'équipe du match est celle de `ModLobby.m_nMyAnimal` / `m_nMyClothes` au moment où le salon s'ouvre (« équipe » de
  l'écran du tournoi, grisé pendant l'attente).
- Écran lancé : « poules » / « tableau » change le cadre de droite. Poules : A et B à gauche, C et D à droite,
  « A1 Lucas » puis « 6 pts +3 » (qualifiés en vert une fois les poules finies). Tableau : chaque match sur deux
  lignes (nom, score ou « forf. »), quarts à gauche, demies et finale à droite, le champion en bas ; pendant les
  poules, le premier tour annonce les places actuelles (« 1A Lucas ») en gris clair. Le tableau s'affiche de lui-même
  quand il commence.
- « passer » (créateur) prend la place de la ligne du délai, cachée une fois le tournoi lancé.

### Test sans souris

`NetAuto(8)` crée le tournoi et le lance à `NetMatches(n)` joueurs ; `NetAuto(9)` le rejoint (`NetCode`). Chaque jeu
clique « jouer » sur ses matchs (4 au plus, une autre équipe à chaque fois), `NetBot(1)` joue le match.
Essai du 2026-12-14 : serveur `--cup-size 4 --cup-code TEST`, deux jeux (`game_dev_cup`, `game_dev_cup2`, construits
par `build.ps1 -Out`) et deux faux joueurs Python qui complètent le tournoi puis le quittent.

## Site (2026-12-14)

- Menu « Compétitions » (déroulant à partir de sm, à plat sur téléphone) : Ligues, Tournois (`components/NavLinks.tsx`).
- `/tournois` : la liste (en inscription, en cours avec le premier de chaque poule, finis avec le champion) ;
  `/tournois/[id]` : tableau (quarts, demies, finale ; pendant les poules, les places qui y mènent « 1A Nom »), poules,
  matchs par tour avec les équipes jouées et le lien vers la fiche du match. Rechargement toutes les 15 s tant qu'il
  est en cours.
- Données : table `cups` ; le serveur y ajoute `table` (classement de chaque poule déjà départagé, `Cups.save`), le site
  ne refait pas les critères. Un match de tournoi est dans `matches` avec `kind = 'cup'`, `league_id` = numéro du
  tournoi, `league_key` = clé du match (la ligue filtre donc sur `kind = 'league'`). Genre « Tournoi » dans les filtres.
- `seed_demo.py` crée trois tournois (fini, en finale, en inscription) par la vraie logique de `cups.py`.

## Reste à faire

- Validation en jeu par l'utilisateur (vrais menus, souris, 640 et 1024).
- Le bot Discord n'annonce pas les tournois.
