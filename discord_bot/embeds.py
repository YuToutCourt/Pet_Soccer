"""Mise en forme des embeds. Fonctions pures (données de data.py → discord.Embed), essayées par preview.py sans Discord."""
import discord

from texts import (KINDS, RANK_NAMES, T, TEAMS, Tier, ago, footballer, number, scheme_name, team_color, team_name)

GREY = 0x4F545C
FORM = {"W": "🟩", "D": "🟨", "L": "🟥"}
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


class Look:
    """Ce qui ne dépend pas des données : adresse du site (liens, images) et émojis du bot.

    emojis : nom → texte d'émoji Discord (« <:team_7:123> »), envoyés par bot.py au démarrage ; sinon émojis Unicode."""

    def __init__(self, site_url="", emojis=None):
        self.site = site_url.rstrip("/")
        self.emojis = emojis or {}

    def url(self, lang, path):
        return "%s/%s%s" % (self.site, lang, path) if self.site else None

    def img(self, path):
        return "%s/img/%s" % (self.site, path) if self.site else None

    def team(self, animal):
        if animal not in TEAMS:
            return "❔"
        return self.emojis.get("team_%d" % animal) or TEAMS[animal][1]

    def rank(self, tier):
        key = "rank_%s_%d" % (tier.rank.lower(), tier.division) if tier.division else "rank_%s" % tier.rank.lower()
        return self.emojis.get(key) or tier.emoji

    def logo(self, animal):
        return self.img("logos/" + TEAMS[animal][3]) if animal in TEAMS else None

    def badge(self, tier):
        return self.img("ranks/" + tier.badge)


def _embed(look, lang, color, title=None, url=None, description=None):
    e = discord.Embed(color=color, title=title, url=url, description=description)
    e.set_footer(text="Pet Soccer", icon_url=look.img("P_Logo.png"))
    return e


def _bar(value, low, high, cells=10):
    filled = 0 if high is None or high <= low else round(cells * (value - low) / (high - low))
    filled = max(0, min(cells, filled))
    return "▰" * filled + "▱" * (cells - filled)


def _pct(a, b):
    return round(100 * (a or 0) / b) if b else 0


def _cut(name, size):
    return name if len(name) <= size else name[: size - 1] + "…"


def _pseudo(name):
    """« yu#a3f9 » -> « yu » : pour les colonnes étroites (tableau des stats)."""
    return name.rpartition("#")[0] or name


def _signed(d):
    return "±0" if not d else ("+%d" % d if d > 0 else "%d" % d)


# --- fiche joueur ---

