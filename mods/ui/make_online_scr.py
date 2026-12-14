# Génère l'écran « en ligne » (data/menu/scr/Online{640,,1024}.scr), lu par MenuOnline :
# - accueil (hors salon) : état du serveur, cadre « partie classée » (ligne du joueur, gros bouton vert « partie
#   rapide »), cadres « entre amis » et « plus », voir home() ; MenuOnline cache alors les deux cadres suivants ;
# - cadre « salon » à gauche (dans un salon, ou « regarder ») : état du serveur, code du salon, « équipe » et
#   « tactique », puis stade et durée (« < valeur > ») ; en « regarder » la ligne « stade » choisit le match.
#   ID_ACTION3 et ID_ACTION4 restent toujours cachés (ligue et regarder sont sur l'accueil) ;
# - cadre « match » à droite : logo, équipe, nom et état de l'hôte et de l'invité, puis 3 lignes de message ;
#   en « regarder » il montre les matchs en cours (lignes ID_TOP*) ;
# - boutons ID_OK (« partie rapide » / « prêt » / « jouer ») et ID_CANCEL (« retour » / « annuler » / « quitter ») en bas.
# Polices, cadres, flèches et boutons du bas viennent d'Options > Match de chaque résolution ; le champ de saisie et les
# boutons du cadre viennent de l'écran de choix du profil (ChoosePlayer).
# Usage : python mods/ui/make_online_scr.py  ->  mods/data/Data/Menu/scr/Online*.scr
# Ses fonctions servent aussi à make_online_league_scr.py (écran de la ligue en ligne).
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SRC_DIR = os.path.join(ROOT, "game_pristine", "Data", "Menu", "scr")
OUT_DIR = os.path.join(ROOT, "mods", "data", "Data", "Menu", "scr")
MSG_ROWS = 3  # MenuOnline._MSG_ROWS
TOP_ROWS = 8  # MenuOnline._TOP_ROWS : lignes du classement
# TextPosFlags (une ligne, centré verticalement) : 16 gauche, 32 centre, 64 droite.
LEFT, CENTER, RIGHT = 18, 34, 66
LOGO = "data/menu/logos/T_Logo_Bullrusia.png"  # remplacé par MenuOnline
SMALL = "FLRomanSmall"  # petite police ajoutée par le mod dans SoccerFonts (14/16/21 px selon la résolution)
ROW_H = 0.053333335
ACTION_WIDTH = 0.3  # boutons du cadre (0,249 dans ChoosePlayer) : en 640, « rejoindre » dépassait et perdait son fond
ACTION_HEIGHT = 0.075  # 0,08 dans ChoosePlayer : trois boutons doivent tenir au-dessus des deux lignes de réglage


def read(name):
    return open(os.path.join(SRC_DIR, name), "rb").read().decode("cp1252").replace("\r\n", "\n").split("\n")


def block(lines, start_marker, end_marker):
    """Lignes de start_marker à end_marker inclus (première occurrence)."""
    i = next(k for k, l in enumerate(lines) if start_marker in l)
    j = next(k for k in range(i, len(lines)) if end_marker in lines[k])
    return lines[i:j + 1]


def first(lines, prefix):
    return next(l.strip() for l in lines if l.strip().startswith(prefix))


def indent_block(lines, n):
    """Réindente un bloc d'éléments en suivant les accolades."""
    out, depth = [], n
    for l in lines:
        s = l.strip()
        if s.startswith("}"):
            depth -= 1
        out.append("   " * depth + s if s else "")
        if s == "{":
            depth += 1
    return out


def common(x, y, w, h, mouse=0):
    return [
        "LogicSize(%s,%s)" % (w, h),
        "LogicPos(%s,%s)" % (x, y),
        "Mouse(%d)" % mouse,
        "Keyboard(0)",
        "Joy(0)",
        "Visible(1)",
        "ParentPositioning(1)",
        "ParentCenteringX(0)",
        "ParentCenteringY(0)",
        "ParentSizingX(0)",
        "ParentSizingY(0)",
    ]


