"""bot.py sans Discord ni base : traductions des commandes, réponses aux commandes slash, résultats postés tout seuls
et émojis. L'API de Discord est simulée par de faux objets (interaction, salon, client) ; data.py par FakeData."""
import asyncio
import importlib
import types

import discord
import pytest

import bot as bot_module
import embeds
from samples import LEADERBOARD, LIVE, MATCH, META, PROFILE
from texts import T


def run(coro):
    return asyncio.run(coro)


class FakeData:
    """Ce que bot.py demande à data.Data, avec les échantillons de samples.py."""

    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []
        self.after = []

    async def find_player(self, name):
        self.calls.append(("find_player", name))
        return 7 if name.lower().startswith("yu") else None

    async def player(self, pid):
        return dict(PROFILE) if pid == 7 else None

    async def search_players(self, text):
        if self.fail:
            raise RuntimeError("base injoignable")
        return [dict(id=7, name="yu#a3f9", elo=1234)]

    async def leaderboard(self, low, high, limit):
        self.calls.append(("leaderboard", low, high, limit))
        if self.fail:
            raise RuntimeError("base injoignable")
        return LEADERBOARD

    async def ranked_count(self, low, high):
        return 40

    async def match(self, mid):
        return dict(MATCH, id=mid) if mid != 404 else None

    async def live(self):
        return LIVE

    async def status(self):
        return dict(online=3, queued=0, rooms=1, live_matches=1)

    async def totals(self):
        return dict(players=10, matches=20, goals=30)

    async def meta(self, kind):
        self.calls.append(("meta", kind))
        return META

    async def matches_after(self, mid, limit=10):
        return [m for m in self.after if m > mid]


class FakeFollowup:
    def __init__(self):
        self.sent = []

    async def send(self, content=None, embed=None, ephemeral=False):
        self.sent.append(dict(content=content, embed=embed, ephemeral=ephemeral))


class FakeResponse:
    def __init__(self):
        self.deferred = False

    async def defer(self, thinking=False):
        self.deferred = thinking


class FakeInteraction:
    def __init__(self, locale="fr"):
        self.locale = discord.Locale(locale) if locale else None
        self.response = FakeResponse()
        self.followup = FakeFollowup()
        self.command = types.SimpleNamespace(name="test")


@pytest.fixture
def data(monkeypatch):
    fake = FakeData()
    monkeypatch.setattr(bot_module.bot, "data", fake)
    monkeypatch.setattr(bot_module.bot, "look", embeds.Look("https://site.exemple"))
    return fake


def call(command, interaction, *args):
    """Lance une commande slash comme Discord le ferait (sans passer par l'arbre de commandes)."""
    run(command.callback(interaction, *args))
    return interaction.followup.sent[-1]


# --- traductions des commandes ---

def translate(text, locale):
    return run(bot_module.Translator().translate(discord.app_commands.locale_str(text), discord.Locale(locale), None))


def test_translator():
    assert translate("profile", "fr") == "profil" and translate("leaderboard", "pl") == "ranking"
    assert translate("profile", "en-US") is None, "anglais : le texte de bot.py"
    assert translate("Gold", "fr") == "Or" and translate("Diamond", "pl") == "Diament"
    assert translate("texte inconnu", "fr") is None


def test_every_command_text_is_translated():
    names = set()
    for cmd in bot_module.bot.tree.get_commands():
        names.add(cmd._locale_name.message if cmd._locale_name else cmd.name)
        names.add(cmd._locale_description.message if cmd._locale_description else cmd.description)
    assert names <= set(bot_module.COMMAND_TEXTS), names - set(bot_module.COMMAND_TEXTS)
    assert {c.name for c in bot_module.bot.tree.get_commands()} == {"profile", "leaderboard", "match", "live", "status", "meta"}


# --- commandes ---