def profile(look, lang, p):
    t = T[lang]
    tier = Tier(p["elo"])
    e = _embed(look, lang, tier.color, title=p["name"], url=look.url(lang, "/player/%d" % p["id"]))
    e.set_author(name="%s · %s" % (tier.label(lang), t["rank_pos"].format(pos=p["pos"], total=p["total"])),
                 icon_url=look.badge(tier))
    e.set_thumbnail(url=look.badge(tier))

    lines = ["# %s %s" % (look.rank(tier), number(p["elo"], lang)) + " Elo"]
    if tier.high is None:
        lines.append("👑 " + t["top"])
    else:
        nxt = Tier(tier.high)
        lines.append("`%s` %s" % (_bar(p["elo"], tier.low, tier.high), t["next"].format(n=tier.high - p["elo"], tier=nxt.label(lang))))
    if p["games"] < 10:
        lines.append("🎯 " + t["placement"].format(n=p["games"]))
    e.description = "\n".join(lines)

    e.add_field(name=t["record"], value=t["wdl"].format(w=p["wins"], d=p["draws"], l=p["losses"]))
    e.add_field(name=t["winrate"], value=("%d %%" if lang == "fr" else "%d%%") % _pct(p["wins"], p["games"]))
    e.add_field(name=t["peak"], value="%s %s" % (look.rank(Tier(p["peak"])), number(p["peak"], lang)))

    if p["recent"]:
        e.add_field(name=t["form"], value=" ".join(FORM.get(r["result"], "⬜") for r in reversed(p["recent"])), inline=False)
    if p["teams"]:
        e.add_field(name=t["teams"], value="\n".join(
            "%s **%s** · %s" % (look.team(r["animal"]), team_name(r["animal"]), t["team_line"].format(n=r["n"], pct=_pct(r["w"], r["n"])))
            for r in p["teams"]), inline=False)
    if p["scheme"]:
        s = p["scheme"]
        e.add_field(name=t["tactic"], value="📋 **%s** · %s" % (scheme_name(s["scheme"], lang), t["team_line"].format(n=s["n"], pct=_pct(s["w"], s["n"]))), inline=False)
    a = p["averages"]
    if a and a["n"]:
        e.add_field(name=t["averages"], value=t["avg_line"].format(
            goals=_fmt1(a["goals"], lang), shots=_fmt1(a["shots"], lang), poss=round(a["possession"] or 0),
            passes=_pct(a["passes_ok"], a["passes"])), inline=False)
    if p["recent"]:
        rows = []
        for r in p["recent"][:5]:
            line = "%s %s **%d – %d** %s %s" % (FORM.get(r["result"], "⬜"), look.team(r["animal"]), r["goals"], r["opp_goals"],
                                                look.team(r["opp_animal"]), _cut(r["opp_name"], 21))
            if r["delta"]:
                line += " `%s`" % _signed(r["delta"])
            u = look.url(lang, "/match/%d" % r["id"])
            rows.append(line + (" · [↗](%s)" % u if u else ""))
        e.add_field(name=t["last_matches"], value="\n".join(rows), inline=False)
    e.set_footer(text="Pet Soccer · " + t["last_seen"].format(ago=ago(p["seen_ago"], lang)), icon_url=look.img("P_Logo.png"))
    return e


def _fmt1(v, lang):
    text = "%.1f" % (v or 0)
    return text.replace(".", ",") if lang in ("fr", "pl") else text


# --- classement ---

def leaderboard(look, lang, rows, total, rank=None):
    t = T[lang]
    if rank:
        tier = Tier(rank[0])
        title, color = "%s %s" % (tier.emoji, t["leaderboard_rank"].format(rank=RANK_NAMES[lang][tier.rank])), tier.color
        thumb = look.img("ranks/T_Rank_%s.png" % tier.rank)
    else:
        title, color, thumb = "🏆 " + t["leaderboard"], 0xFFD700, look.img("logo-petsoccer.png")
    e = _embed(look, lang, color, title=title, url=look.url(lang, "/classement"))
    e.set_thumbnail(url=thumb)
    if not rows:
        e.description = t["leaderboard_empty"]
        return e
    lines = []
    for r in rows:
        tier = Tier(r["elo"])
        pos = MEDALS.get(r["pos"]) or "`%2d.`" % r["pos"]
        lines.append("%s %s **%s** · %s · %s `%d-%d-%d`" % (
            pos, look.rank(tier), _cut(r["name"], 21), number(r["elo"], lang), look.team(r["team"]),
            r["wins"], r["draws"], r["losses"]))
    e.description = "\n".join(lines)
    e.set_footer(text="Pet Soccer · " + t["players_count"].format(n=total), icon_url=look.img("P_Logo.png"))
    return e


# --- feuille de match ---

