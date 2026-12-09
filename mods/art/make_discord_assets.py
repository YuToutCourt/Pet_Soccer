"""Agrandit les logos d'équipes (128x128) en 1024x1024 pour les Art Assets de Discord Rich Presence.

Entrée : web/public/img/logos/T_Logo_*.png (non modifiés)
Sortie : mods/art/discord/<equipe>.png (nom en minuscules = clé de l'asset dans Discord)
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "web", "public", "img", "logos")
DST = os.path.join(ROOT, "mods", "art", "discord")
SIZE = 1024

os.makedirs(DST, exist_ok=True)
for name in sorted(os.listdir(SRC)):
    if not name.startswith("T_Logo_") or not name.endswith(".png"):
        continue
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    # Agrandissement Lanczos (Pillow prémultiplie l'alpha en RGBA : pas de halo sur les bords)
    big = im.resize((SIZE, SIZE), Image.LANCZOS)
    key = name[len("T_Logo_"):-len(".png")].lower()
    out = os.path.join(DST, key + ".png")
    big.save(out, optimize=True)
    print(name, "->", os.path.relpath(out, ROOT), big.size)

# Badges de rang : voir make_discord_ranks.py (clés rank_<rang>_<division>)
