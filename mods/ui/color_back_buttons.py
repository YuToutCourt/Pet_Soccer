# Met les boutons « retour / annuler / non / quitter » des menus en rouge (todo.md) : dans chaque bouton dont
# l'identifiant est dans BACK_IDS, la pilule jaune de P_Menu.png (normale et survolée) est remplacée par celle de
# P_MenuBack.png (mods/art/make_back_buttons.py). La texture « désactivé » (grise) ne change pas.
# Source : mods/data/Data/Menu/scr si l'écran y est déjà, sinon game_pristine ; résultat écrit dans mods/data
# (seulement les écrans qui changent). Idempotent : build.ps1 le relance à chaque build, après les autres
# générateurs d'écrans (make_*_scr.py) qui repartent parfois du .scr d'origine.
# Usage : python mods/ui/color_back_buttons.py
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PRISTINE = os.path.join(ROOT, "game_pristine", "Data", "Menu", "scr")
MODDED = os.path.join(ROOT, "mods", "data", "Data", "Menu", "scr")

BACK_IDS = {"ID_CANCEL", "ID_BACK", "ID_BACK_COLORS", "ID_EXIT", "ID_NO", "ID_QUIT"}
SWAP = {   # ligne d'origine -> ligne rouge (rectangles de make_back_buttons.py)
    b'TextureRect("data/menu/p_menu.png",1024.0,1024.0,801.0,1.0,1000.0,47.0)':
        b'TextureRect("data/menu/p_menuback.png",256.0,128.0,1.0,1.0,200.0,47.0)',
    b'TextureCheckedRect("data/menu/p_menu.png",1024.0,1024.0,203.0,946.0,402.0,992.0)':
        b'TextureCheckedRect("data/menu/p_menuback.png",256.0,128.0,1.0,65.0,200.0,111.0)',
}
BUTTON = re.compile(rb'Button\("\w+","(ID_\w+)"')


def patch(data):
    """Remplace les textures des boutons retour ; renvoie (nouveau contenu, nombre de lignes changées)."""
    lines = data.split(b"\n")       # les \r restent en fin de ligne : CRLF conservé tel quel
    current, changed = None, 0
    for i, line in enumerate(lines):
        m = BUTTON.search(line)
        if m:
            current = m.group(1).decode() if m.group(1).decode() in BACK_IDS else None
        stripped = line.strip()
        if current and stripped in SWAP:
            lines[i] = line.replace(stripped, SWAP[stripped])
            changed += 1
        if current and stripped.startswith(b"}//"):
            current = None
    return b"\n".join(lines), changed


def main():
    names = sorted(set(os.listdir(PRISTINE)) | set(os.listdir(MODDED)))
    total = 0
    for name in names:
        if not name.lower().endswith(".scr"):
            continue
        src = os.path.join(MODDED, name)
        if not os.path.exists(src):
            src = os.path.join(PRISTINE, name)
        with open(src, "rb") as f:
            data = f.read()
        new, changed = patch(data)
        if changed:
            with open(os.path.join(MODDED, name), "wb") as f:
                f.write(new)
            print("%-28s %d texture(s) en rouge" % (name, changed))
            total += changed
    print("total : %d" % total)


if __name__ == "__main__":
    main()