def match(look, lang, m):
    t = T[lang]
    h, g = m["sides"]
    if m["score_host"] != m["score_guest"]:
        win = h if m["score_host"] > m["score_guest"] else g
        color, thumb = team_color(win["animal"]), look.logo(win["animal"])
    else:
        color, thumb = GREY, look.img("logo-petsoccer.png")
    e = _embed(look, lang, color, url=look.url(lang, "/match/%d" % m["id"]))
    e.title = "⚽ " + t["match_title"].format(id=m["id"])
    e.set_thumbnail(url=thumb)

    head = "## %s %s  %d – %d  %s %s" % (look.team(h["animal"]), _bold(h), m["score_host"], m["score_guest"], _bold(g), look.team(g["animal"]))
    info = [KINDS[lang].get(m["kind"], m["kind"])]
    if m["duration_s"]:
        info.append("⏱️ " + t["duration"].format(m=max(1, round(m["duration_s"] / 60))))
    if m["golden_goal"]:
        info.append("✨ " + t["golden"])
    if m["outcome"] == "forfeit" and m["forfeit_side"] in (0, 1):
        info.append("🏳️ " + t["forfeit"].format(name=m["sides"][m["forfeit_side"]]["name"]))
    lines = [head, " · ".join(info)]

    # Elo et changements de rang
    elo_lines, moves = [], []
    for s in (h, g):
        if s["elo_before"] is None or s["elo_after"] is None:
            continue
        before, after = Tier(s["elo_before"]), Tier(s["elo_after"])
        elo_lines.append("%s **%s** %s → %s `%s`" % (look.rank(after), _cut(s["name"], 21), number(s["elo_before"], lang),
                                                     number(s["elo_after"], lang), _signed(s["delta"])))
        if before.key() != after.key():
            key = "promoted" if s["elo_after"] > s["elo_before"] else "demoted"
            moves.append(t[key].format(name=s["name"], tier=after.label(lang)))
    if elo_lines:
        lines.append("")
        lines += elo_lines
    if moves:
        lines.append("")
        lines += moves
    e.description = "\n".join(lines)

    # buts, côte à côte
    if m["events"]:
        for side, s in ((0, h), (1, g)):
            goals = [ev for ev in m["events"] if ev["side"] == side]
            text = "\n".join("`%2d'` %s%s" % (ev["minute"], footballer(_scorer_team(ev, h, g), ev["number"]),
                                               " (%s)" % t["own_goal"] if ev["kind"] == "own_goal" else "") for ev in goals)
            e.add_field(name="%s %s" % (t["goals"], _cut(s["name"], 19)), value=text or "—")

    # statistiques
    if m["has_stats"] and h["shots"] is not None:
        rows = [
            (t["st_shots"], h["shots"], g["shots"]),
            (t["st_poss"], "%s%%" % h["possession"], "%s%%" % g["possession"]),
            (t["st_passes"], "%s/%s" % (h["passes_ok"], h["passes"]), "%s/%s" % (g["passes_ok"], g["passes"])),
            (t["st_rec"], h["recoveries"], g["recoveries"]),
            (t["st_saves"], h["saves"], g["saves"]),
            (t["st_supers"], h["supers"], g["supers"]),
        ]
        width = max(len(r[0]) for r in rows)
        table = ["%s %8s %8s" % (" " * width, _cut(_pseudo(h["name"]), 8), _cut(_pseudo(g["name"]), 8))]
        table += ["%s %8s %8s" % (r[0].ljust(width), r[1], r[2]) for r in rows]
        e.add_field(name="📊 " + t["stats"], value="```\n%s\n```" % "\n".join(table), inline=False)
        tactics = " · ".join("%s %s" % (look.team(s["animal"]), scheme_name(s["scheme"], lang)) for s in (h, g) if s["scheme"])
        if tactics:
            e.add_field(name="📋 " + t["tactics"], value=tactics, inline=False)
    return e


def _bold(side):
    return "**%s**" % _cut(side["name"], 21)


def _scorer_team(ev, h, g):
    """Le buteur d'un c.s.c. est dans l'équipe adverse de celle qui marque."""
    scoring = h if ev["side"] == 0 else g
    other = g if ev["side"] == 0 else h
    return (other if ev["kind"] == "own_goal" else scoring)["animal"]


# --- direct ---

