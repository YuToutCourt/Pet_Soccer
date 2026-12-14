# Génère les deux écrans du mode Ligue (ligue + playoffs à double élimination), à partir d'Options > Match
# de chaque résolution (polices, cadres et boutons d'origine) :
# - League{640,,1024}.scr (MenuLeague) : classement de la ligue avec logos à gauche (ROWS lignes),
#   prochain match et résultats de la dernière journée à droite ;
# - LeagueBracket{640,,1024}.scr (MenuLeagueBracket) : tableau des gagnants en haut, des perdants en bas
#   (cases « logo score logo » reliées par des traits), grande finale (et revanche) à droite, deux lignes de message en bas.
# Le voile « info » (ID_INFO_SCREEN, texte clignotant) est repris des écrans de championnat d'origine.
# Usage : python mods/ui/make_league_scr.py  ->  mods/data/Data/Menu/scr/League*.scr
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SRC_DIR = os.path.join(ROOT, "game_pristine", "Data", "Menu", "scr")
OUT_DIR = os.path.join(ROOT, "mods", "data", "Data", "Menu", "scr")
ROWS = 16  # MenuLeague._ROWS (équipes de la ligue)
RESULTS = 7  # MenuLeague._RESULTS (matchs d'une journée)
WB_ROUNDS, LB_ROUNDS = 3, 4  # tableau prévu pour 8 qualifiés au plus (MenuLeagueBracket)
# TextPosFlags (une ligne, centré verticalement) : 16 gauche, 32 centre, 64 droite.
LEFT, CENTER, RIGHT = 18, 34, 66
LOGO = "data/menu/logos/T_Logo_Bullrusia.png"  # remplacé par le code
SMALL = "FLRomanSmall"  # petite police ajoutée par le mod (SoccerFonts)
# cadres (position et taille en fraction de l'écran, comme les autres écrans du mod) ; le logo Pet Soccer du fond
# est caché sur ces deux écrans (MenuLeague.ShowBackLogo) : titre et cadres remontent
TITLE_Y = 0.012
FRAME_Y, FRAME_H, FRAME_W = 0.09, 0.806, 0.925


def block(lines, start_marker, end_marker):
    i = next(k for k, l in enumerate(lines) if start_marker in l)
    j = next(k for k in range(i, len(lines)) if end_marker in lines[k])
    return lines[i:j + 1]


def first(lines, prefix):
    return next(l.strip() for l in lines if l.strip().startswith(prefix))


def indent_block(lines, n):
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
        "LogicSize(%s,%s)" % (round(w, 5), round(h, 5)),
        "LogicPos(%s,%s)" % (round(x, 5), round(y, 5)),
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


def static(id_, text, font, flags, x, y, w, h):
    body = ['Text("%s")' % text, "TextColor(1.0,1.0,1.0)", 'Font("%s")' % font, "TextPosFlags(%d)" % flags]
    body += common(x, y, w, h)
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


def read(name):
    return open(os.path.join(SRC_DIR, name), "rb").read().decode("cp1252").replace("\r\n", "\n").split("\n")


def template(res, ui_name, ok_text, cancel_text):
    src = read("OptionsMatch%s.scr" % res)
    header = src[:next(k for k, l in enumerate(src) if l.startswith("Interface("))]
    iface = block(src, 'Interface("UI_OPTIONS_MATCH")', 'Menu("UIMenu","ID_MENU"')[:-1]
    iface = [l.replace("UI_OPTIONS_MATCH", ui_name) for l in iface]
    menu = block(src, 'Menu("UIMenu","ID_MENU"', "}// [UIMenu] ID_MENU")
    menu = [l.replace("&&MenuOK&&", ok_text).replace("&&MenuCancel&&", cancel_text) for l in menu]
    footer = src[next(k for k, l in enumerate(src) if l.strip().startswith("EditTexture(")):]
    frame_src = block(src, 'Static("UIStatic","ID_FRAME"', 'ControlObject("UIComboBox"')
    deco = [first(frame_src, "FrameCornerSize("), first(frame_src, "TextureRect(")]
    jazz = first(frame_src, "Font(")[6:-2]
    roman = first(src, 'Font("FLRoman')[6:-2]
    # voile d'information des écrans de championnat d'origine (texte clignotant au centre)
    info = block(read("Championships%s.scr" % res), 'Static("UIStatic","ID_INFO_SCREEN"', "}// [UIStatic] ID_INFO_SCREEN")
    return header, iface, menu, footer, deco, jazz, roman, info


def write(name, out):
    path = os.path.join(OUT_DIR, name)
    open(path, "wb").write("\r\n".join(out).encode("cp1252"))
    print(path)


