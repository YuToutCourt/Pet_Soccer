"""Aperçu des embeds sans Discord : lit la base et écrit une page HTML qui imite l'affichage de Discord.

    python discord_bot/preview.py [--db postgresql://...] [--lang fr] [--out apercu.html]

Les émojis de l'application sont remplacés par les images de web/public/img (comme une fois envoyés par le bot).
"""
import argparse
import asyncio
import html
import re
import sys
from pathlib import Path

import embeds
from data import Data
from texts import RANKS, TEAMS

IMG = Path(__file__).resolve().parent.parent / "web" / "public" / "img"


def fake_emojis():
    out = {}
    for animal, team in TEAMS.items():
        out["team_%d" % animal] = "<:team_%d:%s>" % (animal, "logos/" + team[3])
    for _, rank, _, _ in RANKS:
        out["rank_" + rank.lower()] = "<:rank:%s>" % ("ranks/T_Rank_%s.png" % rank)
        for d in (1, 2, 3):
            out["rank_%s_%d" % (rank.lower(), d)] = "<:rank:%s>" % ("ranks/T_Rank_%s_%d.png" % (rank, d))
    return out


def md(text):
    """Le peu de Markdown de Discord utilisé par embeds.py."""
    text = html.escape(text or "", quote=False)
    blocks = []
    text = re.sub(r"```\n?(.*?)```", lambda m: blocks.append(m.group(1)) or "\x00%d\x00" % (len(blocks) - 1), text, flags=re.S)
    text = re.sub(r"&lt;:\w+:([^&]+)&gt;", lambda m: '<img class="emoji" src="%s">' % (IMG / m.group(1)).as_uri(), text)
    text = re.sub(r"^## (.*)$", r"<h2>\1</h2>", text, flags=re.M)
    text = re.sub(r"^# (.*)$", r"<h1>\1</h1>", text, flags=re.M)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = text.replace("\n", "<br>")
    return re.sub("\x00(\\d+)\x00", lambda m: "<pre>%s</pre>" % blocks[int(m.group(1))], text)


def render(e, title):
    d = e.to_dict()
    color = "#%06x" % d.get("color", 0)
    parts = ['<p class="cmd">%s</p><div class="embed" style="border-color:%s"><div class="body">' % (html.escape(title), color)]
    if "author" in d:
        parts.append('<div class="author">%s</div>' % html.escape(d["author"]["name"]))
    if d.get("title"):
        parts.append('<div class="title">%s</div>' % md(d["title"]))
    if d.get("description"):
        parts.append('<div class="desc">%s</div>' % md(d["description"]))
    parts.append('<div class="fields">')
    for f in d.get("fields", []):
        parts.append('<div class="field%s"><div class="fname">%s</div><div>%s</div></div>' % (
            " inline" if f.get("inline") else "", md(f["name"]), md(f["value"])))
    parts.append("</div>")
    if d.get("footer"):
        parts.append('<div class="footer">%s</div>' % html.escape(d["footer"]["text"]))
    parts.append("</div>")
    if d.get("thumbnail", {}).get("url"):
        parts.append('<img class="thumb" src="%s">' % (IMG / d["thumbnail"]["url"].split("/img/", 1)[1]).as_uri())
    parts.append("</div>")
    return "".join(parts)


CSS = """
body{background:#313338;color:#dbdee1;font:15px/1.4 'gg sans','Segoe UI',sans-serif;padding:24px;max-width:620px;margin:auto}
.cmd{color:#949ba4;font-size:13px;margin:28px 0 6px}
.embed{display:flex;gap:16px;background:#2b2d31;border-left:4px solid;border-radius:4px;padding:10px 16px 14px 12px;max-width:520px}
.body{flex:1;min-width:0}.author{font-size:13px;font-weight:600;margin:4px 0}.title{font-weight:700;color:#00a8fc;margin:4px 0}
.desc{font-size:14px;margin:6px 0}.desc h1{font-size:24px;margin:4px 0}.desc h2{font-size:20px;margin:4px 0}
.fields{display:flex;flex-wrap:wrap;gap:8px 0}.field{flex:1 1 100%;font-size:14px}.field.inline{flex:1 1 30%}
.fname{font-weight:600;margin-bottom:2px}code{background:#1e1f22;border-radius:3px;padding:0 3px;font-size:13px}
pre{background:#1e1f22;border:1px solid #1e1f22;border-radius:4px;padding:6px;font-size:13px;margin:4px 0;white-space:pre}
a{color:#00a8fc;text-decoration:none}.footer{font-size:12px;color:#b5bac1;margin-top:8px}
.thumb{width:80px;height:80px;object-fit:contain;border-radius:4px}.emoji{width:1.25em;height:1.25em;vertical-align:-.3em}
h1 .emoji,h2 .emoji{width:1.2em;height:1.2em}
"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="postgresql://pet-soccer:toor@localhost:54320/pet-soccer")
    ap.add_argument("--lang", default="fr")
    ap.add_argument("--out", default="apercu-bot.html")
    args = ap.parse_args()

    data = Data(args.db)
    await data.start()
    look = embeds.Look("https://exemple.invalid", fake_emojis())
    lang = args.lang
    out = []
    try:
        top = await data.leaderboard(limit=15)
        out.append(render(embeds.leaderboard(look, lang, top, await data.ranked_count()), "/classement"))
        if top:
            out.append(render(embeds.profile(look, lang, await data.player(top[0]["id"])), "/profil " + top[0]["name"]))
        gold = (900, 1200)
        out.append(render(embeds.leaderboard(look, lang, await data.leaderboard(*gold, limit=10), await data.ranked_count(*gold), gold), "/classement rang:Or"))
        row = await data.one("SELECT max(id) AS id FROM matches WHERE has_stats AND rated AND score_host <> score_guest")
        if row and row["id"]:
            out.append(render(embeds.match(look, lang, await data.match(row["id"])), "/match %d (résultat posté tout seul)" % row["id"]))
        out.append(render(embeds.meta(look, lang, await data.meta("ranked"), "ranked"), "/meta"))
        out.append(render(embeds.status(look, lang, {"online": 7, "queued": 2, "rooms": 3, "live_matches": 2}, await data.totals()), "/serveur (chiffres fictifs)"))
        fake_live = [dict(key="ABCD-1", kind="ranked", host_name="Yu", host_animal=7, guest_name="Bob", guest_animal=12,
                          score_host=2, score_guest=1, minute=63, half=1, spectators=3, ended=False, match_id=None,
                          host_id=1, host_elo=1000, guest_id=2, guest_elo=950, outcome=None)]
        out.append(render(embeds.live(look, lang, fake_live), "/direct (match fictif)"))
    finally:
        await data.close()
    Path(args.out).write_text("<!doctype html><meta charset=utf-8><title>Aperçu du bot</title><style>%s</style>%s" % (CSS, "".join(out)),
                              encoding="utf-8")
    print("écrit :", args.out)


if __name__ == "__main__":
    # psycopg async ne marche pas avec la boucle Proactor de Windows
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None)
