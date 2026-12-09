"""Met les icônes de rang du site en 512x512 pour les Art Assets de Discord.

Entrée : web/public/img/ranks/T_Rank_*.png (non modifiés)
Sortie : mods/art/discord/rank_<rang>.png (nom en minuscules = clé de l'asset dans Discord)
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "web", "public", "img", "ranks")
DST = os.path.join(ROOT, "mods", "art", "discord")
SIZE = 512

os.makedirs(DST, exist_ok=True)
for name in sorted(os.listdir(SRC)):
    if not name.startswith("T_Rank_") or not name.endswith(".png"):
        continue
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    src_size = im.size
    # Image non carrée : centrée sur un fond transparent carré avant redimensionnement
    if im.width != im.height:
        side = max(im.size)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        im = sq
    out_im = im.resize((SIZE, SIZE), Image.LANCZOS)
    key = "rank_" + name[len("T_Rank_"):-len(".png")].lower()
    out = os.path.join(DST, key + ".png")
    out_im.save(out, optimize=True)
    print(name, src_size, "->", os.path.relpath(out, ROOT), out_im.size)