def build_league(res):
    header, iface, menu, footer, deco, jazz, roman, info = template(res, "UI_LEAGUE", "&&LeaguePlay&&", "&&MenuBack&&")
    # classement : colonnes (id, texte d'en-tête, x en fraction du cadre, largeur en fraction de l'écran, alignement)
    cols = [
        ("POS", "#", 0.015, 0.03, RIGHT),
        ("TEAM", "&&LeagueColTeam&&", 0.135, 0.18, LEFT),
        ("P", "&&LeagueColPlayed&&", 0.44, 0.035, CENTER),
        ("W", "&&LeagueColWon&&", 0.51, 0.035, CENTER),
        ("D", "&&LeagueColDrawn&&", 0.58, 0.035, CENTER),
        ("L", "&&LeagueColLost&&", 0.65, 0.035, CENTER),
        ("GOALS", "&&LeagueColGoals&&", 0.72, 0.065, CENTER),
        ("DIFF", "&&LeagueColDiff&&", 0.835, 0.04, CENTER),
        ("PTS", "&&LeagueColPoints&&", 0.915, 0.04, CENTER),
    ]
    table = []
    for cid, text, x, w, flags in cols:
        table.append(static("ID_TH_%s" % cid, text, SMALL, flags, x, 0.075, w, 0.03))
    for r in range(ROWS):
        y = round(0.125 + r * 0.76 / (ROWS - 1), 4)
        for cid, text, x, w, flags in cols:
            table.append(static("ID_T%d_%s" % (r, cid), "", SMALL, flags, x, y, w, 0.03))
        # petit logo entre la place et le nom (MenuLeague : ID_T<r>_LOGO)
        table.append(window("ID_T%d_LOGO" % r, 0.075, round(y - (0.034 - 0.03) / 2 / FRAME_H, 4), 0.0255, 0.034))

    # prochain match (logos, noms), puis résultats de la dernière journée et un message
    side = [
        window("ID_LOGO_1", 0.122, 0.085, 0.08, 0.10667),
        window("ID_LOGO_2", 0.622, 0.085, 0.08, 0.10667),
        static("ID_VS", "&&SurvivalVs&&", SMALL, CENTER, 0.4, 0.15, 0.0625, 0.03),
        static("ID_NAME_1", "", SMALL, CENTER, 0.0, 0.26, 0.15625, 0.03),
        static("ID_NAME_2", "", SMALL, CENTER, 0.5, 0.26, 0.15625, 0.03),
        static("ID_ROUND_TITLE", "", roman, CENTER, 0.03, 0.355, 0.29, 0.04),
    ]
    for r in range(RESULTS):
        side.append(static("ID_RES%d" % r, "", SMALL, CENTER, 0.03, 0.42 + r * 0.062, 0.29, 0.03))
    side.append(static("ID_MSG", "", SMALL, CENTER, 0.03, 0.885, 0.29, 0.03))

    out = header + iface
    out += indent_block(info, 1) + [""]
    out += indent_block(menu, 1) + [""]
    out += indent_block(static("ID_TITLE", "&&LeagueTitle&&", jazz, CENTER, 0.0375, TITLE_Y, 0.925, 0.08), 1) + [""]
    out += indent_block(frame("ID_FRAME_TABLE", "&&LeagueFrameTable&&", jazz, deco, 0.0375, FRAME_Y, 0.6, FRAME_H, table), 1) + [""]
    out += indent_block(frame("ID_FRAME_MATCH", "&&LeagueFrameNext&&", jazz, deco, 0.65, FRAME_Y, 0.3125, FRAME_H, side), 1)
    out += footer
    write("League%s.scr" % res, out)


def line(id_, x, y, w, h, vertical):
    # trait du tableau : bout de l'accolade des écrans de coupe (p_menu.png), étiré
    rect = "966.0,72.0,967.0,78.0" if vertical else "958.0,70.0,964.0,71.0"
    body = common(x, y, w, h) + ['TextureRect("p_menu.png",1024.0,1024.0,%s)' % rect]
    return ['Window("UIWindow","%s","Specific")' % id_, "{"] + body + ['}// [UIWindow] %s' % id_]


def box(id_, x, y, w, h):
    # case d'un match, comme les cases des écrans de coupe
    body = ['Text("")', "TextColor(1.0,1.0,1.0)", 'Font("%s")' % SMALL, "TextPosFlags(34)"]
    body += common(x, y, w, h) + ["FrameCornerSize(3,3)", 'TextureRect("p_menu.png",1024.0,1024.0,943.0,59.0,952.0,68.0)']
    return ['Static("UIStatic","%s","Specific")' % id_, "{"] + body + ['}// [UIStatic] %s' % id_]


# liens « le vainqueur va vers » (case de départ, case d'arrivée), mêmes indices que MenuLeagueBracket._LINKS ;
# le code n'affiche que ceux du tableau réel (8 ou 4 qualifiés)
LINKS = [
    ("W0_0", "W1_0"), ("W0_1", "W1_0"), ("W0_2", "W1_1"), ("W0_3", "W1_1"),
    ("W1_0", "W2_0"), ("W1_1", "W2_0"), ("W1_0", "G"), ("W2_0", "G"),
    ("L0_0", "L1_0"), ("L0_1", "L1_1"), ("L1_0", "L2_0"), ("L1_1", "L2_0"), ("L1_0", "G"),
    ("L2_0", "L3_0"), ("L3_0", "G"),
]