def test_profile_found(data):
    sent = call(bot_module.profile, FakeInteraction("fr"), "yu")
    assert sent["embed"].title == "yu#a3f9" and sent["embed"].url == "https://site.exemple/fr/player/7"


def test_profile_not_found_escapes_markdown(data):
    sent = call(bot_module.profile, FakeInteraction("en-US"), "**personne**")
    assert sent["content"] == T["en"]["not_found"].format(name="\\*\\*personne\\*\\*")


def test_profile_autocomplete(data):
    choices = run(bot_module.profile_autocomplete(FakeInteraction(), " yu "))
    assert [(c.name, c.value) for c in choices] == [("yu#a3f9 · 1234 Elo", "7")]
    data.fail = True
    again = run(bot_module.profile_autocomplete(FakeInteraction(), "yu"))
    assert again == [], "base injoignable : pas de suggestion, pas d'erreur"


def test_leaderboard_all_and_one_rank(data):
    sent = call(bot_module.leaderboard, FakeInteraction("pl"), None)
    assert data.calls[-1] == ("leaderboard", None, None, 15) and "🏆" in sent["embed"].title
    gold = discord.app_commands.Choice(name="Gold", value="Or")
    call(bot_module.leaderboard, FakeInteraction("fr"), gold)
    assert data.calls[-1] == ("leaderboard", 900, 1200, 15)
    top = discord.app_commands.Choice(name="Challenger", value="Challenger")
    call(bot_module.leaderboard, FakeInteraction("fr"), top)
    assert data.calls[-1] == ("leaderboard", 1800, None, 15)


def test_match_command(data):
    sent = call(bot_module.match, FakeInteraction("fr"), 501)
    assert sent["embed"].title == "⚽ " + T["fr"]["match_title"].format(id=501)
    sent = call(bot_module.match, FakeInteraction("fr"), 404)
    assert sent["content"] == T["fr"]["match_not_found"].format(id=404)


def test_live_status_meta(data):
    assert "🔴" in call(bot_module.live, FakeInteraction("en-US")).get("embed").title
    assert call(bot_module.status, FakeInteraction("en-US"))["embed"].description == "🟢"
    call(bot_module.meta, FakeInteraction("fr"), None)
    assert data.calls[-1] == ("meta", "ranked"), "par défaut : le classé"
    call(bot_module.meta, FakeInteraction("fr"), discord.app_commands.Choice(name="All modes", value="all"))
    assert data.calls[-1] == ("meta", None)


def test_error_gives_short_private_message(data):
    data.fail = True
    interaction = FakeInteraction("fr")
    sent = call(bot_module.leaderboard, interaction, None)
    assert interaction.response.deferred and sent["ephemeral"] and "Erreur" in sent["content"]


# --- résultats postés tout seuls ---

class FakeChannel:
    def __init__(self, fail=False):
        self.sent = []
        self.fail = fail

    async def send(self, embed=None):
        if self.fail:
            raise discord.HTTPException(types.SimpleNamespace(status=403, reason="Forbidden"), "interdit")
        self.sent.append(embed)


def test_results_loop_posts_each_new_match(monkeypatch, data):
    fr, en, broken = FakeChannel(), FakeChannel(), FakeChannel(fail=True)
    channels = {1: fr, 2: en, 3: broken}
    monkeypatch.setattr(bot_module, "RESULTS_CHANNELS", [(1, "fr"), (2, "en"), (3, "pl"), (4, "fr")])
    monkeypatch.setattr(bot_module, "RESULTS_KINDS", {"ranked"})
    monkeypatch.setattr(bot_module.bot, "get_channel", channels.get)
    monkeypatch.setattr(bot_module.bot, "last_match", 500)
    data.after = [499, 501, 502]
    run(bot_module.bot.results_loop())
    assert bot_module.bot.last_match == 502
    assert [e.title for e in fr.sent] == ["⚽ " + T["fr"]["match_title"].format(id=i) for i in (501, 502)]
    assert [e.title for e in en.sent] == ["⚽ " + T["en"]["match_title"].format(id=i) for i in (501, 502)]
    run(bot_module.bot.results_loop())
    assert len(fr.sent) == 2, "pas deux fois le même match"


