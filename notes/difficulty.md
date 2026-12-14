# Difficulté (jeu d'origine + mod niveaux 8-10)

## Jeu d'origine
- Niveau effectif 1..7 = `CoreLogic.GetDiffLevel()`, croisement de :
  - `PlayerSave.m_nDiffSetting` (Options > Match : 0 Facile, 1 Normal, 2 Difficile) ;
  - `PlayerSave.m_nDiffLevel` (1..7, +1 par coupe gagnée, `PlayerSave.NextDiffLevel`).
  - Facile → 1..4, Normal → 2..5, Difficile → 4..7. Le niveau 7 = Difficile après 6 coupes.
- `AIMatch.Restart` → `Strategy.FixDifficultyLevel(n)` copie les 11 valeurs `*_level_n` d'`ai_params.scr` dans les champs actifs (démo : niveau 4 forcé).
- Particularité : l'IA tire toujours avec une dispersion de 1.0 (`Strategy.GetShotDescription`), `MaxShotDeviation` ne concerne que l'humain.
  **Mod (2026-12-11, demande de l'utilisateur)** : supprimé, l'IA prend le même `MaxShotDeviation` que le joueur (un seul `Strategy` pour le match) ;
  seule la stat Précision de l'équipe fait la différence. Les séries de méta d'avant ont été jouées avec 1.0 pour l'IA.

| Paramètre | Effet |
|---|---|
| `AttackInteria` | délai avant que l'IA presse le porteur |
| `FreeBallInteria` | réaction sur ballon libre |
| `BallTakenInteria` | réaction après une perte de balle |
| `FeintChance` | réussite des feintes **du joueur** (ignoré depuis le 2026-12-10, voir plus bas) |
| `FeintChance_AI` | réussite des feintes **de l'IA** contre le joueur (ignoré depuis le 2026-12-10) |
| `SuperUpgradeTime` | recharge de la jauge SUPER (6 s partout ; remplacé ensuite par `FillTime` de `supers.scr`, 10 s, voir tactics.md) |
| `PassChoiceCoef` | qualité du choix des passes |
| `ValidPosDeviation` | imprécision du placement IA |
| `ShotOpportunity` | seuil de décision de tir IA (plus bas = tire plus) |
| `MaxShotDeviation` | dispersion des tirs du joueur (et de l'IA depuis le 2026-12-11) |
| `GKNoticeTime` | retard de réaction du gardien **de l'IA** sur un tir du joueur humain (jeu d'origine : aucun retard sur les tirs de l'IA, ni en multi local) |

## Mod
- Options > Match > Niveau : 3 entrées ajoutées, niveaux **fixes** (indépendants des coupes) :
  Expert = 8, Maître = 9, Légende = 10 (`CoreLogic.GetDiffLevel`, `MenuOptionsMatch.FillDiffCombo`, textes `MenuOptionsMatchDiff3..5`).
  Classé = niveau choisi selon l'Elo du profil (voir `notes/elo.md`).
  Pas de changement du format de sauvegarde (`m_nDiffSetting` vaut 3..5).
- `data\difficulty.scr` (classe `ModDifficulty`) : `Parametre_level(niveau, valeur)`.
  - Niveaux 8..10 : base = niveau 7, puis les lignes du fichier.
  - Une ligne pour un niveau 1..7 remplace la valeur d'`ai_params.scr`.
- 3 paramètres ajoutés, réservés aux équipes IA (`!IsUserControled()`), 1.0 par défaut :
  - `AIShotDeviation` : écart gauche-droite des tirs IA (`Strategy.GetShotDescription`), la hauteur reste d'origine ;
    désactivé (1.0 partout) depuis le 2026-12-11 : l'IA tire comme le joueur, avec les stats de son équipe ;
  - `AISpeedMul` : vitesse (`AIFootBaller.SetLocalSpeedStat`, cumulé avec la stat Réflexe) ;
  - `AIShotPowerMul` : puissance des tirs (`Ball.KickTo` / `KickToLob`, cumulé avec la stat Force).
  - `AISpeedMul` et `AIShotPowerMul` sont désactivés (1.0 partout) : la difficulté doit venir du comportement de l'IA, pas de stats gonflées. Le code reste en place.
- `Marking_level` / `MarkDistance_level` : marquage des joueurs libres par l'IA (0 aux niveaux 1-4, puis 0,3 → 1,0 ;
  distance 220 → 110), voir `notes/tactics.md`.
- `GKNoticeTime_level` (2026-12-10) : le jeu d'origine passe de 0,3 s (niveau 4) à 0 (réflexe parfait) dès le niveau 5.
  Mod : 0,22 / 0,17 / 0,13 / 0,1 / 0,08 / 0,06 aux niveaux 5 à 10, jamais 0. `AIFootBaller.GoalKeeperNotice` :
  tir de près (moins de 400) → le gardien attend tout le retard ; tir de loin → il part au dernier moment utile
  (vitesse `SpeedThrowGK` 200) + la moitié du retard. En ligne, le retard est `GKNoticeTime(0.1)` d'`online.scr`
  (pas celui du niveau), et il touche les deux gardiens (les deux équipes sont humaines, `m_bMultiplayer` reste faux).
  La stat Réflexe de l'équipe ne change que la vitesse du plongeon, pas ce retard.
  Classé (`CoreLogic.IsSoloRanked`) : le gardien humain a aussi ce retard quand l'IA tire, les deux gardiens sont à égalité.
- Feintes (2026-12-10, demande de l'utilisateur) : 60 % de réussite pour tout le monde contre un joueur de champ
  (humain, IA contre humain, IA contre IA, solo comme en ligne, tous niveaux), dans `Strategy.CalcFeint`.
  Depuis la 2.9.2, la valeur est `FeintChance(60)` dans `team_stats.scr` (`ETeams.GetFeintChance`) ; en ligne, c'est
  celle du serveur (`server/rules/team_stats.scr`, envoyée à la fin de `PKT_RULES`), changeable sans nouvelle version. Inchangés : contre le gardien, `FeintChance_GK(100)` rend la feinte « réussie » dans `CalcFeint`, mais le gardien ne se fait jamais feinter en jeu (constat de l'utilisateur, 2026-12-11 : il prend le ballon autrement) ; super Feinte : chance 0 = jamais reprise par un joueur de champ (`ActionTakeBall`), le gardien peut la prendre ; joueur gelé : chance 0, sa feinte rate toujours.
  Les lignes `FeintChance_level` / `FeintChance_AI_level` ne servent plus.
- Log : `[mod] difficulte niveau N` à chaque début de match.
- Au-delà de 10 (Classé seulement, Elo > 1800, 2026-12-14) : `Param_max(valeur)` dans `difficulty.scr`. Un réglage
  plafonné continue au rythme du niveau 9 → 10 (par niveau = 200 Elo) jusqu'à son plafond (`ModDifficulty.OverValue`,
  appelé par `Strategy.FixDifficultyLevelF` après `FixDifficultyLevel(10)` ; `SetOver` pour Marking / MarkDistance).
  Sans `_max`, le réglage reste au niveau 10 (feintes, gardiens : identiques pour les deux équipes en Classé).
  Plafonds : pressing 0,05 (niveau 11), ballon libre 0,05 (11), après perte 0,1 (12), passes 2,4 (13), placement 40 (12),
  tir 0,4 (11), distance de marquage 70 (12). Le niveau max (`GetMaxLevelF`) = le dernier plafond atteint = 13 (2400 Elo).
- Codes : `LB8`, `LB9`, `LB0` (= 10). En match : niveau appliqué immédiatement. Au menu : règle Expert / Maître / Légende.
