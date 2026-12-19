# Stades des 4 nouvelles équipes (2026-12-17)

Demande (todo.md) : « 4 news terrains ». Choix de l'utilisateur : un stade à domicile pour Panda (12), Tigre (13),
Pingouin (14) et Éléphant (15), fait avec les décors existants (aucun nouveau `.3DA`).

| Équipe | Niveau | Dossier | Map de base | Ciel | Thème |
|---|---|---|---|---|---|
| Panda 12 | 21 | `Pand` | Zaby | NieboZachod | jardin zen : sable → gravier ratissé, eau jade, pétales, bancs, rochers |
| Tigre 13 | 22 | `Tygrys` | Goryle | NieboUpal | jungle : chemin de terre autour du terrain, boue, palmiers, champignons |
| Pingouin 14 | 23 | `PingwinyLody` | Niedzwiedzie | NieboZorza | banquise : glace fissurée, trous d'eau, igloos, congères, bonshommes de neige |
| Éléphant 15 | 24 | `Slonie` | Zyrafy | NieboPustynia | savane : terre rouge, point d'eau (relief aplani), jeep, tente, puits |

## Génération (`mods/art/maps/`)

    py mods\art\maps\make_stadiums.py [dossier d'aperçus] [panda tiger penguin elephant]

- `mapfile.py` : le `.map` est un arbre de blocs (id u16, taille u32, contenu). Les 18 maps d'origine se relisent et
  se réécrivent à l'identique (`py mapfile.py`).
- `make_stadiums.py` part de `game_pristine\Data\Levels\<base>` et écrit `mods\data\Data\Levels\<dossier>\` :
  - le dossier a **le même nombre de lettres** que la map de base : tous les chemins internes
    (`.\Data\Levels\<base>\PS_C_<base>.png`...) se remplacent sur place, sans changer la taille d'aucun bloc ;
  - ciel : tampon fixe de 0x390 octets (bloc 11, chaîne à zéro final, des restes d'anciens noms traînent après) ;
  - couche d'arbres (bloc 5203 dans le bloc du terrain) : chemins des maillages remplacés (sapins → congères/igloos,
    grand arbre → palmier). Les positions et échelles des instances ne changent pas ;
  - objets (blocs 3 de premier niveau) retirés ou greffés depuis une autre map d'origine : bloc copié, nouveau numéro
    (bloc 20), nom (bloc 22), lightmap recopiée sous le nouveau numéro (`LMaps\<maillage>_<numéro>.cmp`), y posé sur le
    relief (`PS_H[z][x] / 255 × échelle`, l'échelle suit `15000.0` après le chemin de PS_H). `size=` donne l'échelle
    absolue : sans elle l'objet garde celle de sa map d'origine, souvent prévue pour être loin (bonhomme de neige 3,0) ;
  - **rien côté caméra** (x plus petit que le terrain) : un objet y masque le jeu (voir `clear_view.py`). Les ajouts
    vont du côté du fond (x élevés) ou derrière les buts.
- `paint_stadiums.py` repeint le sol : PS_C (couleur 1024², pixel = (x, z) × 1024 / 15000), PS_S (ombres 256²,
  127 = ombre, 255 = clair), horizon 4x4 (couleur moyenne du bord), PS_H recopié (aplani sous la mare des Éléphants).
  Le terrain et une marge de 220 unités restent ceux de la base. Les ombres des sapins sont cuites dans PS_C et PS_S :
  pour la banquise elles sont retirées (moyennes fréquences de PS_C, 88 % de PS_S). Pas de `.tex` : les `.png` suffisent.

## Code

- `CoreLogic` : `_LEVELS_COUNT` 25, niveaux 21-24 dans `sLevelFileNames` / `sLevelNames` / `sLevelMusic` (panda,
  panthers, bears, elephant) / `sLevelLoopSounds`. `sLevelMusic` d'origine avait un 7e `extra.ogg` en trop (case 21) :
  les musiques des stades étaient décalées d'un cran (Panda → extra), corrigé le 2026-12-17. `panda.ogg` (Suno) est
  dans `mods\data\Data\Music` : Vorbis 22 050 Hz comme les autres, gain amené à -10 LUFS (frogs -9,9). `elephant.ogg`
  (2026-12-17) = INTRO + OUTRO de Pet Racer mélangés en boucle de 120 s, fait par `mods\art\music\elephant_racer.py`
  (validé par l'utilisateur). Choix définitif du 2026-12-17 : Panda garde `panda.ogg` (Suno), Tigre garde `panthers.ogg`,
  Pingouin garde `bears.ogg`. `IsExtraLevel` = 15..20 seulement (sinon un match au stade 21+ serait
  pris pour un terrain bonus, et `MenuChooseTeam` garderait le stade). `ModStats` passe par `IsExtraLevel`.
- `ETeams.GetHomeField` : 12 → 21, 13 → 22, 14 → 23, 15 → 24 (avant : 6, 8, 0, 5).
- `ModStadiums.WeatherLevel` : la météo (`Match.MakeWeatherEvents`) et le commentaire sur le temps
  (`AIMatch.ChooseWeatherComment`) sont ceux de la map de base (pluie des Grenouilles pour le Panda, neige des Ours
  pour le Pingouin...). Le commentaire d'avant-match des niveaux ≥ 15 est générique (`Commentator.StartTheMatch`).
- `SoccerGame.NextLevel` / `PreviousLevel` (touches de debug) : sautent 12-14 et enroulent sur `_LEVELS_COUNT`.
- En ligne : un stade est désigné par le **numéro de l'équipe** à qui il appartient (0-15), dans les paquets, le
  tirage au hasard et la base du serveur ; `ModStadiums.OnlineLevel` le traduit en niveau dans `ModLobby.BeginMatch`.
  `ModLobby._LEVELS` = 16. `ModNet._MOD_VERSION` 21 : un jeu 3.4 ne peut pas charger les stades 12-15.

## Tests

- Match méta (`MetaMatch(14, 0, 3, 0, 8)` dans `debugconf.scr`) sur chaque stade dans `build\stadiums` : la map se
  charge, aucune exception dans `crash.log`, captures vérifiées (2026-12-17). Reste à valider en jeu par
  l'utilisateur (rendu en mouvement, météo, éclairage des objets greffés).

## Refonte avec des objets neufs (2026-12-17, après-midi) — passation

Retour de l'utilisateur sur la première version : « panda = terrain des grenouilles, pingu = l'ours, tigre = gorille,
éléphant un peu différent ». Il veut des modèles 3D neufs et un terrain de base modifié. Décisions :
- objets 3D **générés par script** (pas modélisés à la main), contrôlés dans Blender (`D:\Blender\blender.exe`) ;
- prototype sur le Panda, **validé par l'utilisateur** (« oui go faire comme ça ») ;
- **reste à faire de la même façon : Tigre (Goryle), Pingouin (Niedzwiedzie), Éléphant (Zyrafy)**.

### Ce qui est fait (Panda, niveau 21, dossier `Pand`)
- `meshkit.py` : fabrique d'objets de décor. `Mesh` (tri, quad, box, tube, blob, card), `Region` (case d'une
  texture), `write_3da` (part de `Lawka.3DA` : un nœud fixe, transformations identité, Y en haut ; plusieurs
  matériaux possibles), `write_cmp` (éclairage cuit par coin de face).
- `panda_props.py` : atlas `PandaDecor.png` (512², 4x4 cases opaques), `PandaFeuilles.png` (feuillage à
  transparence : cartes double face), `PandaKwiatki.png` (fleurs des touffes d'herbe recolorées) ; 11 objets
  `Panda*.3DA` dans `mods\data\Data\Meshes\Objects`. `py panda_props.py <dossier>` exporte aussi des `.obj`.
- `render_props.py` : planche Blender des `.obj` :
  `D:\Blender\blender.exe -b --python mods\art\maps\render_props.py -- <dossier .obj> <image.png>`.
- `stadium_panda.py` : `edit(b)` (relief, retrait de tous les décors d'origine, objets neufs, forêt, touffes) et
  `paint(spec, b, aperçus)` (PS_C, PS_S, PS_H, horizon). Branché dans `SPECS` de `make_stadiums.py` par
  `edit=stadium_panda.edit, paint=stadium_panda.paint`.
- `ModStadiums.WeatherLevel` : le 21 n'a plus de météo (plus la pluie des Grenouilles).
- Testé en match démo dans `build\stadiums` (captures OK, ~210 i/s). Rien n'est commité.

### Formats appris (tous gérés par `Builder` dans `make_stadiums.py`)
- **Relief** : bloc 2000, le float après `15000.0` qui suit le chemin de PS_H = échelle (700 à 1500 selon les maps
  d'origine) → `set_height_scale`. Pixel PS_H (i, j) = (z, x) × 128 / 15000. Garder **exactement** la hauteur du
  terrain de jeu (Zaby : pixel 98 à l'échelle 750 = 49 à 1500 = 288,2).
- **Eau** : bloc 26, float à l'octet 8 = niveau (Zaby 280) ; plan sur toute la map, visible là où le sol est plus
  bas → `set_water`. Un étang = une cuvette dans PS_H.
- **Forêt** (bloc 12) : en-tête 32 octets (grille 8x8 de cases de 2000), puis par case `u32 n` + n × 80 octets
  (matrice 16 floats lignes = axes + position avec y absolu, `u32` index de maillage, `f` rayon englobant, `f` teinte,
  `u32 0`), puis **la liste des maillages réellement chargés** : `u32 9` + 9 × (128 octets de chemin + `u32 type`,
  `f`) ; 0-2 = textures des touffes, 3-8 = maillages des instances. → `set_vegetation(meshes, instances)` (6
  maillages, instances `(emplacement 0..5, x, z, yaw, échelle, teinte)`). **Le bloc 5203 n'est qu'un réglage
  d'éditeur** : l'ancien `tree_meshes` (Pingouin, Tigre) n'avait aucun effet, d'où leur ressemblance avec la base.
- **Touffes d'herbe** (bloc 18) : 64 cases `f ymin, f ymax, 3 × u16` (une par texture) puis 24 octets par touffe
  (`x y z w h` + RVB + 0). Les y sont absolus → `update_grass_sprites(keep)` les recale sur le relief neuf et retire
  celles où `keep(x, z)` est faux. Textures : `replace_in_blocks((18, 12, 5203), ancien, nouveau)`.
- **Objet neuf** : `add_new(nom, mesh, x, z, yaw, size, y=None, dy=0)` clone un objet `Lawka` (Kurczaki), change le
  chemin `MeshName`, la matrice (`Obj.place`) et écrit `LMaps\<nom>_<numéro>.cmp` dans `finish()`.
- **.cmp** : `"CMP_"`, `u32 0x100`, nom, `u32 numéro, 1, 0, 1, F`, puis F × (`u32 0, 0, face`, 3 × RVB). **0x80 est
  sombre** : on éclaire vers 0xC0-0xFF (`light_values(..., base=245)`). Rochers sombres = texture trop foncée.
- Pas besoin de `.colmap`, `.bbd` ni `.tex` (testé : chargé sans erreur, arbres neufs visibles de loin).

- **Liste des maillages de la forêt** : sa longueur varie (Zaby 9, Goryle 7 = 3 textures + 4 maillages, Niedzwiedzie 2
  maillages, Zyrafy 2 textures). `set_vegetation` garde les textures et met les maillages à la suite (autant qu'on
  veut : 9 pour le Tigre). **Le bloc 30** (voisin du bloc 12 dans le bloc 8) a 32 octets par entrée de cette liste
  ((3,3,3,3,5,5,5,5) pour une texture, zéros pour un maillage) : s'il ne suit pas, le jeu reste bloqué au chargement
  (`nie ma pilki na boisku` dans crash.log : la mémoire est écrasée). `set_vegetation` le met à jour.
- **Collisions de la couche d'arbres** : les joueurs ne traversent pas ses instances. Chez les Gorilles, les points
  de départ (entrée des joueurs) sont jusqu'à 1450 unités hors du terrain côté caméra : des fougères y bloquaient
  l'entrée. `Builder.entry_zone()` / `in_entry()` : `set_vegetation` ne pose rien dans le rectangle des points de
  départ hors du terrain et le couloir jusqu'au terrain.
- **Eau (à vérifier)** : dans le bloc 26, les floats sont alignés sur 2 (15000 à l'octet 14) ; le niveau 280 de Zaby
  est à l'octet **6**, pas 8. `set_water` écrit à 8 : sur le Panda le niveau lu serait 0 (l'étang n'est peut-être
  que peint). Goryle/Zyrafy ont le terrain au niveau 0 : pas d'eau possible sous le terrain, d'où des objets d'eau.
- **Limite d'objets** : pas de limite à ~100 constatée (le blocage venait du bloc 30), mais rochers et buissons du
  Tigre sont dans la forêt (emplacements 6-8) plutôt qu'en objets.

### Tigre (niveau 22, dossier `Tygrys`, base Goryle) — fait le 2026-12-17, à valider
- `tiger_props.py` (atlas `TigreDecor.png`, feuillage `TigreFeuilles.png` en 4 quarts : feuilles, fougère, bananier,
  lianes ; 17 objets `Tigre*.3DA`) et `stadium_tiger.py` (relief à l'échelle 1600, falaises de 1300 sur trois côtés,
  avancée de la falaise avec cascade + bassin côté zmin, temple à degrés au milieu du fond, portique et 2 statues
  près de la touche, colonnade le long de la touche, sanctuaire au tigre doré côté zmax, statues derrière les buts).
- Météo : `WeatherLevel(22)` = 6 (Gorilles : pas de météo), inchangé.

### Méthode à suivre pour chaque stade restant
1. Lire `stadium_panda.py` et en faire `stadium_<clé>.py` (même structure) ; un module d'objets `<clé>_props.py`
   (copier `panda_props.py` : atlas + feuillage + `PROPS`), noms de fichiers préfixés (`Tigre*`, `Pingouin*`,
   `Elephant*`) pour ne pas écraser ceux du Panda.
2. Repère : caméra côté x petits, terrain le long de z. On voit surtout la bande x ∈ [xmax, xmax + 3000] et, près des
   buts, derrière les lignes de but. **Rien de haut côté caméra** (x < xmin). Les grands objets au fond.
3. Retirer **tous** les décors d'origine (`b.remove(lambda o: True)`), refaire la forêt avec 6 maillages neufs (ou
   `trawa.3DA` du jeu pour l'herbe), recaler les touffes, recolorer leurs fleurs si elles font « map d'origine ».
4. Contrôler les objets dans Blender, puis en jeu.
5. Météo : décider si celle de la base va (`ModStadiums.WeatherLevel`). Neige des Ours pour le Pingouin : oui.
6. Idées données à l'utilisateur (à affiner) :
   - **Tigre** : gorge de jungle avec falaises (relief), ruines de temple en pierre (escaliers, statues de tigre,
     colonnes moussues), lianes, fougères géantes, cascade ou bassin, brume ; pas les palmiers des Gorilles ;
   - **Pingouin** : grande plaine de glace au bord de la mer (eau à la place de la forêt), icebergs, blocs de
     banquise, colonie de rochers, phare ou station polaire, plus aucun sapin ;
   - **Éléphant** : savane plate avec un kopje (rocher isolé), baobabs, acacias en parasol, termitières, point d'eau,
     herbes hautes dorées.

### Tests
- `mods\build.ps1 -Out build\stadiums` (PATH : `$env:LOCALAPPDATA\Python\bin` en tête), puis dans
  `build\stadiums\debugconf.scr` : déclarations `!MetaMatch(i,i,i,i,i)`, `!MetaHalf(i)`, `!MetaSpeed(f)` et
  `MetaMatch(<équipe>,0,3,0,8)`, `MetaHalf(120)`, `MetaSpeed(1.0)` ; lancer `build\stadiums\PetSoccer.exe`,
  captures par PrintWindow (le processus est `PetSoccer.bum`), ne fermer que son propre jeu, remettre ensuite
  `debugconf.scr` de `mods\data`.
- Équipes : 12 Panda, 13 Tigre, 14 Pingouin, 15 Éléphant. game_dev est partagé avec d'autres sessions : ne pas y
  compiler sans vérifier qu'aucun jeu de game_dev ne tourne et prévenir.

## Pingouin (PingwinyLody, base Niedzwiedzie) — 2026-12-17

- `stadium_penguin.py` + `penguin_props.py` (atlas `PingouinDecor.png`). Terrain des Ours à 6,27 (pixel 2, échelle 800) : pas d'eau du moteur, la mer est un plan objet (`PingouinMer`, SEA_Y 40).
- Ombres de sapins cuites dans la texture de base : retirées par passe-haut (`c0 - blur10 + blur60`), ombre ramenée à 12 %.
- Piège : peindre le fond marin avec `Hn < 2` (et non 10), sinon le terrain à 6,27 est peint en bleu.
- Pas de congère côté caméra quand le terrain en est proche. WeatherLevel 23 → 0 (neige).

## Éléphant (Slonie, base Zyrafy) — 2026-12-17

- `stadium_elephant.py` + `elephant_props.py` (atlas `ElephantDecor.png`, herbe `ElephantHerbes.png`). Mare en objet (bassin à 0, eau à 12), kopje, porte, statues, cases, tour de guet.
- Bloc 18 (touffes) : chaque case a un u16 par texture de la liste (3 chez Zaby/Goryle, **2 chez Zyrafy**), puis une 65e case vide en fin de bloc. `update_grass_sprites` lit maintenant le nombre de textures.
- WeatherLevel 24 → 5 (aucune météo).

## Allègement (2026-12-19)

Retour d'un joueur polonais (Danielek, laptop neuf) : les 4 stades saccadent, et la 2e mi-temps ne charge pas.
L'utilisateur : ~1100 i/s sur les maps d'origine, ~200 sur les nouvelles. Cause : la couche d'arbres.

| Map | végétation avant | après | référence d'origine |
|---|---|---|---|
| Pand | 1 035 000 triangles | 313 000 | Zaby 299 000 (surtout des touffes à 12) |
| Tygrys | 838 000 | 317 000 | Goryle 111 000 |
| PingwinyLody | 244 000 | 98 000 | Niedzwiedzie 71 000 |
| Slonie | 307 000 | 151 000 | Zyrafy 0 |

- `meshkit.low_detail()` / `build_prop` : boules en icosphère 1 (80 faces au lieu de 320), tubes à 5 côtés au plus.
  Chaque `*_props.py` liste ses maillages de forêt dans `FOREST` ; les objets uniques (pagode, temple...) gardent
  le détail plein. Bambou du Panda (952 touffes) : tiges à 3 côtés par tronçons de 2 nœuds, une carte de feuilles
  agrandie par tronçon (728 → 212 triangles).
- Pand.map de la 3.5 avait 3 touffes `trawa` dans le couloir d'entrée des joueurs (généré avant `in_entry`) ; la
  régénération les retire. Les 3 autres maps sortaient déjà identiques du générateur.
- Mesure en match démo dans build\stadiums (2560x1440) : Panda 145-230 i/s avant, 200-480 après.
- Compter : forêt = instances du bloc 12 × faces du maillage (`tda.Model`), objets = F des `.cmp`.
