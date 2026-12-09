# Crash sur cartes NVIDIA avec la fenêtre moderne (winfix)

Analyse du 2026-12-06, à partir des rapports de diagnostic d'un joueur. **Corrigé le 2026-12-09** (voir
« Correctif » en bas) ; le reste de la note est l'analyse d'origine.

## Ce qu'on sait

Machine du joueur : Windows 11, Ryzen 9 9950X3D (Radeon intégré) + **RTX 5060 Ti**, pilote NVIDIA
32.0.16.1088, écran 1920×1080. Jeu installé dans `C:\Games\PetSoccerMod\Pet Soccer\Pet Soccer\game`.

Symptômes : le jeu se fige (« ne répond pas », `AppHangB1`) ou se ferme d'un coup. Le journal Windows donne :

```
APPCRASH  PetSoccer.bum 0.2.7.0  module nvoglv32.dll 32.0.16.1088  exception c0000005  offset 008688f0
```

C'est une violation d'accès **dans le pilote OpenGL 32 bits de NVIDIA**, pas dans le jeu ni dans le Java.

| Essai | Résultat |
|---|---|
| Fenêtre moderne, `hd=1` (défaut) | crash ou gel |
| Fenêtre moderne, `hd=0` (rendu 1024×768) | crash quand même |
| `enabled=0` dans `winfix.ini` (jeu d'origine) | plus de crash ; souris « bizarre » (à préciser) |
| « Optimisation des threads » désactivée | pas fait (réglage introuvable chez lui) |

Fichiers du jeu complets, rien de bloqué par Defender ou Smart App Control. Les erreurs `termenv.jpg`,
`Menu.wav`, `120.wav` existent aussi chez nous : ce n'est pas la cause.

**Conclusion : c'est `dinput.dll` (winfix) qui fait planter le pilote NVIDIA.** La haute définition n'y est
pour rien. Le point commun aux deux essais qui plantent est le rendu hors écran (FBO) que winfix impose au
moteur : il est actif même avec `hd=0`.

## Pourquoi seulement sur NVIDIA

Le moteur (`KernelGL.dll`, `ChromeEngine.dll`) choisit ses chemins de rendu d'après les extensions annoncées
par le pilote. On y trouve :

- une classe `PBuffer` (`Initialize`, `MakeCurrent`, `HandleModeSwitch`) qui utilise `WGL_ARB_pbuffer`
  (`wglCreatePbufferARB`, `wglGetPbufferDCARB`, `wglShareLists`) et écrit « Created a %d x %d pbuffer » ;
- `WGL_ARB_buffer_region` (`wglCreateBufferRegionARB`, `wglSaveBufferRegionARB`, `wglRestoreBufferRegionARB`) ;
- `GL_NV_texture_env_combine4`, une extension propre à NVIDIA ;
- `glCopyTexSubImage2D`, `glCopyTexImage2D`, `glReadPixels`, `glReadBuffer`.

Chez nous (Radeon RX 9070 XT), aucun `crash.log` ne contient « Created a … pbuffer », et `gl_ext.txt` n'a pas
`GL_NV_texture_env_combine4`. **Le moteur ne prend donc jamais ces chemins sur AMD, et winfix n'a jamais été
testé avec eux.** Sur NVIDIA, il les prend probablement. À confirmer avec le `crash.log` et le `winfix.log` du
joueur (le diagnostic les inclut maintenant).

## Les causes probables dans winfix.c

### 1. Les pbuffers et le crochet `wglMakeCurrent` (le plus probable)

`h_wglMakeCurrent` (`mods/native/winfix.c:562`) appelle `ensure_fbo()` pour **tout** contexte rendu courant,
y compris celui d'un pbuffer. Dans `ensure_fbo` (`winfix.c:474`) :

```c
if (ctx != g_ctx) { g_ctx = ctx; g_fbo = g_rb_color = g_rb_depth = 0; g_fbo_w = g_fbo_h = 0; }
```

Quand le moteur passe sur le contexte du pbuffer :

- winfix crée un FBO dans ce contexte et **le lie** : le moteur dessine dans notre FBO au lieu du pbuffer ;
- l'ancien FBO du contexte de la fenêtre est oublié sans être détruit ;
- au retour sur le contexte de la fenêtre, `ctx != g_ctx` à nouveau : un **nouveau** FBO est créé. À chaque
  aller-retour, deux FBO de la taille de rendu (couleur + profondeur) restent en mémoire vidéo. Si le moteur
  change de contexte à chaque image, la mémoire fuit vite, d'où le gel puis le crash ;
- `map_buffer` (`winfix.c:577`) remplace `GL_BACK`/`GL_FRONT` par `GL_COLOR_ATTACHMENT0` dès que `g_fbo` est
  non nul, même dans le contexte du pbuffer ;
- `present()` (`winfix.c:504`) ne fait rien si le contexte courant n'est pas `g_ctx` : image noire ou figée
  possible.

Les contextes partagent leurs objets (`wglShareLists`), mais pas les FBO, qui ne sont jamais partagés
entre contextes. Le pilote NVIDIA peut donc se retrouver avec un FBO lié qui n'appartient pas au contexte
courant.

### 2. `WGL_ARB_buffer_region`

`wglSaveBufferRegionARB` et `wglRestoreBufferRegionARB` copient directement le tampon de la **vraie fenêtre**
(couleur ou profondeur). Le moteur, lui, croit dessiner dans une surface à sa résolution. Avec winfix, il dessine
dans le FBO et la fenêtre n'a pas sa taille (1185×916 chez le joueur, rendu 1024×768 ou 1440×1080). Une région
plus grande que la surface réelle, ou copiée alors qu'un FBO est lié, est un cas que le pilote ne vérifie
probablement pas : violation d'accès dans `nvoglv32.dll`. NVIDIA annonce encore cette vieille extension, AMD
non (à vérifier dans le journal).

### 3. Lectures du tampon (`glCopyTexSubImage2D`, `glReadPixels`)

`glReadBuffer` est redirigé vers le FBO, mais seulement par le crochet obtenu via `GetProcAddress`. Si une
lecture se fait dans le contexte du pbuffer pendant que `map_buffer` renvoie `GL_COLOR_ATTACHMENT0` sans FBO lié
dans ce contexte, on a une erreur GL, moins sûrement un crash. Cette cause est secondaire, mais elle se règle avec
la 1.

## Ce qu'il faut coder

Par ordre de priorité. Le plus simple et le plus solide est le A : faire voir au moteur ce qu'il voit sur AMD.

**A. Masquer les extensions des chemins non testés.** Intercepter `wglGetProcAddress` (aujourd'hui
`h_GetProcAddress` rend l'original, `winfix.c:617`). Pour `wglGetExtensionsStringARB` (et `EXT`), rendre une
enveloppe qui retire `WGL_ARB_pbuffer` et `WGL_ARB_buffer_region` de la chaîne. Pour
`wglCreatePbufferARB` et `wglCreateBufferRegionARB`, rendre `NULL` par sécurité. Le moteur retombe alors sur le
chemin AMD, qui marche. À vérifier : que le moteur a bien un repli sans pbuffer, sans quoi certains effets
(reflets, ombres ?) disparaissent. Si le repli n'existe pas, passer au B.

**B. Ne gérer le FBO que pour le contexte de la fenêtre.** Retenir le `HGLRC` créé pour le DC de la fenêtre du
jeu (`WindowFromDC(dc) == g_hwnd` dans `h_wglMakeCurrent`). Pour tout autre DC/contexte (pbuffer) : laisser
passer sans `ensure_fbo`, sans lier de FBO, et faire en sorte que `map_buffer` ne remplace rien quand le
contexte courant n'est pas celui de la fenêtre. Ne plus remettre `g_fbo` à zéro quand on change de contexte :
garder le FBO de la fenêtre et le relier au retour sur son contexte.

**C. Envelopper `wglSaveBufferRegionARB`/`wglRestoreBufferRegionARB`** si on garde l'extension : délier le FBO
autour de l'appel, ou les remplacer par une copie FBO → texture. Plus compliqué, seulement si A ne suffit pas.

**D. Journal.** Avec `debug=1`, écrire dans `winfix.log` chaque `wglMakeCurrent` (DC, contexte, fenêtre ou
non), chaque création de FBO, et la chaîne d'extensions WGL vue par le moteur. Ça permet de confirmer
l'hypothèse 1 avec le journal du joueur, sans carte NVIDIA chez nous.

## Comment tester sans carte NVIDIA

- Lui faire lancer le jeu avec `debug=1` dans `winfix.ini` et récupérer `winfix.log` et `crash.log` avec le
  diagnostic (`mods/diagnostic`) : on y verra les pbuffers et les changements de contexte.
- Chez nous : la Radeon annonce `WGL_ARB_pbuffer`, mais le moteur ne crée pas de pbuffer. Chercher dans
  `KernelGL.dll` (Ghidra) ce qui décide de créer un `PBuffer`, puis forcer ce chemin sur AMD (fausse chaîne
  d'extensions) pour reproduire la fuite de FBO.
- Lui envoyer une `dinput.dll` corrigée seule (il garde son `winfix.ini`), avec `debug=1`.

En attendant : `enabled=0` dans `winfix.ini` évite le crash, au prix de la fenêtre d'origine.

## Correctif (2026-12-09)

Reproduit sur un PC avec **RTX 2060, pilote 32.0.16.1088** (le même que le joueur), `nvidia=1 debug=1` :

- le moteur crée deux pbuffers 1024×1024 (`wglCreatePbufferARB`) et passe à chaque image du contexte de la fenêtre
  à celui du pbuffer (`glViewport 1,1 1022x1022`) ;
- `winfix.log` : « framebuffer de rendu 1440x1080 » deux fois par image, **3557 fois en 40 s** ; mémoire du
  processus de 117 à 1601 Mo en 40 s, puis gel et crash du pilote. **Hypothèse 1 confirmée.**
- `wglCreateBufferRegionARB` & co sont demandés au pilote mais jamais appelés (menus) : l'hypothèse 2 n'y est pour
  rien.

Correction faite : la **B** (A aurait retiré au moteur un effet qui passe par le pbuffer).

- `h_wglMakeCurrent` : le contexte est celui de la fenêtre si `WindowFromDC(dc) == g_hwnd` (ou la classe
  `techland_game_class`, quand le contexte est rendu courant pendant `CreateWindowExA`). `g_ctx` = ce contexte,
  `g_win_cur` = on y dessine. Pour un pbuffer : rien (pas de FBO créé ni lié). Contexte de la fenêtre posé sur un
  autre DC : FBO délié.
- `ensure_fbo`, `present`, `after_swap`, `map_buffer`, le suivi des viewports dans `h_glViewport` : seulement
  quand `on_window()` (contexte courant = `g_ctx` et `g_win_cur`). Le FBO n'est plus oublié au changement de
  contexte : il n'est recréé que si la fenêtre change de contexte (recréation par le moteur) ou de taille de rendu.
- La désactivation sur NVIDIA est retirée (la carte est seulement notée au journal). `nvidia=1` ne sert plus.
- `debug=1` note maintenant chaque `wglMakeCurrent` (40 premiers), les fonctions `wgl*` demandées par le moteur,
  les créations de pbuffer et les appels `buffer_region` (10 premiers).

Après correctif, même machine : 4 créations de FBO au lancement, puis plus aucune ; mémoire stable (≈ 97 Mo) ;
menus affichés normalement en fenêtre et en plein écran sans bord.

## Correctif provisoire (2026-12-06, retiré le 2026-12-09)

En attendant le vrai correctif, `winfix.c` se désactive tout seul quand un adaptateur d'affichage NVIDIA est présent
(`EnumDisplayDevicesA`, `VEN_10DE` ou « NVIDIA » dans le nom ; une carte NVIDIA à côté d'un Radeon intégré compte
aussi). Le journal note `carte NVIDIA : desactive (nvidia=1 pour forcer)`. Rien n'est écrit dans `winfix.ini` :
retirer ce test suffira à remettre winfix chez tous les joueurs NVIDIA.

- `nvidia=1` dans `winfix.ini` (section `[window]`) remet winfix sur une machine NVIDIA, pour tester un correctif.
- Désactivé (`enabled=0` ou NVIDIA), le DLL ne détourne plus rien de DirectInput : avant, la souris restait en mode
  non exclusif sans recalage, d'où la souris « bizarre » signalée avec `enabled=0`.
- Si un lancement précédent avec winfix a laissé `Fullscreen()` dans `Data\VideoSettings.scr` (`pending=1`), le
  fichier est remis comme à l'origine.
