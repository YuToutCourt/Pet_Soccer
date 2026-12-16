# Nouvelles équipes : Panda et Tigre

Deux équipes ajoutées aux 12 d'origine. Depuis le 2026-12-04, chacune a son propre modèle 3D (`panda.3DA`,
`tygrys.3DA`), construit sur le squelette et les animations de l'ours et de la panthère (voir plus bas et
`3da-format.md`).

| Index | Équipe | Modèle | Textures | Stade à domicile | Voix du commentateur |
|---|---|---|---|---|---|
| 12 | Real Pandrid (`Panda`) | `panda.3da` (sur l'ours) | `panda_*`, `pandy*`, `T_Logo_Pandrid` | 6, gorilles (jungle) | ours |
| 13 | Borussia Tigermund (`Tiger`) | `tygrys.3da` (sur la panthère) | `tygrys_*`, `tygrysy*`, `T_Logo_Tigermund` | 8, panthères | panthère |

- **Disponibles d'office** en amical, en extra et en multi.
- **Championnats** : le format reste à 12 places (4 poules de 3, puis quarts, demies, finale). `Championships.DrawRoster`
  tire les 12 participants parmi les 14 équipes : l'équipe du joueur et l'adversaire prévu en finale sont toujours là,
  les 10 autres places sont tirées au sort. Panda et Tigre peuvent donc être choisis par le joueur ou apparaître comme adversaires.

## Code (`mods\java\`, marqué `// [mod]`)

| Classe | Changement |
|---|---|
| `EAnimals` | `_ANIMAL_PANDA = 12`, `_ANIMAL_TIGER = 13`, `_ANIMALS_COUNT = 14` ; tableaux de maillages, textures, noms ; `m_nCommentAnimal` + `GetCommentAnimal(n)` pour les tableaux de sons (12 entrées) |
| `ETeams` | `TeamData` des deux équipes, stats par défaut, `GetHomeField` 12 → 6, 13 → 8 |
| `ETeamLogos` | `_LOGO_PANDA`, `_LOGO_TIGER` |
| `AIPanda`, `AITiger` | copies d'`AIBear` / `AIPanther` ; dimensions de collision gardées (équilibre inchangé) |
| `SoccerModule.AddFootBaller` | classes `AIPanda` / `AITiger` (l'emplacement 12 pointait vers une classe `AI_` inexistante) |
| `MenuChooseTeam` | 14 entrées ; le `switch` de `OnOK` (stade = index d'équipe) remplacé par `GetHomeField` |
| `Championships` | `Reset` : 12 participants tirés parmi 14 (`DrawRoster`) ; `TeamRecord` passée en classe imbriquée `static` (artefact `this$0` de la décompilation), constructeurs inchangés en bytecode |
| `SoccerMenuShowObjectModule` | tableau de modèles du menu à 14 |
| `PlayerSave` | index ≥ 12 toujours disponible ; `settings.dat` garde ses 12 booléens (format inchangé) |
| `AIMatch` | `CommentTeam` / `CommentMissedShot` passent par `GetCommentAnimal` (accès directs à des tableaux de 12 dans `Commentator`) |
| `Watcher` | taille du public par animal (`switch` 0..11) : 12 = ours, 13 = panthère. Sans ça, `NullPointerException` dans `SetSkin` au chargement du stade, donc crash dès le lancement d'un match |

`AIPanda` et `AITiger` doivent aussi figurer dans `code_inf.pak` (index des classes créées par leur nom, voir
`architecture.md`) : `build.ps1` le régénère. Sans ça, plantage natif juste après `Addspecies ... AIFootballer.scr`.

Données : `texts.scr` (`&TeamPandas*&`, `&TeamTigers*&`), `team_stats.scr` (`Panda` 100/85/85, `Tiger` 90/90/100).

## Modèles 3D (générés : `mods\art\tda\make_animal_meshes.py`)

```
python mods\art\tda\make_animal_meshes.py   # maillages + peinture des têtes (mods\art\tda\heads\*_head.png)
python mods\art\make_team_textures.py        # textures de l'équipe, têtes peintes comprises
```

Corps du modèle source (os, animations, UV gardés) un peu déformé ; **tête refaite à neuf** (2026-12-04, la première
version déformée ressemblait trop à l'ours et à la panthère) : l'ancienne tête est retirée et remplacée par une
forme construite (`headgen.py` : ellipsoïdes fondus en une surface, oreilles et yeux en pièces à part, tout sur
`Bip01 Head`), avec son propre dépliage dans la zone de texture libérée par l'ancienne tête (moitiés gauche et droite
superposées) et une peinture cuite que `make_team_textures.py` pose sur les 12 textures de l'équipe. Les trois
niveaux de détail ont la même tête, plus ou moins fine. `panda.ini` / `tygrys.ini` = copies de `mis.ini` /
`pantera.ini`. Code : `EAnimals.m_sMeshName` (index 12 et 13).
- **Panda** (ours) : tête ronde descendue de 4,5 (cou plus court, ×1,45), museau court crème, nez noir, bouche en ω,
  taches noires en goutte, petits yeux brillants, oreilles rondes noires ; ventre rond, membres plus dodus.
- **Tigre** (panthère) : tête large à collerette de joues en touffes, coussinets et menton blancs, truffe rose,
  taches blanches au-dessus des yeux, yeux ambre en amande cerclés de noir, rayures du front, des tempes et des
  joues, oreilles en triangle arrondi (intérieur blanc, dos noir à tache blanche) ; cou ×3,2, bras ×1,5,
  cuisses et mollets ×1,45, queue ×2. Les yeux d'origine (`Oko_*`, pièces fixes) sont réduits à un point.
- Matériau des pièces neuves = celui de la peau (panthère : n° 1, le n° 0 est le sifflet). Le sifflet (`Gwizdek_0`)
  n'a pas été déplacé (pas de défaut visible sur l'arbitre Panda ou Tigre en jeu, 2026-12-16).

## Textures (générées, ne pas retoucher à la main)

```
python mods\art\make_team_textures.py   # maillots, gardien, public, arbitre, icônes de maillot
python mods\art\make_team_logos.py      # logos (réutilise make_rank_logos.py)
```

Par équipe : `_01.._05` (maillots), `_B01.._B05` (gardien), `_P` (public), `_S` (arbitre), en 512×512,
plus 5 icônes `Menu\TShirtsIcons` (256×128) et un logo 128×128. Les `.png` suffisent : le moteur n'exige pas de `.tex`.

### Dépliage UV de `mis.3da` (relevé en jeu)
Mesuré avec des textures « sondes » affichées sur le modèle du menu de choix d'équipe (grille 16×16 étiquetée,
puis grille fine sur la tête, puis pastilles de couleur aux emplacements candidats) :
- globes des yeux = coin haut-droit (x ≥ 400, y < 85) : les deux bosses sur le haut de la tête ;
- tour des yeux = zone ombrée vers (300-385, 20-115) ;
- oreilles = pièce ronde trouée posée sur le maillot (325-390, 245-305) ; leur base = petite bosse vers (279, 242) ;
- tête et visage = haut-centre ; dessus du museau vers (195-265, 20-90) ; museau à points vers (120-230, 110-170) ;
- maillot = centre (130-510, 200-400) ;
- bras et mains = colonne de gauche (x < 120) ; jambes et pieds = bande du bas (y ≥ 400) ;
- nez = boule noire du coin bas-droit.

Panda : fourrure (bleu clair) → blanc, ombré par la luminance ; noir sur les membres, les oreilles (forme prise sur
`mis_01`, où le maillot les détoure) et une tache à bord adouci autour des yeux.
Tigre : fourrure jaune → orange ; taches de la panthère rebouchées (composantes sombres entourées de fourrure) ;
rayures procédurales ; maillot 01 bleu → jaune (et son icône).
Panda : maillot 01 rouge → bleu (et son icône), le Panda n'ayant pas de maillot bleu.

### Refaire une sonde pour un autre modèle
Remplacer temporairement `game_dev\Data\Textures\Tshirts\<equipe>_01.png` par une grille étiquetée, passer le jeu en
fenêtré (`//Fullscreen()` dans `game_dev\Data\VideoSettings.scr`) et capturer l'écran de choix d'équipe.
Le jeu dessine son propre curseur, piloté par des mouvements **relatifs** de la souris (`SetCursorPos` ne le déplace pas).

## Limites
- Commentaires audio : les deux équipes reprennent les voix de l'ours et de la panthère (fichiers absents de l'installation de toute façon).
- Arbitre (2026-12-16, #14) : les 16 animaux. `EAnimals.SelectReferee` tire une nouvelle équipe 40 fois sur 170 (10 chacune, sauf si elle joue), sinon le tirage d'origine ; classes `AIPandaReferee`, `AITigerReferee`, `AIPenguinReferee`, `AIElephantReferee` (collision des joueurs). Le public, lui, prend l'espèce des deux équipes en jeu (`Watcher.GetRandomSpecies`, textures `_P`).
- Écran de démo (`MenuMain.StartDemo`) et touches de debug `[` / `]` : les 16 équipes (2026-12-16, #14).
- Les dimensions de collision (`vMeshExtents`) restent celles de l'ours et de la panthère, même si le Panda est plus
  rond et le Tigre plus massif : la taille du modèle pèse beaucoup sur les arrêts (méta, `meta.md`).

## 3.0 : Pingouin et Éléphant (2026-12-12)

Indices 14 (`Penguin`, « Pingu Saint-Germain ») et 15 (`Elephant`, « Juvelephantus ») ; `_ANIMALS_COUNT = 16`.
Même méthode que Panda et Tigre ; en plus de la table ci-dessus :

| Où | Changement |
|---|---|
| `EAnimals` | maillages `pingwin.3da` / `slon.3da`, textures `pingwin_*` / `slon_*`, icônes `pingwiny0n` / `slonie0n` ; voix : poule (2) et taureau (1) |
| `AIPenguin`, `AIElephant` | copies d'`AIChicken` / `AIBull` ; collision 52 × 66 × 52 (petit) et 108 × 92 × 108 (gros) |
| `Watcher` | public : 14 = poule, 15 = taureau |
| `ETeams` | `GetHomeField` 14 → 0 (stade des ours), 15 → 5 (stade des girafes) ; tableaux de stats à 16 |
| `MenuLeague`, `ModOnlineLeague` | classement à 16 lignes, ligue en ligne à 16 joueurs (deux colonnes de 8) |
| `ModDiscord` | logos `pingusg`, `juvelephantus` (à envoyer sur le portail Discord) |
| serveur | `leagues.ANIMALS = 16`, `team_rules.ANIMALS`, tests (`RATINGS` à 16) |
| site, bot | `web/lib/game.ts`, `discord_bot/texts.py` |

Modèles : `make_animal_meshes.py <dossier> pingwin slon`. Pingouin = squelette de la poule (`kurczak.3DA`), tête
ronde noire à joues blanches, bec orange, taches jaunes, ailerons noirs, ventre blanc. Éléphant = squelette du
taureau (`Byk.3DA`, anneaux du nez retirés), oreilles rondes roses (ellipsoïdes plats paramétriques, `flat=True`),
défenses, trompe enroulée, peau grise. Le gorille était trop déformé par ses matrices de pose (écart jusqu'à 17,7).
Textures : `make_team_textures.py` (`new_teams()`), maillot seulement sur la zone `KIT_BONES`. Logos :
`make_team_logos.py`.

Retouches du 2026-12-14 (l'utilisateur : « le maillot du pingouin lui va pas, c'est mal formé ») :
- Pingouin : le tronc n'est plus épaissi os par os (cône sur un cou de poule) mais projeté sur un œuf lisse
  (`penguin_egg`, profil `EGG_Y`/`EGG_R`) ; cou fondu dans le corps, tête descendue de 2,5 (`G_DROP`), restes de la
  tête de poule rentrés dans l'œuf ; ailerons plats dans le bon sens (larges de profil), un peu raccourcis et
  écartés du corps.
- Peinture du corps cuite sur la forme déformée (avant : sur la poule et le taureau d'origine) et sur les trois
  niveaux de détail : les texels que seul un niveau grossier utilise gardaient le rouge du taureau.
- `repaint_skin` : le noir d'origine n'est gardé qu'à 3 texels au plus du maillot (contour) ; les grandes ombres
  noires du taureau sont repeintes en gris. Fourrure rouge sombre du taureau détectée dès v > 0,04.

Test sans souris : `ChooseTeamTest(14)` + `NetAuto(3)` dans debugconf ouvre l'écran de choix sur cette équipe ;
`MetaMatch(14,0,15,0,8)` joue un match IA contre IA.
