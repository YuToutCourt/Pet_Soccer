# Format `.3DA` (modèles de ChromeEngine)

Relevé le 2026-12-04 dans `ChromeEngine.dll` et sur `mis.3DA` / `pantera.3DA`. Outils : `mods\art\tda\`.

## Lecture par le moteur
- `FUN_10058f70` (MeshList) lit tout le fichier en mémoire, puis `FUN_10179690` vérifie `3DA_` + version `0x101` et
  ajoute l'adresse de base à chaque offset : **le fichier est une image mémoire, tous les « pointeurs » sont des
  offsets absolus**. Le chaînage des nœuds (`+0x98`) est relatif au nœud.
- `FUN_10059130` (Load3DAMaterials) : matériaux. `FUN_1002d390` (CMesh3DA::CreateMeshHierarchy) : hiérarchie ; un
  nœud dont le nom commence par `Bip` devient un os (type 4).
- `<modèle>.ini` (même nom, à côté) : découpage des animations en plages d'images (`bieganie (265 285)`…).
- `<modèle>.3DA.normals` : normales par sommet skinné, dans l'espace de chacun de ses deux os.

## En-tête
| Offset | Contenu |
|---|---|
| 0x00 | `3DA_` |
| 0x04 | version `0x101` |
| 0x08 | nombre de nœuds |
| 0x0C | nombre d'images d'animation (3040 ours, 3058 panthère) |
| 0x10 | 32 matériaux de 0xA4 octets (nom de texture en tête, nombre d'étages à +0xA0) |
| 0x1490 | nombre de matériaux |
| 0x1494 | total des faces (tous nœuds) |
| 0x1498 | total des sommets (tous nœuds) |
| 0x149C | offset du premier nœud |
| 0x14A0 | boîte englobante globale (6 floats) |

## Nœud (en-tête de 0x9C octets)
| Offset | Contenu |
|---|---|
| 0x00 | type : 1 maillage fixe, 2 maillage skinné, 3 repère (dummy), 4 os |
| 0x04 | nom (32 octets) |
| 0x24 | V sommets, 0x28 F faces, 0x30 F (faces de texture), 0x40 T sommets de texture |
| 0x50 | boîte englobante (6 floats) |
| 0x68 | parent (u16, 0xFFFF = aucun) |
| 0x6C / 0x70 / 0x74 | pistes position / rotation / échelle (en-tête : vtable, type de clé 1..4, dimension, offset des données) |
| 0x7C | faces : F × 3 u16 |
| 0x80 | matériau par face : F × u16 |
| 0x84 | faces de texture : F × 3 u16 (index dans les UV) |
| 0x88 | UV : T × 2 float (origine en haut à gauche) |
| 0x8C | sommets : V × 3 float (espace du nœud) |
| 0x90 | normales : V × 3 float |
| 0x94 | skin (type 2) : V × 36 octets |
| 0x98 | offset du nœud suivant (relatif) |

Skin : `u16 os0, u16 os1` (index de nœud), `float[3]` position dans l'espace de os0, `float[3]` dans celui de os1,
`float w0, w1`. Deux os au plus ; un sommet rattaché à un seul os a souvent os0 = os1 avec 0,5 + 0,5.

Repère : Y en haut, Z vers l'avant (museau), X sur le côté. Axe X local des os Biped = le long de l'os.
Les trois maillages skinnés (`mis_0/1/2`) sont des niveaux de détail. Les os gardent un petit maillage (boîte Biped).

## Écrire un nouveau maillage (`tda.Model.replace_meshes`)
- Les tableaux neufs sont ajoutés en fin de fichier et seuls l'en-tête du nœud maillage (compteurs, boîte,
  pointeurs 0x7C..0x94) et les totaux de l'en-tête changent : **aucun os ni aucune piste d'animation n'est déplacé**,
  donc les animations n'ont pas besoin d'être décodées.
- Les positions par os du skin viennent des matrices de liaison (`bind_matrices`) : similitude (échelle, rotation,
  translation) ajustée par os sur les sommets d'origine rattachés à un seul os (erreur médiane 0,003 unité). Le maillage
  de l'ours a une échelle propre de 1,13 (piste d'échelle du nœud), d'où l'échelle 0,885 des matrices.
- Contrôlé en jeu le 2026-12-04 : ours à grosse tête, puis Panda et Tigre en match IA contre IA (têtes neuves
  comprises).
- Le matériau d'une face (`+0x80`) désigne une texture : prendre celui de la peau (la panthère a le sifflet en 0).

## Retouches en place
- Pièces fixes (type 1, ex. yeux `Oko_*`) : `Model.collapse_static` ramène leurs sommets en un point.

## Outils (`mods\art\tda\`, Python du système avec numpy et Pillow ; Blender `D:\Blender` pour les rendus)
| Fichier | Rôle |
|---|---|
| `tda.py` | lecture, matrices de liaison, skin, réécriture |
| `tda_blender.py` | import dans Blender (armature, LOD, UV, groupes, texture) et rendus de contrôle |
| `headgen.py` | têtes neuves : formes implicites, maillage par rayons, dépliage, peinture cuite |
| `make_animal_meshes.py` | Panda et Tigre → `mods\data\Data\Meshes\Animals` + `heads\*_head.png` |
| `view_new.py`, `montage.py` | rendus avant/après (`blender -b --python view_new.py -- <sortie> <dossier>`) |
| `selftest.py`, `test_bighead.py` | contrôles du format |