def build_bracket(res):
    header, iface, menu, footer, deco, jazz, roman, info = template(res, "UI_LEAGUE_BRACKET", "&&LeaguePlay&&", "&&MenuBack&&")
    # positions en fraction du cadre, tailles en fraction de l'écran (cadre : FW x FRAME_H de l'écran)
    fw, fh = FRAME_W, FRAME_H
    col_w = 0.197  # 5 colonnes : 3 tours des gagnants / 4 des perdants, puis la grande finale
    col_x = [0.012 + c * col_w for c in range(5)]
    line_h = 0.03
    # case : logo A, score, logo B (pas de noms) ; « ? » à la place d'un logo encore inconnu
    pad, logo_w, logo_h, score_w, box_h = 0.007, 0.036, 0.048, 0.065, 0.06
    box_w = 2 * pad + 2 * logo_w + score_w
    th = 0.003  # épaisseur des traits
    kids, lines, pos = [], [], {}

    def slot(prefix, c, y):
        x = col_x[c]
        pos[prefix] = (x, y)
        ly = y + (box_h - logo_h) / 2 / fh
        ty = y + (box_h - line_h) / 2 / fh
        ax = x + pad / fw
        bx = ax + (logo_w + score_w) / fw
        # la case en dernier : le moteur dessine les premiers éléments par-dessus les suivants
        return [
            window("ID_%s_AL" % prefix, ax, ly, logo_w, logo_h),
            static("ID_%s_AN" % prefix, "", SMALL, CENTER, ax, ty, logo_w, line_h),
            static("ID_%s_S" % prefix, "", SMALL, CENTER, ax + logo_w / fw, ty, score_w, line_h),
            window("ID_%s_BL" % prefix, bx, ly, logo_w, logo_h),
            static("ID_%s_BN" % prefix, "", SMALL, CENTER, bx, ty, logo_w, line_h),
            box("ID_%s_BOX" % prefix, x, y, box_w, box_h),
        ]

    def header_(id_, c, y):
        return static(id_, "", SMALL, LEFT, col_x[c], y, 0.175, line_h)

    # tableau des gagnants : 4 matchs au 1er tour, puis chaque match au milieu des deux dont il vient
    wb_y = [[0.12 + i * 0.098 for i in range(4)]]
    for r in range(1, WB_ROUNDS):
        prev = wb_y[-1]
        wb_y.append([(prev[2 * i] + prev[2 * i + 1]) / 2 for i in range(len(prev) // 2)])
    for r in range(WB_ROUNDS):
        kids.append(header_("ID_WH%d" % r, r, 0.07))
        for i, y in enumerate(wb_y[r]):
            kids += slot("W%d_%d" % (r, i), r, y)
    # tableau des perdants : 2, 2, 1, 1 matchs
    lb_counts = [2, 2, 1, 1]
    for r in range(LB_ROUNDS):
        kids.append(header_("ID_LH%d" % r, r, 0.522))
        for i in range(lb_counts[r]):
            y = 0.57 + i * 0.1 if lb_counts[r] == 2 else 0.62
            kids += slot("L%d_%d" % (r, i), r, y)
    # grande finale entre les finales des deux tableaux, revanche éventuelle dessous
    half = box_h / fh / 2
    gy = (wb_y[-1][0] + pos["L3_0"][1]) / 2
    kids.append(header_("ID_GH", 4, gy - 0.048))
    kids += slot("G", 4, gy)
    kids.append(header_("ID_GH2", 4, gy + 0.105))
    kids += slot("G2", 4, gy + 0.153)
    for r in range(2):
        kids.append(static("ID_MSG%d" % r, "", SMALL, CENTER, 0.015, 0.8 + r * 0.055, 0.9, line_h))

    # traits : du bord droit de la case de départ au milieu de l'espace avant la case d'arrivée, puis vers elle
    gap = col_w - box_w / fw
    for k, (a, b) in enumerate(LINKS):
        (xa, ya), (xb, yb) = pos[a], pos[b]
        x1 = xa + box_w / fw
        xm = xb - gap / 2
        y1 = ya + half - th / 2 / fh
        y2 = yb + half - th / 2 / fh
        lines.append(line("ID_K%d_H1" % k, x1, y1, (xm - x1) * fw, th, False))
        lines.append(line("ID_K%d_V" % k, xm - th / 2 / fw, min(y1, y2), th, abs(y2 - y1) * fh + th, True))
        lines.append(line("ID_K%d_H2" % k, xm, y2, (xb - xm) * fw, th, False))

    out = header + iface
    out += indent_block(info, 1) + [""]
    out += indent_block(menu, 1) + [""]
    out += indent_block(static("ID_TITLE", "&&LeagueTitle&&", jazz, CENTER, 0.0375, TITLE_Y, 0.925, 0.08), 1) + [""]
    # les traits d'abord : ils passent sous les cases
    out += indent_block(frame("ID_FRAME_BRACKET", "&&LeagueFramePlayoffs&&", jazz, deco, 0.0375, FRAME_Y, fw, fh, lines + kids), 1)
    out += footer
    write("LeagueBracket%s.scr" % res, out)


for res in ("640", "", "1024"):
    build_league(res)
    build_bracket(res)