def static(id_, text, font, flags, x, y, w, h, extra=()):
    body = ['Text("%s")' % text, "TextColor(1.0,1.0,1.0)", 'Font("%s")' % font, "TextPosFlags(%d)" % flags]
    body += common(x, y, w, h) + list(extra)
    return ['Static("UIStatic","%s","Specific")' % id_, "{"] + body + ['}// [UIStatic] %s' % id_]


def window(id_, x, y, w, h):
    body = common(x, y, w, h, mouse=1) + ['Texture("%s")' % LOGO]
    return ['Window("UIWindow","%s","Specific")' % id_, "{"] + body + ['}// [UIWindow] %s' % id_]


def frame(id_, text, jazz, deco, x, y, w, h, children):
    body = ['Text("%s")' % text, "TextColor(1.0,1.0,1.0)", 'Font("%s")' % jazz, "TextPosFlags(33)"]
    body += common(x, y, w, h, mouse=1) + deco
    out = ['Static("UIStatic","%s","Specific")' % id_, "{"] + body + [""]
    for c in children:
        out += c + [""]
    return out + ['}// [UIStatic] %s' % id_]


def clone(src, kind, old_id, new_id, text, pos, size=None, center_x=None):
    """Copie d'un bouton ou d'un champ de saisie : nouvel identifiant, texte, position (et taille, centrage)."""
    out = []
    for l in src:
        s = l.strip()
        if s.startswith('Button("%s","%s"' % (kind, old_id)):
            s = 'Button("%s","%s","%s","Specific")' % (kind, new_id, text)
        elif s.startswith("Text("):
            s = 'Text("%s")' % text
        elif s.startswith("LogicPos("):
            s = "LogicPos(%s,%s)" % pos
        elif s.startswith("LogicSize(") and size:
            s = "LogicSize(%s,%s)" % size
        elif s.startswith("ParentCenteringX(") and center_x is not None:
            s = "ParentCenteringX(%d)" % center_x
        elif s.startswith("}// [%s]" % kind):
            s = "}// [%s] %s" % (kind, new_id)
        out.append(s)
    return out


def row(trigger, value_deco, roman, prefix, label, y):
    """Une ligne « libellé  <  valeur  > » (positions en fraction du cadre, tailles en fraction de l'écran)."""
    return [
        static("ID_%s_LABEL" % prefix, label, roman, LEFT, 0.06, y, 0.1, ROW_H),
        clone(trigger, "UIButtonFlying", "ID_COMBO_TRIGGER", "ID_%s_PREV" % prefix, "<", (0.31, y - 0.005)),
        static("ID_%s_VALUE" % prefix, "", SMALL, CENTER, 0.43, y, 0.135, ROW_H, value_deco),
        clone(trigger, "UIButtonFlying", "ID_COMBO_TRIGGER", "ID_%s_NEXT" % prefix, ">", (0.8, y - 0.005)),
    ]


# Menu du bas : (largeur du menu, largeur de ses deux boutons) en fraction de l'écran, par résolution. Les boutons
# font 0,249 à l'origine ; en 640 la police est plus grosse par rapport à l'écran, il faut plus large.
MENU_SIZES = {"640": (0.92, 0.44), "": (0.84, 0.4), "1024": (0.84, 0.4)}


def spread_menu(menu, res):
    """Élargit et écarte les deux boutons du bas pour « partie rapide » : un texte plus large que son bouton
    perd son fond jaune (le moteur ne le dessine plus) et mordait sur « retour ».
    Le menu (centré) s'élargit, ID_OK reste à son bord gauche, ID_CANCEL va à son bord droit."""
    menu_w, button_w = MENU_SIZES[res]
    out, seen_size, button, widened = [], False, None, 0
    for l in menu:
        s = l.strip()
        if s.startswith("MenuButton("):
            button = s.split('"')[3]
        if s.startswith("LogicSize("):
            h = s[10:-1].split(",")[1]
            if not seen_size:
                seen_size = True
                l = l.replace(s, "LogicSize(%s,%s)" % (menu_w, h))
            else:
                widened += 1
                l = l.replace(s, "LogicSize(%s,%s)" % (button_w, h))
        if s.startswith("LogicPos(") and button == "ID_CANCEL":
            l = l.replace(s, "LogicPos(%s,0.0)" % round((menu_w - button_w) / menu_w, 5))
        out.append(l)
    assert seen_size and widened == 2
    return out


