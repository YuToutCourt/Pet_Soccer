# Fenêtre moderne (winfix)

Avant, le jeu n'avait que deux modes : le plein écran, qui change la résolution de l'écran (1024×768 en 4:3 sur un
écran 16:9), et une petite fenêtre de 1024×768 sans boutons ni redimensionnement, où la souris restait capturée.

Correctif : `mods\native\winfix.c`, compilé en `mods\data\dinput.dll` et posé à côté de `PetSoccer.bum`. Aucun fichier
du jeu n'est modifié. Supprimer le DLL (ou mettre `enabled=0` dans `winfix.ini`) rend le comportement d'origine.

## Ce que voit le joueur

- Fenêtre Windows normale : barre de titre, réduire, agrandir, fermer, bords pour redimensionner.
- **F11** ou **Alt+Entrée** : plein écran sans bord (fenêtre qui couvre l'écran, sans changer sa résolution, Alt+Tab
  instantané). Même touche pour revenir en fenêtre.
- L'image du jeu garde son 4:3, centrée, avec des bandes noires. Elle est agrandie au lissage linéaire.
- Le curseur du jeu suit la souris Windows. Hors de la zone de jeu (barre de titre, autre fenêtre), la souris
  redevient celle de Windows et les clics ne vont pas au jeu.
- Position, taille, état agrandi et mode plein écran sont retenus dans `winfix.ini` (dossier du jeu).
  Au tout premier lancement, le mode suit `Fullscreen()` de `Data\VideoSettings.scr` ; la fenêtre fait alors 85 % de
  la hauteur de l'écran.
- Le bouton fermer passe par `WM_CLOSE`, le chemin que le moteur utilise lui-même pour quitter.

## Comment ça marche

`ChromeEngine.dll` importe `DINPUT.dll` : Windows charge d'abord celui du dossier du jeu (il n'est pas dans les
KnownDLLs). Notre DLL charge le vrai `dinput.dll` du système et lui passe `DirectInputCreateA`. Dans son `DllMain`, il
détourne des imports (IAT) :

| Module | Import | Rôle |
|---|---|---|
| ChromeEngine | `CreateWindowExA` | la fenêtre `techland_game_class` est créée avec `WS_OVERLAPPEDWINDOW` à la place du popup du moteur, puis sous-classée |
| ChromeEngine | `ChangeDisplaySettingsA` | neutralisé : jamais de changement de mode d'écran ; le mode demandé est retenu |
| ChromeEngine | `GetDeviceCaps` (GDI32) | `HORZRES`/`VERTRES` rendent le mode retenu, pas la taille réelle de l'écran (voir plus bas) |
| ChromeEngine | `SetWindowPos`, `DestroyWindow` | le moteur ne replace plus sa fenêtre ; placement enregistré à la destruction |
| KernelGL | `GetProcAddress` | KernelGL charge OpenGL par `GetProcAddress` : on lui rend nos `wglMakeCurrent`, `wglSwapBuffers`, `wglDeleteContext`, `glDrawBuffer`, `glReadBuffer` |
| KernelGL | `SwapBuffers` (GDI32) | même traitement que `wglSwapBuffers` |

Rendu : à chaque `wglMakeCurrent`, un framebuffer hors écran (FBO, couleur RGBA8 + profondeur/stencil 24/8) à la
résolution du moteur est créé et attaché. Le moteur y dessine sans le savoir. Avant chaque échange de tampons, il est
copié à l'échelle dans la fenêtre (`glBlitFramebuffer`), en sauvegardant ciseaux, couleur d'effacement et masque.
La taille de cette image suit les `glViewport(0,0,l,h)` du moteur (premier chiffre : la taille demandée à
`CreateWindowExA`, ramenée à 640×480, 800×600 ou 1024×768). Elle grandit dès qu'un viewport plus grand arrive et
rétrécit après trois images plus petites.

**Piège du plein écran (corrigé le 2026-11-29)** : après `ChangeDisplaySettingsA`, le moteur lit la taille de l'écran
par `GetDeviceCaps(HORZRES/VERTRES)`, en fait son viewport et l'enregistre dans `Resolution()` de
`Data\VideoSettings.scr`. Le faux changement de mode lui rendait 2560×1440 : il dessinait en 2560×1440 dans une image
de 800×600 (on ne voyait que le coin bas-gauche, très agrandi) et écrivait `Resolution(2560,1440)` dans les réglages.
D'où le détournement de `GetDeviceCaps`.
Sans FBO (carte très ancienne), le jeu dessine directement, sans agrandissement (journal : « framebuffer incomplet »).

