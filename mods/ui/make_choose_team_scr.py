# Écran « choix de l'équipe » (data/menu/scr/ChooseTeam{640,,1024}.scr, copiés depuis game_pristine) :
# les trois barres à 5 points (quatre depuis la 3.0, + Gardien) (UIProgressSkills imbriqués, ID_PROGRESS_STRENGTH) sont remplacées par des barres
# qui partent de la gauche (moyenne des équipes au milieu, orange / rouge / vert), avec l'effet en clair (voir notes/team-stats.md, « Affichage dans le menu »).
# Pour chaque stat S : ID_LABEL_S (nom, à gauche), ID_EFFECT_S (effet, à droite), ID_TRACK_S (piste),
# ID_FILL_S (remplissage depuis la gauche, réglé par MenuChooseTeam.java), ID_MID_S (repère de la moyenne).
# Positions et tailles en fraction du cadre ID_INFO_FRAME (ParentSizing 1).
# Texture : mods/art/make_stat_bars.py.
# Usage : python mods/ui/make_choose_team_scr.py  ->  mods/data/Data/Menu/scr/ChooseTeam*.scr
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SRC_DIR = os.path.join(ROOT, "game_pristine", "Data", "Menu", "scr")
OUT_DIR = os.path.join(ROOT, "mods", "data", "Data", "Menu", "scr")

TEX = "data/menu/stat_bars.png"
TRACK = (2.0, 2.0, 62.0, 14.0)     # doit rester aligné sur make_stat_bars.py et MenuChooseTeam.java
GREEN = (2.0, 18.0, 62.0, 30.0)
MID = (2.0, 50.0, 62.0, 62.0)

STATS = ("STRENGTH", "ACCURACY", "TURNING", "KEEPER")
BAR_X, BAR_W, BAR_H = 0.1, 0.8, 0.03   # doivent rester alignés sur MenuChooseTeam.java (_BAR_*)
BAR_Y = (0.6, 0.695, 0.79, 0.885)   # 3.0 : 4 barres (Gardien) ; le texte d'info finit vers 0,51
TEXT_H = 0.045
MID_W = 0.006
# police de l'effet : la petite police du mod (SoccerFonts), chargée à toutes les résolutions ; les autres FLRoman ne
# sont chargées que pour leur résolution (FLRoman21 n'existe pas en 1024)
EFFECT_FONT = "FLRomanSmall"


def read(path):
    return open(path, "rb").read().decode("cp1252").replace("\r\n", "\n").split("\n")


def write(path, lines):
    open(path, "wb").write("\r\n".join(lines).encode("cp1252"))
    print(path)


def common(x, y, w, h):
    return [
        "LogicSize(%s,%s)" % (w, h),
        "LogicPos(%s,%s)" % (x, y),
        "Mouse(0)",
        "Keyboard(0)",
        "Joy(0)",
        "Visible(1)",
        "ParentPositioning(1)",
        "ParentCenteringX(0)",
        "ParentCenteringY(0)",
        "ParentSizingX(1)",
        "ParentSizingY(1)",
    ]


def static(id_, text, font, flags, x, y, w, h):
    body = ['Text("%s")' % text, "TextColor(1.0,1.0,1.0)", 'Font("%s")' % font, "TextPosFlags(%d)" % flags]
    body += common(x, y, w, h)
    return ['Static("UIStatic","%s","Specific")' % id_, "{"] + ["   " + l for l in body] + ["}// [UIStatic] %s" % id_]


def window(id_, rect, x, y, w, h):
    body = common(x, y, w, h) + ['TextureRect("%s",64.0,128.0,%s,%s,%s,%s)' % ((TEX,) + rect)]
    return ['Window("UIWindow","%s","Specific")' % id_, "{"] + ["   " + l for l in body] + ["}// [UIWindow] %s" % id_]


def stat_rows(font):
    out = []
    for s, y in zip(STATS, BAR_Y):
        ty = round(y - TEXT_H - 0.005, 4)
        # nom à gauche, effet à droite (HORIZ_LEFT / HORIZ_RIGHT | VERT_BOTTOM) ; les deux couvrent la largeur de la
        # barre, le texte ne se chevauche pas tant que nom + effet tiennent sur une ligne
        out.append(["// [mod] stat %s : barre centree sur la moyenne (MenuChooseTeam.ShowStat)" % s])
        out.append(static("ID_LABEL_%s" % s, "&&MenuChooseTeamLabel%s&&" % s.capitalize(), font, 16 | 4,
                          BAR_X, ty, BAR_W, TEXT_H))
        # texte de départ non vide : un Static créé sans texte n'affiche pas celui qu'on lui donne ensuite
        out.append(static("ID_EFFECT_%s" % s, "&&TeamStatAverage&&", EFFECT_FONT, 64 | 4, BAR_X, ty, BAR_W, TEXT_H))
        # le moteur dessine un élément déclaré plus tôt au-dessus des suivants : repère, puis remplissage, puis piste
        out.append(window("ID_MID_%s" % s, MID, round(BAR_X + BAR_W / 2 - MID_W / 2, 4), round(y - 0.006, 4),
                          MID_W, BAR_H + 0.012))
        out.append(window("ID_FILL_%s" % s, GREEN, BAR_X, y, BAR_W / 2, BAR_H))
        out.append(window("ID_TRACK_%s" % s, TRACK, BAR_X, y, BAR_W, BAR_H))
    return out


def build(res):
    lines = read(os.path.join(SRC_DIR, "ChooseTeam%s.scr" % res))
    i = next(k for k, l in enumerate(lines) if '"ID_PROGRESS_STRENGTH"' in l)
    j = next(k for k in range(i, len(lines)) if "}// [UIProgressSkills] ID_PROGRESS_STRENGTH" in lines[k])
    font = next(l.strip()[6:-2] for l in lines[i:j] if l.strip().startswith('Font("FLRoman'))
    pad = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
    new = []
    for elem in stat_rows(font):
        new += [pad + l for l in elem] + [" "]
    lines[i:j + 1] = new[:-1]
    write(os.path.join(OUT_DIR, "ChooseTeam%s.scr" % res), lines)


for r in ("640", "", "1024"):
    build(r)