# Accueil (hors salon, MenuOnline le montre à la place des deux cadres) : l'état du serveur, puis le cadre « partie
# classée » (la ligne du joueur, le gros bouton vert « partie rapide » ID_QUICK, deux lignes de message), puis deux
# petits cadres : « entre amis » (code, rejoindre, créer) et « plus » (ligue, tournoi, regarder). Les textes sont dans des
# cadres : posés sur le ballon blanc du fond, ils ne se lisaient pas. Positions et tailles en fraction de l'écran
# (converties en fraction du cadre dedans).
QUICK_TEX = "data/menu/p_menuquick.png"  # mods/art/make_quick_button.py (planche 512x256, rectangles RECTS)
QUICK_IDLE = (2.0, 2.0, 400.0, 94.0)
QUICK_HIGHLIGHT = (2.0, 130.0, 400.0, 222.0)
QUICK_SIZE = (0.5, 0.1)
RANKED_TOP, RANKED_H = 0.215, 0.315
RANKED_X, RANKED_W = 0.0375, 0.925
HOME_TOP = 0.545  # haut des deux petits cadres
HOME_H = 0.335
FRIENDS_X, FRIENDS_W = 0.0375, 0.56
MORE_X, MORE_W = 0.6375, 0.325
# boutons des petits cadres : en 640 la police est plus grosse par rapport à l'écran (« rejoindre » à 0,249 dépassait)
HOME_BUTTON_W = {"640": 0.29, "": 0.26, "1024": 0.26}


def quick_button(button, y):
    """Le bouton « partie rapide » : copie d'un bouton du cadre, en vert et plus grand. Même police que les autres
    boutons : une police Jazz plus grosse ajoutée dans SoccerFonts perdait des lettres (« p rt  r pd »)."""
    out = clone(button, "UIButtonFlying", "ID_OK", "ID_QUICK", "&&OnlineQuick&&", (0.0, y), QUICK_SIZE, center_x=1)
    rect = lambda r: "%s\",512.0,256.0,%s,%s,%s,%s" % ((QUICK_TEX,) + r)
    for i, l in enumerate(out):
        if l.startswith("TextureRect("):
            out[i] = 'TextureRect("%s)' % rect(QUICK_IDLE)
        elif l.startswith("TextureCheckedRect("):
            out[i] = 'TextureCheckedRect("%s)' % rect(QUICK_HIGHLIGHT)
    assert sum(l.startswith(("TextureRect(", "TextureCheckedRect(")) for l in out) == 2
    return out


