# Classement Elo (mod)

## Principe
- Un Elo par profil (nom `PlayerSave.m_Name`), départ 400, jamais sous 0.
- Comptent : les matchs **humain contre IA** (match rapide, championnat, extras).
  Ne comptent pas : la démo, le multijoueur local, les matchs simulés du championnat.
- L'IA a un Elo fixe selon le niveau de difficulté effectif (`CoreLogic.GetDiffLevel`) : 0 (niveau 1) → 1800 (Légende),
  200 par niveau. Légende est au seuil de Challenger : il faut la battre environ une fois sur deux pour y rester.
  Battre une IA bien plus faible ne rapporte presque rien : pour monter, il faut jouer plus dur.

## Réglage « Classé » (Options > Match > Niveau de difficulté)
- La difficulté suit l'Elo, de façon **continue** (depuis le 2026-12-10) : niveau fractionnaire interpolé entre les
  `AIElo` de `elo.scr`, à partir de l'Elo du profil + `RankedOffset` (0 par défaut ; 100 = IA un peu plus forte).
  Ex. 450 → 3.25, 650 → 4.25, 1619 → 9.095. L'IA monte donc un peu à chaque division (et à chaque match),
  au lieu de sauter d'un niveau tous les 200 Elo (avant : niveau le plus proche, Bronze 3 et 2 = niveau 3, etc.).
- Chaque réglage de l'IA est interpolé entre le niveau du dessous et celui du dessus (`Strategy.FixDifficultyLevelF` :
  ai_params.scr + difficulty.scr ; bonus `ModDifficulty` via `SetBlend`, marquage compris : 4.25 → marquage 0.075).
  Entre 4 et 5, la distance de marquage reste celle du niveau 5 (220), seule la force du marquage monte.
  Journal : `[mod] difficulte interpolee 3.25 (pressing …, passes …, placement …, marquage …)`.
- Calcul de l'Elo : l'IA a l'Elo interpolé (`ModElo.GetAIEloF`), donc l'attendu est ≈ 50 % (avec `RankedOffset` 0).
- Le niveau est recalculé à chaque match (`CoreLogic.GetDiffLevelF`, cas `m_nDiffSetting == 6` hors méta / en ligne /
  survie → `ModElo.GetRankedLevelF`), aussi en championnat. `CoreLogic.GetDiffLevel` (entier, `ModElo.GetRankedLevel`)
  reste pour l'affichage, les stats et les autres modes. L'Elo ne change pas pendant un match : le niveau utilisé
  pour le calcul est le même qu'au coup d'envoi.
- Au-delà de Légende (2026-12-14, demande de l'utilisateur : à 1800+ l'IA restait à 1800, donc peu à gagner et des
  points perdus aux nuls) : `GetRankedLevelF` continue au-dessus de 10 (200 Elo par niveau, comme 9 → 10), plafonné par
  `ModDifficulty.GetMaxLevelF` (13 = 2400 avec les plafonds actuels) ; `GetAIEloF` extrapole de même, donc l'IA a l'Elo
  du joueur jusqu'à 2400. Réglages : `Param_max` dans `difficulty.scr` (voir `notes/difficulty.md`).
  Journal : `[mod] difficulte au-dela de Legende 11.0 (pressing …)`.
- Pas de changement de sauvegarde : `m_nDiffSetting` vaut 6 (entrée `MenuOptionsMatchDiff6` dans `texts.scr`).

## Calcul (`ModElo.Rate`)
- Attendu : `E = 1 / (1 + 10^((EloIA - EloJoueur) / 400))`.
- Résultat `S` : 1 victoire, 0.5 nul, 0 défaite.
- Écart de buts `G` : ×1 (0-1 but), ×1.5 (2 buts), ×(11 + écart)/8 au-delà (formule du World Football Elo).
- `Δ = arrondi(K × G × (S - E))`, K = 32, ou 48 pendant les 10 premiers matchs (placement).
- Abandon (quitter ou recommencer un match en cours) = défaite d'un but, si `AbandonIsLoss(1)`.

## Rangs et divisions
7 rangs de 300 Elo, chacun en 3 divisions de 100 (3 = la plus basse, 1 = la plus haute). Challenger n'a pas de division.

| Rang | Div. 3 | Div. 2 | Div. 1 |
|---|---|---|---|
| Bois | 0 | 100 | 200 |
| Bronze | 300 | 400 (départ) | 500 |
| Argent | 600 | 700 | 800 |
| Or | 900 | 1000 | 1100 |
| Platine | 1200 | 1300 | 1400 |
| Diamant | 1500 | 1600 | 1700 |
| Challenger | 1800+ | | |

