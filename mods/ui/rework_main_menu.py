# Menu principal revu (2026-11-29) :
#  - « multijoueur » (avec sa manette 3D) mène au serveur en ligne ; le bouton « en ligne » (ID_ONLINE) disparaît ;
#  - « mods » (ID_MODS) quitte le menu principal pour l'écran Options (data/menu/scr/Options*.scr) ;
#  - « multi local » (ID_LOCAL, ajouté le 2026-11-30) dans Options : l'ancien multijoueur local ;
#  - « langue : FR » (ID_LANG, ajouté le 2026-12-03) dans Options : langue du jeu (ModLang) ;
#  - deux icônes à côté de options / quitter : site web (ID_SITE) et Discord (ID_DISCORD), texture P_Liens.png
#    (mods/art/make_link_icons.py).
# Relançable. Les Options*.scr sont repris de game_pristine à chaque fois.
# Usage : python mods/ui/rework_main_menu.py
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCR_DIR = os.path.join(ROOT, "mods", "data", "Data", "Menu", "scr")
PRISTINE_DIR = os.path.join(ROOT, "game_pristine", "Data", "Menu", "scr")

ORDER = ["ID_MATCH", "ID_CHAMPIONSHIPS", "ID_LEAGUE", "ID_SURVIVAL", "ID_EXTRA", "ID_MULTIPLAYER", "ID_PROFILE"]
STEP = 0.13
HEIGHT = 0.066
# icônes de la rangée du bas (x en fraction de la largeur du menu ; quitter -0.30, options -0.025)
ICONS = [("ID_SITE", 0.25125628, 0), ("ID_DISCORD", 0.5276382, 1)]
ICON_TEX = "data/menu/p_liens.png"


def load(path):
    return open(path, "rb").read().decode("cp1252").split("\r\n")


def save(path, lines):
    open(path, "wb").write("\r\n".join(lines).encode("cp1252"))
    print(path)


def button_block(lines, id_):
    i = next((k for k, l in enumerate(lines) if 'MenuButton("UIMenuButtonFlying","%s"' % id_ in l), None)
    if i is None:
        return None
    j = next(k for k in range(i, len(lines)) if "}// [UIMenuButtonFlying] %s" % id_ in lines[k])
    # commentaire « // [mod] ... » juste au-dessus, et ligne vide qui précède
    while i > 0 and lines[i - 1].strip().startswith("// [mod]"):
        i -= 1
    return i, j


def remove_button(lines, id_):
    b = button_block(lines, id_)
    if b is None:
        return lines
    i, j = b
    if i > 0 and lines[i - 1].strip() == "":
        i -= 1
    return lines[:i] + lines[j + 1:]


def set_first(lines, i, j, key, value):
    k = next(k for k in range(i, j) if lines[k].strip().startswith(key + "("))
    lines[k] = re.sub(r"%s\([^)]*\)" % key, "%s(%s)" % (key, value), lines[k])


def rect(col, row):
    x0, y0 = col * 64, row * 64
    return '"%s",256.0,256.0,%.1f,%.1f,%.1f,%.1f' % (ICON_TEX, x0, y0, x0 + 64, y0 + 64)


def main_menu(res):
    path = os.path.join(SCR_DIR, "Main%s.scr" % res)
    lines = load(path)
    for id_ in ("ID_ONLINE", "ID_MODS", "ID_SITE", "ID_DISCORD"):
        lines = remove_button(lines, id_)

    for n, id_ in enumerate(ORDER):
        i, j = button_block(lines, id_)
        set_first(lines, i, j, "LogicPos", "0.0,%s" % round(n * STEP, 4))
        k = next(k for k in range(i, j) if lines[k].strip().startswith("LogicSize("))
        lines[k] = re.sub(r"LogicSize\(([^,]*),[^)]*\)", r"LogicSize(\g<1>,%s)" % HEIGHT, lines[k])

    i, j = button_block(lines, "ID_OPTIONS")
    template = lines[i:j + 1]
    added = []
    for id_, x, col in ICONS:
        b = [l.replace("ID_OPTIONS", id_) for l in template]
        b = [re.sub(r'TextureRect\("[^"]*"[^)]*\)', "TextureRect(%s)" % rect(col, 0), l) for l in b]
        b = [re.sub(r'TextureHightlightRect\("[^"]*"[^)]*\)', "TextureHightlightRect(%s)" % rect(col, 1), l) for l in b]
        b = [re.sub(r'TextureCheckedRect\("[^"]*"[^)]*\)', "TextureCheckedRect(%s)" % rect(col, 2), l) for l in b]
        k = next(k for k in range(len(b)) if b[k].strip().startswith("LogicPos("))
        b[k] = re.sub(r"LogicPos\(([^,]*),", "LogicPos(%s," % x, b[k])
        name = "site web" if id_ == "ID_SITE" else "Discord"
        added += [" ", "      // [mod] icone %s (ModLinks)" % name] + b
    q = button_block(lines, "ID_QUIT")[1]
    lines = lines[:q + 1] + added + lines[q + 1:]
    save(path, lines)


def options(res):
    lines = load(os.path.join(PRISTINE_DIR, "Options%s.scr" % res))
    i, j = button_block(lines, "ID_MATCH")
    copy = [l.replace("ID_MATCH", "ID_MODS").replace("&&MenuOptionsMatch&&", "&&MenuMainMods&&") for l in lines[i:j + 1]]
    k = next(k for k in range(len(copy)) if copy[k].strip().startswith("LogicPos("))
    copy[k] = re.sub(r"LogicPos\([^)]*\)", "LogicPos(0.0,0.45)", copy[k])
    lines = lines[:j + 1] + [" ", "      // [mod] ecran Mods (MenuMods), deplace du menu principal"] + copy + lines[j + 1:]
    # « multi local » : l'ancien multijoueur sur un seul PC (écran 16), le bouton du menu principal menant en ligne
    i, j = button_block(lines, "ID_MODS")
    local = [l.replace("ID_MODS", "ID_LOCAL").replace("&&MenuMainMods&&", "&&MenuOptionsLocal&&") for l in lines[i:j + 1]
             if not l.strip().startswith("// [mod]")]
    k = next(k for k in range(len(local)) if local[k].strip().startswith("LogicPos("))
    local[k] = re.sub(r"LogicPos\([^)]*\)", "LogicPos(0.0,0.6)", local[k])
    lines = lines[:j + 1] + [" ", "      // [mod] multijoueur local (MenuOptions.OnLocal)"] + local + lines[j + 1:]
    # « langue : FR » : langue du jeu au prochain lancement (MenuOptions.OnLang, ModLang) ; texte posé par le Java
    i, j = button_block(lines, "ID_LOCAL")
    lang = [l.replace("ID_LOCAL", "ID_LANG").replace("&&MenuOptionsLocal&&", "&&MenuOptionsLang&&") for l in lines[i:j + 1]
            if not l.strip().startswith("// [mod]")]
    k = next(k for k in range(len(lang)) if lang[k].strip().startswith("LogicPos("))
    lang[k] = re.sub(r"LogicPos\([^)]*\)", "LogicPos(0.0,0.75)", lang[k])
    lines = lines[:j + 1] + [" ", "      // [mod] langue du jeu (MenuOptions.OnLang)"] + lang + lines[j + 1:]
    i, j = button_block(lines, "ID_BACK")
    set_first(lines, i, j, "LogicPos", "0.0,0.9")
    save(os.path.join(SCR_DIR, "Options%s.scr" % res), lines)


for r in ("640", "", "1024"):
    main_menu(r)
    options(r)