def home(res, button, edit, roman, jazz, deco):
    bw = HOME_BUTTON_W[res]
    bh = ACTION_HEIGHT
    fy = lambda y: round(y / HOME_H, 5)  # hauteur dans le cadre -> fraction du cadre

    # « entre amis » : « code [____] [rejoindre] », puis « [créer] » centré
    fx = lambda x: round(x / FRIENDS_W, 5)
    edit_w = FRIENDS_W - 0.02 - 0.1 - 0.015 - bw - 0.02
    friends = [
        static("ID_HOME_CODE_LABEL", "&&OnlineCode&&", roman, LEFT, fx(0.025), fy(0.1), 0.1, ROW_H),
        clone(edit, "UIEdit", "ID_EDIT", "ID_HOME_CODE", "", (fx(0.12), fy(0.1)), (round(edit_w, 4), 0.055), center_x=0),
        clone(button, "UIButtonFlying", "ID_OK", "ID_HOME_JOIN", "&&OnlineJoin&&",
              (fx(FRIENDS_W - 0.02 - bw), fy(0.09)), (bw, bh), center_x=0),
        clone(button, "UIButtonFlying", "ID_OK", "ID_HOME_CREATE", "&&OnlineCreate&&", (0.0, fy(0.215)), (bw, bh)),
    ]
    # trois boutons serrés (0,087 de pas pour 0,075 de haut) : ligue, tournoi (MenuOnlineCup), regarder
    more = [
        clone(button, "UIButtonFlying", "ID_OK", "ID_HOME_LEAGUE", "&&OnlineLeague&&", (0.0, fy(0.068)), (bw, bh)),
        clone(button, "UIButtonFlying", "ID_OK", "ID_HOME_CUP", "&&OnlineCup&&", (0.0, fy(0.155)), (bw, bh)),
        clone(button, "UIButtonFlying", "ID_OK", "ID_HOME_WATCH", "&&OnlineWatch&&", (0.0, fy(0.242)), (bw, bh)),
    ]
    ry = lambda y: round(y / RANKED_H, 5)
    line_x, line_w = 0.01, RANKED_W - 0.02  # x en fraction du cadre, largeur en fraction de l'écran
    ranked = [
        static("ID_HOME_ME", "", roman, CENTER, line_x, ry(0.072), line_w, 0.045),
        quick_button(button, ry(0.12)),
        static("ID_HOME_MSG0", "", SMALL, CENTER, line_x, ry(0.232), line_w, 0.04),
        static("ID_HOME_MSG1", "", SMALL, CENTER, line_x, ry(0.27), line_w, 0.04),
    ]
    return [
        static("ID_HOME_STATUS", "", SMALL, CENTER, 0.0375, 0.172, 0.925, 0.04),
        frame("ID_HOME_RANKED", "&&OnlineFrameRanked&&", jazz, deco, RANKED_X, RANKED_TOP, RANKED_W, RANKED_H, ranked),
        frame("ID_HOME_FRIENDS", "&&OnlineFrameFriends&&", jazz, deco, FRIENDS_X, HOME_TOP, FRIENDS_W, HOME_H, friends),
        frame("ID_HOME_MORE", "&&OnlineFrameMore&&", jazz, deco, MORE_X, HOME_TOP, MORE_W, HOME_H, more),
    ]


