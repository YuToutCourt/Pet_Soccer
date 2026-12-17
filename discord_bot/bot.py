"""Bot Discord de Pet Soccer : commandes slash (profil, classement, match, direct, serveur, méta) et résultats
postés tout seuls, en embeds, dans la langue de chaque joueur (français, anglais, polonais).

Il ne fait que lire la base du serveur de jeu. Réglages par variables d'environnement : voir README.md.
"""
import asyncio
import logging
import os
import sys
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import tasks

import embeds
from data import Data
from texts import COMMAND_TEXTS, RANK_NAMES, RANKS, T, TEAMS, lang_of

log = logging.getLogger("bot")


def _load_env_file():
    """Pour lancer le bot à la main : discord_bot/.env (CLÉ=valeur, jamais versionné). Une variable déjà définie gagne."""
    path = Path(__file__).resolve().parent / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key and not key.startswith("#") and value.strip():
            os.environ.setdefault(key.strip(), value.strip().strip('"'))


_load_env_file()


# https://discord.com/oauth2/authorize?client_id=1577800465297580162&scope=bot+applications.commands&permissions=281600
TOKEN = os.environ.get("DISCORD_TOKEN", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://pet-soccer@localhost:54320/pet-soccer")
SITE_URL = os.environ.get("SITE_URL", "")
GUILD_ID = int(os.environ.get("DISCORD_GUILD_ID") or 0)  # serveur Discord : commandes à jour tout de suite
# salons des résultats automatiques et leur langue : « 123456789:fr,987654321:en »
RESULTS_CHANNELS = [(int(c), (l or "fr")) for c, _, l in
                    (x.strip().partition(":") for x in os.environ.get("RESULTS_CHANNELS", "").split(",") if x.strip())]
RESULTS_KINDS = set(os.environ.get("RESULTS_KINDS", "ranked,league").split(","))
IMG_DIR = Path(os.environ.get("IMG_DIR", Path(__file__).resolve().parent.parent / "web" / "public" / "img"))


class Translator(app_commands.Translator):
    """Noms et descriptions des commandes dans la langue du client Discord (texts.COMMAND_TEXTS)."""

    async def translate(self, string, locale, context):
        lang = lang_of(locale)
        if lang == "en":
            return None
        text = string.message
        if text in COMMAND_TEXTS:
            return COMMAND_TEXTS[text].get(lang)
        for rank, name in RANK_NAMES["en"].items():
            if name == text:
                return RANK_NAMES[lang][rank]
        return None


class Bot(discord.Client):
    def __init__(self):
        intents = discord.Intents.none()
        intents.guilds = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.data = Data(DATABASE_URL)
        self.look = embeds.Look(SITE_URL)
        self.last_match = None

    async def setup_hook(self):
        await self.data.start()
        await self.tree.set_translator(Translator())
        await self.load_emojis()
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()  # commandes globales : jusqu'à une heure avant d'apparaître partout
        self.last_match = await self.data.last_match_id()
        self.presence_loop.start()
        if RESULTS_CHANNELS:
            self.results_loop.start()

    async def close(self):
        await self.data.close()
        await super().close()

    async def load_emojis(self):
        """Envoie une fois pour toutes les logos d'équipe et badges de rang comme émojis de l'application.
        Sans images (IMG_DIR absent) ou en cas d'échec, les embeds prennent des émojis Unicode."""
        wanted = {}
        for animal, (_, _, _, logo) in TEAMS.items():
            wanted["team_%d" % animal] = IMG_DIR / "logos" / logo
        for _, rank, _, _ in RANKS:
            wanted["rank_" + rank.lower()] = IMG_DIR / "ranks" / ("T_Rank_%s.png" % rank)
            for div in (1, 2, 3):
                wanted["rank_%s_%d" % (rank.lower(), div)] = IMG_DIR / "ranks" / ("T_Rank_%s_%d.png" % (rank, div))
        try:
            have = {e.name: e for e in await self.fetch_application_emojis()}
            for name, path in wanted.items():
                if name not in have and path.is_file():
                    have[name] = await self.create_application_emoji(name=name, image=path.read_bytes())
                    log.info("émoji envoyé : %s", name)
            self.look.emojis = {name: str(e) for name, e in have.items()}
        except discord.HTTPException as e:
            log.warning("émojis de l'application indisponibles (%s) : émojis Unicode à la place", e)

    # --- tâches de fond ---

    @tasks.loop(seconds=60)
    async def presence_loop(self):
        st = await self.data.status()
        text = T["fr"]["presence"].format(online=st["online"], live=st["live_matches"]) if st else "Pet Soccer"
        await self.change_presence(activity=discord.CustomActivity(name="⚽ " + text))

    @tasks.loop(seconds=20)
    async def results_loop(self):
        for mid in await self.data.matches_after(self.last_match):
            self.last_match = mid
            m = await self.data.match(mid)
            if not m or m["kind"] not in RESULTS_KINDS:
                continue
            for channel_id, lang in RESULTS_CHANNELS:
                channel = self.get_channel(channel_id)
                if channel is None:
                    log.warning("salon %s introuvable (bot absent du serveur ou sans accès ?)", channel_id)
                    continue
                try:
                    await channel.send(embed=embeds.match(self.look, lang, m))
                except discord.HTTPException as e:
                    log.warning("résultat du match %s non posté dans %s : %s", mid, channel_id, e)

    @presence_loop.before_loop
    @results_loop.before_loop
    async def _wait_ready(self):
        await self.wait_until_ready()

    @presence_loop.error
    @results_loop.error
    async def _loop_error(self, error):
        log.exception("tâche de fond", exc_info=error)


bot = Bot()
_ = app_commands.locale_str


async def reply(interaction, make):
    """Répond avec l'embed rendu par make(lang) ; une erreur de base donne un message court, visible du seul auteur."""
    await interaction.response.defer(thinking=True)
    lang = lang_of(interaction.locale)
    try:
        result = await make(lang)
    except Exception:
        log.exception("commande %s", interaction.command and interaction.command.name)
        await interaction.followup.send("😵 Erreur / error / błąd", ephemeral=True)
        return
    if isinstance(result, str):
        await interaction.followup.send(result)
    else:
        await interaction.followup.send(embed=result)


@bot.tree.command(name=_("profile"), description=_("Player card: Elo, rank, form and recent matches"))
@app_commands.describe(player=_("Player name"))
@app_commands.rename(player=_("player"))
async def profile(interaction: discord.Interaction, player: str):
    async def make(lang):
        pid = await bot.data.find_player(player)
        p = await bot.data.player(pid) if pid else None
        if not p:
            return T[lang]["not_found"].format(name=discord.utils.escape_markdown(player))
        return embeds.profile(bot.look, lang, p)
    await reply(interaction, make)


@profile.autocomplete("player")
async def profile_autocomplete(interaction: discord.Interaction, current: str):
    try:
        rows = await bot.data.search_players(current.strip())
    except Exception:
        return []
    return [app_commands.Choice(name="%s · %d Elo" % (r["name"], r["elo"]), value=str(r["id"])) for r in rows]


RANK_CHOICES = [app_commands.Choice(name=_(RANK_NAMES["en"][rank]), value=rank) for _min, rank, _c, _e in RANKS]


@bot.tree.command(name=_("leaderboard"), description=_("Top players of the online ladder"))
@app_commands.describe(rank=_("Only one rank"))
@app_commands.rename(rank=_("rank"))
@app_commands.choices(rank=RANK_CHOICES)
async def leaderboard(interaction: discord.Interaction, rank: app_commands.Choice[str] = None):
    async def make(lang):
        bounds = None
        if rank:
            i = next(k for k, r in enumerate(RANKS) if r[1] == rank.value)
            bounds = (RANKS[i][0], RANKS[i - 1][0] if i else None)
        low, high = bounds or (None, None)
        rows = await bot.data.leaderboard(low, high, limit=15)
        return embeds.leaderboard(bot.look, lang, rows, await bot.data.ranked_count(low, high), bounds)
    await reply(interaction, make)


@bot.tree.command(name=_("match"), description=_("Match sheet: score, goals and stats"))
@app_commands.describe(id=_("Match number (on the website)"))
@app_commands.rename(id=_("id"))
async def match(interaction: discord.Interaction, id: app_commands.Range[int, 1]):
    async def make(lang):
        m = await bot.data.match(id)
        return embeds.match(bot.look, lang, m) if m else T[lang]["match_not_found"].format(id=id)
    await reply(interaction, make)


@bot.tree.command(name=_("live"), description=_("Matches being played right now"))
async def live(interaction: discord.Interaction):
    async def make(lang):
        return embeds.live(bot.look, lang, await bot.data.live())
    await reply(interaction, make)


@bot.tree.command(name=_("status"), description=_("Game server: players online and queue"))
async def status(interaction: discord.Interaction):
    async def make(lang):
        return embeds.status(bot.look, lang, await bot.data.status(), await bot.data.totals())
    await reply(interaction, make)


@bot.tree.command(name=_("meta"), description=_("Best teams of the moment"))
@app_commands.describe(mode=_("Game mode"))
@app_commands.rename(mode=_("mode"))
@app_commands.choices(mode=[
    app_commands.Choice(name=_("Ranked"), value="ranked"),
    app_commands.Choice(name=_("League"), value="league"),
    app_commands.Choice(name=_("Private room"), value="private"),
    app_commands.Choice(name=_("Tournament"), value="cup"),
    app_commands.Choice(name=_("All modes"), value="all"),
])
async def meta(interaction: discord.Interaction, mode: app_commands.Choice[str] = None):
    async def make(lang):
        kind = mode.value if mode else "ranked"
        kind = None if kind == "all" else kind
        return embeds.meta(bot.look, lang, await bot.data.meta(kind), kind)
    await reply(interaction, make)


def main():
    discord.utils.setup_logging(level=logging.INFO)
    if not TOKEN:
        raise SystemExit("DISCORD_TOKEN manquant (jeton du bot, Discord Developer Portal > Bot)")
    async def run():
        async with bot:
            await bot.start(TOKEN)

    try:
        # psycopg async ne marche pas avec la boucle Proactor, celle de Windows par défaut (bot.run ne permet pas d'en changer)
        asyncio.run(run(), loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
