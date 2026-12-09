# Discord Rich Presence

Fait le 2026-12-09, publié en 2.6.

## Fonctionnement

- `mods/java/ModDiscord.java`, appelé par `SoccerGame.OnFrame` : une fois par seconde, le fil du jeu calcule
  l'activité (mode, score, équipes, rang). Un fil à part fait tout le dialogue avec Discord.
- Discord écoute sur le tube `\\.\pipe\discord-ipc-N` (N = 0..9). Une trame = opcode (int32 LE) + longueur (int32 LE)
  + JSON UTF-8. Opcode 0 = poignée de main `{"v":1,"client_id":...}` (réponse `READY`), 1 = commande
  `SET_ACTIVITY`, 2 = fermeture, 3/4 = ping/pong.
- Un seul fil écrit puis lit la réponse : sur un tube Windows ouvert par `RandomAccessFile`, une lecture en attente
  bloquerait aussi les écritures.
- Le moteur (`GameObject.CrashLog`) ne s'appelle que depuis le fil du jeu : le fil Discord passe par un tampon
  (`Log` / `FlushLog`).
- Discord limite `SET_ACTIVITY` à 5 toutes les 20 s : au plus un envoi toutes les 4,5 s, et seulement quand
  l'activité change. Sans Discord ouvert : un nouvel essai toutes les 20 s.
- `SET_ACTIVITY` demande le pid du jeu, que le Java 1.4 ne connaît pas : `dinput.dll` (`winfix.c`, `DllMain`)
  l'écrit dans `winfix.pid` au lancement, même avec `enabled=0`.

## Application Discord

- C'est l'application du bot (Application ID `1577800465297580162`), dans `ModDiscord._CLIENT_ID`.
- Ressources Rich Presence (39) : les logos d'équipes `bearchester` … `tigermund`, dans l'ordre d'`EAnimals`
  (`_LOGO_KEYS`). Les badges sont `rank_<bois|bronze|argent|or|platine|diamant>_<1..3>` et `rank_challenger`
  (`RankKey`).
- Les images (1024×1024) sont faites par `mods/art/make_discord_assets.py` (logos) et `make_discord_ranks.py`
  (badges). La bannière (1024×576) est faite par `make_discord_banner.py`. Elles vont dans `mods/art/discord/`,
  qui n'est pas versionné.
- Vérifier les clés envoyées : `https://discord.com/api/v10/oauth2/applications/<id>/assets` (public, avec un cache
  de quelques minutes). Une clé inconnue affiche l'icône de l'application à la place de l'image.

## Affichage

- **Menus** : « Dans les menus », ou « Menu en ligne », « Cherche un adversaire (classé) », « Dans un salon en ligne ».
  En dessous, le rang avec l'Elo (Elo en ligne s'il est connu, sinon Elo solo). Grande image : le badge du rang.
- **Match** : le mode, puis « Mon équipe  2 - 1  Adversaire » (l'invité en ligne joue à droite). Grande image : mon
  logo. Petite image : celui de l'adversaire.
- Le chrono part du début du match, ou du lancement du jeu dans les menus. Un bouton « Télécharger le jeu » mène
  au site (`ModLinks._SITE`).
- Le texte suit `ModLang` (fr/en/pl).