Le processus est déclaré « per-monitor DPI aware » : image nette et tailles exactes avec une mise à l'échelle Windows.

## Haute définition (`hd=1`, par défaut)

Demandée par l'utilisateur le 2026-11-29, après avoir vu le jeu dessiner à la taille de son écran pendant le bug du
plein écran (« je trouvais ça bien »). Le moteur dessine à la taille d'écran qu'il lit par `GetDeviceCaps` après un
changement de mode, et met son interface à cette échelle. Le DLL lui annonce la plus grande taille **4:3** qui tient
dans l'écran (1920×1440 sur un 2560×1440). Le 16:9 complet, vu pendant le bug, étirait l'interface de 33 %.

Le moteur ne lit cette taille qu'en plein écran : au lancement (`DllMain`, avant que le moteur lise le fichier), le DLL
ajoute `Fullscreen()` à `Data\VideoSettings.scr`. Le vrai mode (fenêtre ou F11) reste décidé par `winfix.ini`. Au
premier lancement, il suit le `Fullscreen()` d'origine du fichier. Le jeu enregistre la taille annoncée dans
`Resolution()` : à la fermeture (`DLL_PROCESS_DETACH`), le DLL remet le fichier comme avant (vérifié octet pour
octet). Les valeurs d'origine sont aussi dans `winfix.ini` (`orig_*`, `pending=1` tant que le fichier n'est pas
remis), pour un jeu tué en cours de route (vérifié aussi).

Défaut connu : les polices du jeu ont une taille fixe en pixels (choisie pour l'interface 640/800/1024), elles ne
grandissent pas avec l'image. Les petits textes (connexion, Elo du menu) deviennent petits. Piste : faire suivre la
taille des polices à la hauteur réelle dans `SoccerFonts` (Java). `hd=0` dans `winfix.ini` revient au rendu en
1024×768 agrandi.

## Souris

Mesures (sonde du 2026-11-28) : le moteur ouvre la souris en DirectInput **exclusif + premier plan** (d'où la souris
capturée), lit des données bufferisées (`GetDeviceData`, `DIMOFS_X/Y/Z`, boutons), et son curseur avance de
**1 pixel du jeu par unité** à la sensibilité d'origine (`[ [ChromeEngine+0x386cd0] + 0x76c ]` = 1,0, jamais modifiée
par le Java). Il bloque son curseur à 0 sur les bords. Il ne retient qu'**un mouvement par axe et par lecture**.

Le DLL passe la souris en non exclusif et réécrit les données à chaque lecture : les mouvements réels sont retirés et
remplacés par l'écart entre la position Windows (ramenée en pixels du jeu) et la position où il a mis le curseur du jeu.
Recalage (focus repris, souris qui rentre dans la zone, changement de taille) : un mouvement de −(4×largeur+1000)
plaque le curseur à 0,0, sur deux lectures de suite (en plein écran, le moteur en ignore parfois une juste après le
clic qui donne le focus : le curseur restait décalé de 29,35 pixels), puis la lecture suivante l'amène à la cible.
Quand la souris touche le bord gauche ou haut de l'image, un grand mouvement vers ce bord recale aussi l'axe. Un appui de bouton hors de
la zone de jeu est retiré. Le curseur Windows est caché sur la zone de jeu quand le jeu a le focus (`WM_SETCURSOR`).

