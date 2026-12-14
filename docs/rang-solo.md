# Le rang solo et le niveau de l'IA

En solo, chaque profil a un **Elo** : un nombre qui monte quand tu gagnes contre l'IA et qui baisse quand tu perds.
Il te place dans un **rang**, de Bois à Challenger. Avec la difficulté **Classé**, l'IA s'adapte à ton Elo : plus tu
montes, plus elle joue bien.

Ce rang solo est différent de ton rang en ligne (les matchs contre d'autres joueurs). Le site montre les deux, le rang
solo en petit à côté.

## Quels matchs comptent

| Compte | Ne compte pas |
|---|---|
| Match rapide contre l'IA | La démo |
| Championnat (tes matchs à toi) | Le multijoueur sur le même PC |
| Extras | Les matchs du championnat joués sans toi (simulés) |

**Quitter ou recommencer un match en cours compte comme une défaite d'un but.**

## Les rangs

Tu commences à **400** (Bronze 2). Il y a 7 rangs, et chacun a 3 divisions de 100 points (3 = la plus basse,
1 = la plus haute). Challenger n'a pas de division. L'Elo ne descend jamais sous 0.

| Rang | Div. 3 | Div. 2 | Div. 1 |
|---|---|---|---|
| Bois | 0 | 100 | 200 |
| Bronze | 300 | 400 (départ) | 500 |
| Argent | 600 | 700 | 800 |
| Or | 900 | 1000 | 1100 |
| Platine | 1200 | 1300 | 1400 |
| Diamant | 1500 | 1600 | 1700 |
| Challenger | 1800 et plus | | |

## Combien de points tu gagnes ou perds

L'IA a elle aussi un Elo, selon son niveau : 0 au niveau 1, puis 200 de plus par niveau, jusqu'à 1800 au niveau 10
(Légende). En **Classé**, au-delà de 1800, l'IA continue de monter avec toi (voir plus bas), jusqu'à 2400. Le jeu calcule tes chances de gagner à partir de l'écart entre ton Elo et le sien, puis :

- tu gagnes plus de points si tu bats une IA plus forte que toi, et presque rien si tu bats une IA bien plus faible ;
- un écart de 2 buts compte 1,5 fois plus, et ça monte encore au-delà (3 buts : ×1,75, 4 buts : ×1,875…) ;
- un match vaut **32 points** en jeu, et **48** pendant tes **10 premiers matchs** (placement), pour que tu trouves
  vite ta place.

En difficulté **Classé**, l'IA a exactement ton niveau : tu as environ une chance sur deux de gagner, donc une victoire
d'un but rapporte à peu près **+16** et une défaite d'un but coûte à peu près **−16**.

> Avec un niveau fixe (Facile, Difficile, Légende…), ton Elo bouge aussi. Mais battre une IA trop facile ne rapporte
> presque rien : pour monter, il faut jouer plus dur.

## La difficulté « Classé »

Choisis-la dans **Options > Match > Niveau de difficulté**. Avant chaque match, le jeu regarde ton Elo et en tire le
niveau de l'IA :

**niveau de l'IA = 1 + ton Elo ÷ 200**, entre 1 et 13.

Au-dessus de 1800 (Challenger), l'IA ne reste pas bloquée à Légende : elle continue de se renforcer **tous les 50 Elo**
(et même un peu à chaque match), jusqu'à ce que tous ses réglages soient au maximum, vers **2400**. Son Elo reste donc
égal au tien : une victoire rapporte environ +16 et un nul ne coûte plus rien. Au-delà de 2400, l'IA ne monte plus.

Le niveau peut tomber entre deux valeurs (par exemple 4,25 à 650 d'Elo) : chaque réglage de l'IA est alors pris entre
celui du niveau 4 et celui du niveau 5. L'IA devient donc un peu plus forte **à chaque match gagné**, pas seulement
quand tu changes de rang. Le niveau ne change pas pendant un match.

Repères : les niveaux 1 à 7 sont ceux du jeu d'origine (Difficile après 6 coupes = 7). Les niveaux 8, 9 et 10 sont
ceux ajoutés par le mod : **Expert**, **Maître** et **Légende**.

## Le niveau de l'IA à chaque rang

Valeurs au début de chaque division. Entre deux divisions, tout change petit à petit.

### Ce que veut dire chaque colonne

| Colonne | Ce que ça change | Mieux pour l'IA quand… |
|---|---|---|
| **Pressing** | Temps avant qu'un joueur de l'IA vienne presser ton porteur du ballon | plus petit |
| **Ballon libre** | Temps de réaction de l'IA quand le ballon n'est à personne | plus petit |
| **Après perte** | Temps de réaction de l'IA quand tu viens de lui prendre le ballon | plus petit |
| **Passes** | Qualité du choix des passes de l'IA (elle voit mieux le bon coéquipier) | plus grand |
| **Placement** | Écart entre l'endroit où un joueur de l'IA devrait être et où il se met | plus petit |
| **Tir** | Seuil pour décider de tirer : plus bas, l'IA tente sa chance plus souvent | plus petit |
| **Marquage** | Force du marquage de tes joueurs démarqués (0 % = pas de marquage, 100 % = collé) | plus grand |
| **Distance** | Distance entre le défenseur de l'IA et le joueur qu'il marque | plus petit |

### Tableau

| Division | Elo | Niveau | Pressing | Ballon libre | Après perte | Passes | Placement | Tir | Marquage | Distance |
|---|---|---|---|---|---|---|---|---|---|---|
| Bois 3 | 0 | 1 | 1,40 s | 1,40 s | 1,30 s | 0,10 | 400 | 0,90 | 0 % | — |
| Bois 2 | 100 | 1,5 | 1,25 s | 1,25 s | 1,25 s | 0,20 | 375 | 0,85 | 0 % | — |
| Bois 1 | 200 | 2 | 1,10 s | 1,10 s | 1,20 s | 0,30 | 350 | 0,80 | 0 % | — |
| Bronze 3 | 300 | 2,5 | 0,95 s | 0,95 s | 0,95 s | 0,40 | 338 | 0,75 | 0 % | — |
| Bronze 2 | 400 | 3 | 0,80 s | 0,80 s | 0,70 s | 0,50 | 325 | 0,70 | 0 % | — |
| Bronze 1 | 500 | 3,5 | 0,75 s | 0,75 s | 0,70 s | 0,60 | 312 | 0,68 | 0 % | — |
| Argent 3 | 600 | 4 | 0,70 s | 0,70 s | 0,70 s | 0,70 | 300 | 0,65 | 0 % | — |
| Argent 2 | 700 | 4,5 | 0,65 s | 0,60 s | 0,70 s | 0,70 | 275 | 0,62 | 15 % | 220 |
| Argent 1 | 800 | 5 | 0,60 s | 0,50 s | 0,70 s | 0,70 | 250 | 0,60 | 30 % | 220 |
| Or 3 | 900 | 5,5 | 0,53 s | 0,45 s | 0,65 s | 0,80 | 225 | 0,60 | 38 % | 210 |
| Or 2 | 1000 | 6 | 0,45 s | 0,40 s | 0,60 s | 0,90 | 200 | 0,60 | 45 % | 200 |
| Or 1 | 1100 | 6,5 | 0,45 s | 0,33 s | 0,60 s | 1,05 | 175 | 0,60 | 53 % | 190 |
| Platine 3 | 1200 | 7 | 0,45 s | 0,25 s | 0,60 s | 1,20 | 150 | 0,60 | 60 % | 180 |
| Platine 2 | 1300 | 7,5 | 0,40 s | 0,23 s | 0,55 s | 1,30 | 135 | 0,57 | 68 % | 165 |
| Platine 1 | 1400 | 8 (Expert) | 0,35 s | 0,20 s | 0,50 s | 1,40 | 120 | 0,55 | 75 % | 150 |
| Diamant 3 | 1500 | 8,5 | 0,30 s | 0,17 s | 0,45 s | 1,50 | 110 | 0,53 | 83 % | 140 |
| Diamant 2 | 1600 | 9 (Maître) | 0,25 s | 0,15 s | 0,40 s | 1,60 | 100 | 0,50 | 90 % | 130 |
| Diamant 1 | 1700 | 9,5 | 0,20 s | 0,12 s | 0,35 s | 1,70 | 90 | 0,47 | 95 % | 120 |
| Challenger | 1800 | 10 (Légende) | 0,15 s | 0,10 s | 0,30 s | 1,80 | 80 | 0,45 | 100 % | 110 |
| Challenger | 1900 | 10,5 | 0,10 s | 0,08 s | 0,25 s | 1,90 | 70 | 0,43 | 100 % | 100 |
| Challenger | 2000 | 11 | 0,05 s | 0,05 s | 0,20 s | 2,00 | 60 | 0,40 | 100 % | 90 |
| Challenger | 2200 | 12 | 0,05 s | 0,05 s | 0,10 s | 2,20 | 40 | 0,40 | 100 % | 70 |
| Challenger | 2400+ | 13 (max) | 0,05 s | 0,05 s | 0,10 s | 2,40 | 40 | 0,40 | 100 % | 70 |

En résumé :
- **Bois et Bronze** : l'IA réagit lentement, se place mal, fait des passes au hasard et ne marque personne.
- **Argent** : elle commence à **marquer** tes joueurs démarqués (à partir d'Argent 2).
- **Or et Platine** : elle presse vite, se place bien et choisit de bonnes passes.
- **Challenger** : l'IA Légende, le niveau le plus dur du jeu. Il faut la battre environ une fois sur deux pour rester
  Challenger.

### Ce qui ne change pas avec le niveau

- **La vitesse, la puissance et la précision des tirs** des joueurs de l'IA : elles ne dépendent que de leur équipe (voir plus bas),
  comme pour toi. L'IA devient plus forte par son jeu, pas parce qu'elle court plus vite.
- **Les feintes** : 60 % de réussite contre un joueur de champ, pour tout le monde et à tous les niveaux. Le gardien,
  lui, ne se fait jamais feinter. La super Feinte passe toujours devant un joueur de champ (pas devant le gardien),
  et un joueur gelé ne peut pas feinter.
- **La jauge SUPER** se remplit à la même vitesse pour les deux équipes.

### Les tirs

L'IA tire **exactement comme toi** : même écart, puis la stat **Précision** de son équipe. Une Tortue de l'IA vise donc
aussi droit qu'une Tortue jouée par toi, et le niveau ne lui donne aucun bonus.

Cet écart dépend un peu du rang tout en bas, pour les deux équipes : 0,90 en Bois 3, 0,80 en Bois 2, 0,70 de Bois 1 à
Bronze 2, puis **0,60 à partir d'Argent 3**, jusqu'à Challenger.

## Les gardiens

### Temps de réaction

Quand un tir part, le gardien attend un petit moment avant de réagir. En **Classé**, **les deux gardiens ont le même
retard** : le tien quand l'IA tire, celui de l'IA quand tu tires.

- **Tir de près** (moins de 400 de distance) : le gardien attend tout le retard avant de plonger.
- **Tir de loin** : il part au dernier moment utile, plus la moitié du retard. Un tir de loin est donc plus facile à
  arrêter.

| Division | Retard du gardien |
|---|---|
| Bois 3 | 0,90 s |
| Bois 2 | 0,80 s |
| Bois 1 | 0,70 s |
| Bronze 3 | 0,60 s |
| Bronze 2 | 0,50 s |
| Bronze 1 | 0,40 s |
| Argent 3 | 0,30 s |
| Argent 2 | 0,26 s |
| Argent 1 | 0,22 s |
| Or 3 | 0,20 s |
| Or 2 | 0,17 s |
| Or 1 | 0,15 s |
| Platine 3 | 0,13 s |
| Platine 2 | 0,12 s |
| Platine 1 | 0,10 s |
| Diamant 3 | 0,09 s |
| Diamant 2 | 0,08 s |
| Diamant 1 | 0,07 s |
| Challenger | 0,06 s |

Dans le jeu d'origine, le gardien de l'IA avait un réflexe parfait (aucun retard) dès le niveau 5. Le mod garde
toujours un petit retard, même en Légende : un tir bien placé de près peut toujours entrer.

> En ligne, ce tableau ne compte pas : les deux gardiens ont un retard fixe de 0,1 s, réglé par le serveur.

### Taille du gardien

Un petit gardien arrêtait beaucoup moins de ballons qu'un grand. Le mod donne donc à **tous les gardiens** une taille
minimale pour les arrêts : **95 de haut** et **90 de large**. Un gardien plus grand garde sa vraie taille. Les
joueurs de champ ne changent pas.

| Gardien | Hauteur pour les arrêts | Largeur pour les arrêts |
|---|---|---|
| Robot, Gorille, Panthère, Tigre, Poule, Tortue, Grenouille, Requin, Taureau, Lion | 95 | 90 (Gorille 110, Taureau 101) |
| Ours, Panda | 100 | 90 |
| Dino | 105 | 100 |
| Girafe | 147 | 90 |

La stat **Réflexe** de l'équipe change la vitesse du gardien (et donc de son plongeon), pas son temps de réaction.

## Les stats des équipes

Elles sont les mêmes pour toi et pour l'IA, à tous les niveaux. 90 = valeur moyenne.

- **Force** : puissance des tirs, et un peu plus de portée de tir au-dessus de 90 ;
- **Précision** : écart gauche-droite des tirs (plus haut = plus précis) ;
- **Réflexe** : vitesse de tous les joueurs, gardien compris. Elle compte le plus : elle sert tout le match.

| Équipe | Force | Précision | Réflexe | Profil |
|---|---|---|---|---|
| Ours | 95 | 95 | 90 | polyvalent |
| Taureau | 105 | 85 | 82 | gros tireur lent |
| Poule | 80 | 90 | 100 | rapide |
| Dino | 100 | 84 | 83 | costaud |
| Grenouille | 86 | 86 | 100 | rapide |
| Girafe | 90 | 88 | 80 | grande, jeu aérien |
| Gorille | 95 | 89 | 89 | mur défensif |
| Lion | 100 | 105 | 82 | finisseur |
| Panthère | 88 | 100 | 93 | vive et précise |
| Requin | 105 | 92 | 92 | frappeur |
| Tortue | 100 | 108 | 88 | sniper lente |
| Robot | 84 | 106 | 97 | petit, précis, rapide |
| Panda | 105 | 89 | 90 | puissant |
| Tigre | 95 | 85 | 95 | puissant et rapide |

Chaque point au-dessus ou en dessous de 90 donne : **+1 %** de puissance de tir par point de Force, **−2,6 %**
d'écart des tirs par point de Précision, **+0,7 %** de vitesse par point de Réflexe. Les grosses équipes (Gorille,
Taureau, Dino, Girafe) ont des stats un peu plus basses parce que leur grande taille les aide déjà à recevoir le ballon
et à tacler.

## Bon à savoir

- **Le site** montre ton rang solo à côté de ton rang en ligne, si ton profil a déjà un compte en ligne. Il est mis à
  jour au menu principal et après chaque match classé.
- **Remise à zéro** : supprime le fichier `elo.dat` dans le dossier du jeu (tous les profils repartent à 400).
- Les valeurs de cette page viennent de `elo.scr`, `difficulty.scr`, `ai_params.scr` et `team_stats.scr` (dossier
  `Data` du jeu).