Seuils et couleurs dans `data\elo.scr` (`Rank(min, r, v, b)`), nombre de divisions `Divisions(3)` (taille égale entre
deux seuils), noms dans `texts.scr` (`EloRank0..6`, même ordre ; la division s'ajoute en chiffre : « Bronze 2 »),
badges dans `elo.scr` (`RankBadge(rang, division, fichier)`, division 0 = badge du rang entier, pris par défaut).
`Divisions` doit être avant les `RankBadge`.

Code : `ModElo.GetRankIndex` (rang 0..6 : couleur, succès `Rank`), `GetDivision` (3/2/1, 0 pour Challenger),
`GetStep` (palier rang + division : badge, « Promu » / « Rétrogradé » dès qu'on change de division),
`GetRankLabel` (« Bronze 2 »).

## Échelle v2 (mod 1.7)
Avant : départ 1000, IA 600 → 2000, Bois 0–899 puis un rang tous les 200. Au premier lancement, `ModElo.LoadRecords`
convertit un `elo.dat` sans ligne `version;2` (Elo et record), en gardant la même place par rapport aux niveaux de l'IA :
correspondance par morceaux 600→0, 750→200 … 1800→1600, 2000→1800 (−600 en dessous, −200 au-dessus), plancher 0
(`ModElo.ConvertOldElo`). Ex. 1780 → 1573 (Diamant 3), 979 → 505. L'Elo en ligne, lui, perd simplement 600
(`server/migrate_elo_v2.sql`, voir `notes/online.md`).

## Badges
- `mods\data\Data\Menu\logos\T_Rank_<Rang>.png` : 256×256 RGBA (sortie en 256 pour rester nets agrandis en fin de match), même style que les logos d'équipe
  (anneau métal, disque coloré, nom en arc, écusson + ballon ; lauriers dès Or,
  diamant pour Diamant, couronne pour Challenger).
- Un badge par division, `T_Rank_<Rang>_<div>.png` : 1 étoile = division 3, 3 étoiles = division 1. Le badge du rang
  entier `T_Rank_<Rang>.png` (étoiles = numéro du rang) sert au site (filtre du classement) et par défaut.
- Générés par `mods/art/make_rank_logos.py` (copiés aussi dans `web/public/img/ranks`) (Python + Pillow + numpy), aperçu dans `mods/art/rank_logos_preview.png`.
  Pour retoucher : modifier la table `RANKS` du script, relancer, puis `mods/build.ps1`.
- On peut remplacer un PNG par un dessin fait main (même nom, 256×256, fond transparent).

## Fichiers
- `mods\data\Data\elo.scr` : réglages (départ, K, placement, abandon, Elo de l'IA, rangs).
- `game_dev\elo.dat` : sauvegarde texte, une ligne `version;2` puis une ligne par profil `nom;elo;matchs;victoires;nuls;defaites;record`.
  Séparée de `settings.dat` pour ne jamais casser la sauvegarde du jeu. Supprimer le fichier = remise à zéro.

## Code
- `ModElo` : chargement, calcul, sauvegarde, textes.
- `AIMatch.AfterMatch` → `ModElo.OnMatchEnd` (fin normale et but en or).
  Piège : `m_nScoreLeft` = hôte, mais les index d'équipe suivent les côtés du terrain. Après la mi-temps (hors but en or),
  l'hôte est l'équipe 1 (même règle que `MenuInGame.ShowInfo`). Le joueur = l'équipe `m_bUserControled`
  (en championnat il peut être l'invité).
- Test rapide : code `LN<hôte><invité>` en match (ex. `LN20`) termine le match sur ce score.
- `MenuInGame.Quit` / `OnYesFromDlg` (recommencer) → `ModElo.OnAbandon` si le match n'est pas fini.
- Affichage :
  - menu principal : `ID_ELO` ajouté dans `Main*.scr` (sous « Joueur : … », polices FLRoman16/21/28), rempli par `MenuMain.ShowElo`,
    et le badge `ID_ELO_BADGE` (`UIWindow` avec `Texture`) en dessous, à droite ;
  - fin de match : panneau à droite sous les boutons, menu remonté à y = 0,14 et badge à 0,135 × 0,18 sous « ok », avec un écart (`ID_ELO_BADGE`, `ID_ELO_RANK`, `ID_ELO_VALUE`, `ID_ELO_DELTA` ajoutés dans `InGame*.scr`).
    `MenuInGame.StartElo` affiche l'ancien rang et l'ancien Elo, puis `EloTick` (toutes les 0,02 s, via `CallMethodEvery`)
    fait défiler le nombre jusqu'à la nouvelle valeur en 1,5 s ; le rang et sa couleur suivent, et « Promu : » / « Rétrogradé : »
    s'affiche à la fin si le rang a changé. L'écart est en vert (gain) ou rouge (perte).
  - badges : `ModElo.LoadBadges` charge les 7 textures dans la fenêtre (`AddTexture`, comme `MenuChooseTeam` pour les logos),
    `ModElo.SetBadge` change la texture ; pour masquer, alpha de texture à 0 (`SetVisible(false)` serait annulé par le `Show()` du menu).
- Log : `[mod] Elo <profil> : match 3-2 contre IA niveau 10 (1800) -> 446 (+46)`.

## Rang solo sur le site (`ModSoloRank`)
- Le site montre en petit, à côté du rang en ligne, le rang solo (cet Elo contre l'IA) : en-tête du profil et ligne du
  classement (`SoloRank` dans `web/components/Badges.tsx`, colonnes `players.solo_*`).
- Le jeu l'envoie au serveur (paquet `PKT_SOLO` = 30, sans salon ni réponse, trois envois UDP dans un fil à part) au
  menu principal (lancement, retour, changement de profil) et après chaque match classé, seulement s'il a changé
  depuis le dernier envoi et seulement si le profil a déjà un compte en ligne (`online.dat`, rien n'est créé).
- Choix de l'utilisateur (2026-12-09) : pas d'anti-triche pour le solo. Le serveur croit le jeu (`elo.dat` modifié,
  code `LN`…) ; il vérifie seulement que le bilan se tient (victoires + nuls + défaites ≤ matchs).
- Pas de nouvelle version du dialogue ni du mod : un ancien serveur ignore le paquet 30, un ancien jeu ne l'envoie pas.

## Plus tard
- Elo entre humains (multi local / en ligne).
