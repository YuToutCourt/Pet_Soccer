"""Bannière Discord (1024x576) : le logo Pet Soccer sans fond, agrandi, sur le bleu du logo d'origine.

Entrée : web/public/img/logo-petsoccer.png (logo détouré par make_site_logo.py), game_pristine/Data/Menu/logo.png (couleur du fond)
Sortie : mods/art/discord/banner.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOGO = os.path.join(ROOT, "web", "public", "img", "logo-petsoccer.png")
ORIG = os.path.join(ROOT, "game_pristine", "Data", "Menu", "logo.png")
DST = os.path.join(ROOT, "mods", "art", "discord", "banner.png")
W, H = 1024, 576

blue = Image.open(ORIG).convert("RGB").getpixel((5, 5))

# Fond : le bleu du jeu, un peu plus clair au centre (dégradé radial doux)
bg = Image.new("RGB", (W, H), tuple(max(0, c - 25) for c in blue))
glow = Image.new("L", (W, H), 0)
ImageDraw.Draw(glow).ellipse((W * 0.1, H * 0.05, W * 0.9, H * 0.95), fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(120))
bg.paste(Image.new("RGB", (W, H), tuple(min(255, c + 20) for c in blue)), (0, 0), glow)
bg = bg.convert("RGBA")

logo = Image.open(LOGO).convert("RGBA")
lw = int(W * 0.84)
lh = round(logo.height * lw / logo.width)
logo = logo.resize((lw, lh), Image.LANCZOS)
x, y = (W - lw) // 2, (H - lh) // 2

# Ombre portée légère pour détacher le logo du fond
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
shadow.paste((0, 0, 0, 140), (x + 8, y + 12), logo.getchannel("A"))
bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
bg.alpha_composite(logo, (x, y))

os.makedirs(os.path.dirname(DST), exist_ok=True)
bg.convert("RGB").save(DST, optimize=True)
print(DST, bg.size)