**Curseur placé par le Java (corrigé le 2026-12-04)** : le Java place lui-même le curseur par la native
`GameObject.SetCursorPos(Vector)` : centre de l'écran au lancement et à l'ouverture de la plupart des écrans
(`CenterCursor`), position retenue au retour (`SetInitialCursorPos`), x bloqué pendant qu'on tire une barre de
défilement (`ButtonScrollBar`). Le DLL ne le voyait pas : un décalage restait jusqu'au prochain recalage (souris sortie
de la fenêtre, bord gauche ou haut). Signalé par l'utilisateur comme un « mur » : la souris touche le bas de l'écran
avant le curseur du jeu. Reproduit dès l'écran de connexion (souris à 0,6/0,985 de l'image, curseur du jeu à 0,5/0,51).
Correctif : la native est enregistrée dans `FUN_1009ffd0` par `push 0x1009fad0` en `0x100a53dd` ; le DLL remplace
ce pointeur par une enveloppe qui appelle l'original puis lit `fX`/`fY` du `Vector` par JNI (table : 31, 94, 102).
À la lecture souris suivante, `g_cur_x/y` prend cette position et le mouvement part de là. Les positions sont en
pixels du jeu, comme `g_w`/`g_h` (960,720 en HD). Vérifié dans `game_dev_c` : après « profil » (recentrage avec la
souris en 418,1165), curseur exact en bas de l'écran. Si l'octet d'enregistrement ne correspond pas (autre
`ChromeEngine.dll`), le journal le dit et rien n'est changé.
Le moteur garde la position du curseur dans chaque objet d'interface (`[obj + 0xcc] + 0x28/0x2c`, en flottants),
pas dans une variable globale.

En match, la souris tourne la caméra (`SoccerCamera.OnInputMouseAxis`) : elle reçoit maintenant les mouvements de la
souris Windows sur la fenêtre, et un grand mouvement au recalage, que la caméra ignore (`m_fMaxAngle`).

## Réglages (`winfix.ini`, section `[window]`)

`x`, `y`, `w`, `h`, `maximized`, `fullscreen`, `orig_fullscreen`, `orig_w`, `orig_h`, `pending` (écrits par le
DLL), `hd=0` pour le rendu en 1024×768 agrandi, `enabled=0` pour désactiver, `debug=1` pour journaliser chaque position de souris, les viewports, `GetDeviceCaps`,
les changements de contexte OpenGL et les pbuffers dans `winfix.log`.

Le FBO n'est géré que pour le contexte OpenGL de la fenêtre : sur NVIDIA, le moteur dessine aussi dans des pbuffers
avec d'autres contextes, à chaque image (crash corrigé le 2026-12-09, voir `notes/nvidia.md`).

## Compilation

`mods\build.ps1` recompile `mods\data\dinput.dll` quand `winfix.c` est plus récent, si `tools\llvm-mingw` existe
(llvm-mingw 20261117, zip de github.com/mstorsjo/llvm-mingw, extrait dans `tools\`). Le DLL compilé est versionné :
le build et le paquet marchent sans le compilateur. Le paquet des amis (`package.ps1`) le prend avec `mods\data`,
l'installeur le copie à la racine du jeu et la désinstallation le retire.

Commande à la main :

    tools\llvm-mingw\bin\i686-w64-mingw32-gcc.exe -shared -O2 -Wall -Wno-dll-attribute-on-redeclaration -s ^
        -o mods\data\dinput.dll mods\native\winfix.c -Wl,--kill-at -ldxguid -lopengl32 -lgdi32

## Tests

Faits le 2026-11-28/29 dans `game_dev_c` (Radeon RX 9070 XT, écran 2560×1440) : fenêtre 1577×1183 avec barre de
titre, agrandissement, F11 aller-retour (2560×1440 sans bord), `WM_CLOSE` (fermeture en 250 ms), placement retenu,
curseur sur trois cibles puis dans le menu principal après un clic sur « ok » (écart de 0 pixel dans le journal).
Le 2026-11-29 aussi, après le premier essai de l'utilisateur (plein écran, image coupée) : lancement en plein écran
avec `Fullscreen()`, viewport 1024×768, `Resolution()` intacte après F11 et fermeture, curseur exact au centre, aux
deux coins et sur trois cibles après le clic de focus.
Pas encore essayé : un match complet, le changement de résolution dans Options, deux écrans, le jeu en ligne.

Outils de test : les captures `PrintWindow` marchent toujours. Les anciens scripts qui bougeaient le curseur du jeu
par `mouse_event` relatif ne marchent plus : placer la souris Windows (`SetCursorPos`) sur la zone de jeu, le jeu ayant
le focus. Plusieurs jeux lancés ensemble (`online-test.ps1`, méta) ont chacun leur `winfix.ini` et s'ouvrent au même
endroit au premier lancement.