def live(look, lang, rows):
    t = T[lang]
    e = _embed(look, lang, 0xFF4757, title="🔴 " + t["live"], url=look.url(lang, "/direct"))
    playing = [r for r in rows if not r["ended"]]
    if not rows:
        e.description = t["live_empty"]
        return e
    for r in rows:
        if r["ended"]:
            clock = "🏁 " + t["ended"]
        elif r["minute"] is None:
            clock = "🔴"
        else:
            clock = "🔴 %d'" % r["minute"] + (" · " + t["golden_time"] if r["half"] == 2 else "")
        name = "%s · %s" % (clock, KINDS[lang].get(r["kind"], r["kind"]))
        value = "%s **%s** %d – %d **%s** %s" % (look.team(r["host_animal"]), _cut(r["host_name"], 21), r["score_host"],
                                                 r["score_guest"], _cut(r["guest_name"], 21), look.team(r["guest_animal"]))
        if r["spectators"]:
            value += " · 👁️ " + t["spectators"].format(n=r["spectators"])
        u = look.url(lang, "/match/%d" % r["match_id"]) if r["ended"] and r["match_id"] else look.url(lang, "/direct/" + r["key"])
        if u:
            value += " · [↗](%s)" % u
        e.add_field(name=name, value=value, inline=False)
    if not playing:
        e.description = t["live_empty"]
    return e


# --- serveur ---

def status(look, lang, st, totals):
    t = T[lang]
    if not st:
        e = _embed(look, lang, GREY, title="🖥️ " + t["status"], description=t["status_off"])
    else:
        e = _embed(look, lang, 0x2ECC71, title="🖥️ " + t["status"], description="🟢")
        e.add_field(name="👥 " + t["online"], value="**%d**" % st["online"])
        e.add_field(name="⏳ " + t["queued"], value="**%d**" % st["queued"])
        e.add_field(name="⚽ " + t["playing"], value="**%d**" % st["live_matches"])
    if totals:
        e.add_field(name="📈 " + t["totals"], value=t["totals_line"].format(
            players=number(totals["players"], lang), matches=number(totals["matches"], lang), goals=number(totals["goals"], lang)), inline=False)
    e.set_thumbnail(url=look.img("logo-petsoccer.png"))
    return e


# --- méta : tier list des équipes ---

TIER_LETTERS = [(60, "S", "🟥"), (54, "A", "🟧"), (46, "B", "🟨"), (40, "C", "🟩"), (0, "D", "🟦")]
META_MIN_GAMES = 5


def meta(look, lang, rows, kind):
    t = T[lang]
    kind_name = KINDS[lang][kind].lower() if kind else t["all_kinds"]
    rows = [r for r in rows if r["n"] >= META_MIN_GAMES]
    n_matches = sum(r["n"] for r in rows) // 2
    e = _embed(look, lang, 0x9B59B6, title="📊 " + t["meta"], url=look.url(lang, "/meta"),
               description=t["meta_desc"].format(kind=kind_name, n=number(n_matches, lang)))
    if not rows:
        e.description = t["meta_empty"]
        return e
    scored = sorted(((100 * (r["w"] + r["d"] / 2) / r["n"], r) for r in rows), key=lambda x: (-x[0], -x[1]["n"]))
    for low, letter, square in TIER_LETTERS:
        group = [(s, r) for s, r in scored if s >= low and not any(s >= l for l, *_ in TIER_LETTERS if l > low)]
        if not group:
            continue
        e.add_field(name="%s %s" % (square, letter), value="\n".join(
            "%s **%s** · %s" % (look.team(r["animal"]), team_name(r["animal"]), t["meta_line"].format(score=round(s), n=r["n"]))
            for s, r in group), inline=False)
    best = scored[0][1]["animal"]
    e.set_thumbnail(url=look.logo(best))
    return e


__all__ = ["Look", "profile", "leaderboard", "match", "live", "status", "meta"]