def test_results_loop_skips_other_kinds(monkeypatch, data):
    fr = FakeChannel()
    monkeypatch.setattr(bot_module, "RESULTS_CHANNELS", [(1, "fr")])
    monkeypatch.setattr(bot_module, "RESULTS_KINDS", {"league"})
    monkeypatch.setattr(bot_module.bot, "get_channel", {1: fr}.get)
    monkeypatch.setattr(bot_module.bot, "last_match", 0)
    data.after = [1]
    run(bot_module.bot.results_loop())
    assert fr.sent == [] and bot_module.bot.last_match == 1


def test_presence_loop(monkeypatch, data):
    seen = []

    async def change_presence(activity=None):
        seen.append(activity.name)
    monkeypatch.setattr(bot_module.bot, "change_presence", change_presence)
    run(bot_module.bot.presence_loop())
    assert seen == ["⚽ " + T["fr"]["presence"].format(online=3, live=1)]


# --- émojis de l'application ---

def test_load_emojis(monkeypatch, tmp_path):
    (tmp_path / "logos").mkdir()
    (tmp_path / "ranks").mkdir()
    (tmp_path / "logos" / "T_Logo_Lions.png").write_bytes(b"png")
    (tmp_path / "ranks" / "T_Rank_Or_3.png").write_bytes(b"png")
    monkeypatch.setattr(bot_module, "IMG_DIR", tmp_path)
    created = []

    class Emoji:
        def __init__(self, name):
            self.name = name

        def __str__(self):
            return "<:%s:1>" % self.name

    async def fetch_emojis():
        return [Emoji("team_3")]

    async def create(name, image):
        created.append(name)
        return Emoji(name)
    monkeypatch.setattr(bot_module.bot, "fetch_application_emojis", fetch_emojis)
    monkeypatch.setattr(bot_module.bot, "create_application_emoji", create)
    monkeypatch.setattr(bot_module.bot, "look", embeds.Look())
    run(bot_module.bot.load_emojis())
    assert sorted(created) == ["rank_or_3", "team_7"], "seules les images présentes, pas celles déjà envoyées"
    assert bot_module.bot.look.emojis == {"team_3": "<:team_3:1>", "team_7": "<:team_7:1>", "rank_or_3": "<:rank_or_3:1>"}


def test_load_emojis_without_access(monkeypatch):
    async def refused():
        raise discord.HTTPException(types.SimpleNamespace(status=401, reason="Unauthorized"), "non")
    monkeypatch.setattr(bot_module.bot, "fetch_application_emojis", refused)
    monkeypatch.setattr(bot_module.bot, "look", embeds.Look())
    run(bot_module.bot.load_emojis())
    assert bot_module.bot.look.emojis == {}, "émojis Unicode à la place"


# --- réglages par variables d'environnement ---

def test_settings_from_environment(monkeypatch):
    monkeypatch.setenv("RESULTS_CHANNELS", " 111:fr, 222:en ,333, ")
    monkeypatch.setenv("RESULTS_KINDS", "ranked,private")
    monkeypatch.setenv("DISCORD_GUILD_ID", "42")
    monkeypatch.setenv("SITE_URL", "https://x.exemple")
    try:
        mod = importlib.reload(bot_module)
        assert mod.RESULTS_CHANNELS == [(111, "fr"), (222, "en"), (333, "fr")]
        assert mod.RESULTS_KINDS == {"ranked", "private"} and mod.GUILD_ID == 42
        assert mod.bot.look.site == "https://x.exemple"
    finally:
        monkeypatch.undo()
        importlib.reload(bot_module)


def test_main_without_token(monkeypatch):
    monkeypatch.setattr(bot_module, "TOKEN", "")
    with pytest.raises(SystemExit):
        bot_module.main()