def build(res):
    src = read("OptionsMatch%s.scr" % res)
    player = read("ChoosePlayer%s.scr" % res)

    header = src[:next(k for k, l in enumerate(src) if l.startswith("Interface("))]
    iface = block(src, 'Interface("UI_OPTIONS_MATCH")', 'Menu("UIMenu","ID_MENU"')[:-1]
    iface = [l.replace("UI_OPTIONS_MATCH", "UI_ONLINE") for l in iface]
    menu = block(src, 'Menu("UIMenu","ID_MENU"', "}// [UIMenu] ID_MENU")
    menu = [l.replace("&&MenuOK&&", "&&OnlineReady&&").replace("&&MenuCancel&&", "&&MenuBack&&") for l in menu]
    menu = spread_menu(menu, res)
    footer = src[next(k for k, l in enumerate(src) if l.strip().startswith("EditTexture(")):]
    frame_src = block(src, 'Static("UIStatic","ID_FRAME"', 'ControlObject("UIComboBox"')
    deco = [first(frame_src, "FrameCornerSize("), first(frame_src, "TextureRect(")]
    jazz = first(frame_src, "Font(")[6:-2]
    trigger = block(src, 'Button("UIButtonFlying","ID_COMBO_TRIGGER"', "}// [UIButtonFlying] ID_COMBO_TRIGGER")
    combo_text = block(src, 'Static("UIStatic","ID_COMBO_TEXT"', "}// [UIStatic] ID_COMBO_TEXT")
    roman = first(combo_text, "Font(")[6:-2]
    value_deco = [first(combo_text, "FrameCornerSize("), first(combo_text, "TextureRect(")]
    button = block(player, 'Button("UIButtonFlying","ID_OK"', "}// [UIButtonFlying] ID_OK")
    edit = block(player, 'Button("UIEdit","ID_EDIT"', "}// [UIEdit] ID_EDIT")

    # cadre gauche : le salon. Positions = fraction du cadre (0,38 de large), tailles = fraction de l'écran.
    left = [
        static("ID_STATUS", "", SMALL, CENTER, 0.03, 0.13, 0.357, 0.045),
        static("ID_CODE_LABEL", "&&OnlineCode&&", roman, LEFT, 0.06, 0.24, 0.1, ROW_H),
        clone(edit, "UIEdit", "ID_EDIT", "ID_CODE", "", (0.43, 0.24), (0.135, 0.055), center_x=0),
        clone(button, "UIButtonFlying", "ID_OK", "ID_ACTION1", "&&OnlineCreate&&", (0.0, 0.34), (ACTION_WIDTH, ACTION_HEIGHT)),
        clone(button, "UIButtonFlying", "ID_OK", "ID_ACTION2", "&&OnlineJoin&&", (0.0, 0.465), (ACTION_WIDTH, ACTION_HEIGHT)),
        clone(button, "UIButtonFlying", "ID_OK", "ID_ACTION3", "&&OnlineLeague&&", (0.0, 0.59), (ACTION_WIDTH, ACTION_HEIGHT)),
    ]
    left += row(trigger, value_deco, roman, "STADIUM", "&&OnlineStadium&&", 0.73)
    left += row(trigger, value_deco, roman, "TIME", "&&OnlineTime&&", 0.85)
    # hors salon, à la place de la ligne « durée » (cachée) : « regarder » / « classement », qui fait montrer au
    # cadre de droite les matchs en cours ; la ligne « stade » sert alors à choisir le match (« < 2 / 3 > »)
    left.append(clone(button, "UIButtonFlying", "ID_OK", "ID_ACTION4", "&&OnlineWatch&&", (0.0, 0.835), (ACTION_WIDTH, ACTION_HEIGHT)))

    # cadre droit : l'hôte sur la moitié gauche, l'invité sur la moitié droite, puis les messages.
    # Positions = fraction du cadre (0,5325 de large), tailles = fraction de l'écran.
    right = [
        window("ID_LOGO_1", 0.147, 0.13, 0.11, 0.14667),
        window("ID_LOGO_2", 0.646, 0.13, 0.11, 0.14667),
        static("ID_VS", "&&SurvivalVs&&", roman, CENTER, 0.4, 0.21, 0.1, 0.045),
    ]
    for n, x in ((1, 0.0), (2, 0.5)):
        right += [
            static("ID_NAME_%d" % n, "", SMALL, CENTER, x, 0.36, 0.2662, 0.045),
            static("ID_PLAYER_%d" % n, "", SMALL, CENTER, x, 0.435, 0.2662, 0.045),
            static("ID_READY_%d" % n, "", SMALL, CENTER, x, 0.51, 0.2662, 0.045),
        ]
    for r in range(MSG_ROWS):
        y = round(0.65 + r * 0.085, 4)
        right.append(static("ID_MSG%d" % r, "", SMALL, CENTER, 0.012, y, 0.52, 0.045))
    # classement de l'Elo en ligne : affiché hors salon, à la place des deux équipes (vides à ce moment-là).
    # Une ligne = rang et nom à gauche, Elo et bilan à droite ; puis la ligne du joueur.
    for r in range(TOP_ROWS):
        y = round(0.115 + r * 0.058, 4)
        right.append(static("ID_TOP%d_NAME" % r, "", SMALL, LEFT, 0.06, y, 0.25, 0.04))
        right.append(static("ID_TOP%d_ELO" % r, "", SMALL, RIGHT, 0.53, y, 0.22, 0.04))
    right.append(static("ID_TOP_ME", "", SMALL, CENTER, 0.012, 0.585, 0.52, 0.04))

    out = header + iface
    out += indent_block(menu, 1) + [""]
    out += indent_block(static("ID_TITLE", "&&OnlineTitle&&", jazz, CENTER, 0.0375, 0.1, 0.925, 0.08), 1) + [""]
    out += indent_block(frame("ID_FRAME_ROOM", "&&OnlineFrameRoom&&", jazz, deco, 0.0375, 0.20833331, 0.38, 0.68833333, left), 1) + [""]
    out += indent_block(frame("ID_FRAME_MATCH", "&&OnlineFrameMatch&&", jazz, deco, 0.43, 0.20833331, 0.5325, 0.68833333, right), 1) + [""]
    for elem in home(res, button, edit, roman, jazz, deco):
        out += indent_block(elem, 1) + [""]
    out += footer

    path = os.path.join(OUT_DIR, "Online%s.scr" % res)
    open(path, "wb").write("\r\n".join(out).encode("cp1252"))
    print(path)


if __name__ == "__main__":
    for res in ("640", "", "1024"):
        build(res)
