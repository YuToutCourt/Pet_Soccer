"""Données du jeu et textes du bot dans les trois langues (repris de web/lib/game.ts : garder les deux d'accord)."""

LANGS = ("fr", "en", "pl")


def lang_of(locale):
    """Langue d'une interaction Discord (discord.Locale ou texte « fr », « en-US », « pl »...)."""
    code = str(getattr(locale, "value", locale) or "").lower()
    if code.startswith("fr"):
        return "fr"
    if code.startswith("pl"):
        return "pl"
    return "en"


# --- équipes (EAnimals 0..15) ---

TEAMS = {
    0: ("Bearchester United", "🐻", 0x8B5E3C, "T_Logo_Bearchester.png"),
    1: ("Bullrusia Dortmund", "🐂", 0xFFD700, "T_Logo_Bullrusia.png"),
    2: ("Deportivo la Chickeno", "🐓", 0xE8A020, "T_Logo_Chickena.png"),
    3: ("Dynamo Tiranosaurus", "🦕", 0x4CAF50, "T_Logo_Dynamo.png"),
    4: ("Frogen Leverkusen", "🐸", 0x2ECC71, "T_Logo_Frogen.png"),
    5: ("Giraffinaikos", "🦒", 0xF4A261, "T_Logo_Giraffinaikos.png"),
    6: ("Wisla Gorillakov", "🦍", 0x6C757D, "T_Logo_Gorilakov.png"),
    7: ("Lyon Lions", "🦁", 0xE74C3C, "T_Logo_Lions.png"),
    8: ("Ajax Panterdam", "🐆", 0xE67E22, "T_Logo_Panterdam.png"),
    9: ("Shalke Sharks", "🦈", 0x3498DB, "T_Logo_Sharks.png"),
    10: ("Fc Turtelona", "🐢", 0x1ABC9C, "T_Logo_Turtelona.png"),
    11: ("As Robots", "🤖", 0x9B59B6, "T_Logo_Robots.png"),
    12: ("Real Pandrid", "🐼", 0xECF0F1, "T_Logo_Pandrid.png"),
    13: ("Borussia Tigermund", "🐯", 0xF39C12, "T_Logo_Tigermund.png"),
    14: ("Pingu Saint-Germain", "🐧", 0x1F2C6E, "T_Logo_PinguSG.png"),
    15: ("Juvelephantus", "🐘", 0x9AA0AA, "T_Logo_Juvelephantus.png"),
}

FOOTBALLERS = {
    0: ["Beartez", "Silvet", "Cabell", "Owel", "Banc", "Honeys", "Furson"],
    1: ["Laman", "Worm", "Hornler", "Picken", "Biboc", "Dudu", "Buller"],
    2: ["Blufon", "Djalima", "Tistan", "Palbo", "Maycray", "Chickaldo", "Beako"],
    3: ["Shokolovsky", "Hoko", "Dmitrozaur", "Kardazaur", "Shevchoktyl", "Rexbrov", "Jurassov"],
    4: ["Bit", "Ziko", "Frogler", "Kissen", "Dissel", "Backlack", "Greenvald"],
    5: ["Nikolipokis", "Vitanodis", "Binasos", "Georgos", "Zebronis", "Giraffis", "Longneck"],
    6: ["Donkdek", "Gorilec", "Franco", "Kos", "Gulavik", "Rabbit", "Monkeysky"],
    7: ["Pupet", "Papaca", "Roaret", "Brucet", "Ardenson", "Clawinho", "Mane"],
    8: ["Glim", "Mixel", "VarDenVan", "Hopsam", "Pantasek", "VanPan", "Pinker"],
    9: ["Shreck", "Halok", "Valbok", "Nec", "Bierteeff", "Snack", "Sharptooth"],
    10: ["Banano", "Pulol", "Rolado", "Sorgi", "Turtelsson", "DeBro", "Shellbo"],
    11: ["Cajax", "Z-B", "Z-G", "R-M", "Batterystuta", "N-S", "R4"],
    12: ["Bambillas", "Hierpanda", "Bamberto Carlos", "Makebambou", "Zipandane", "Pandigo", "Raulpanda"],
    13: ["Tigermann", "Grrrns", "Rawrhl", "Stripicky", "Felinoso", "Kroller", "Rayuraldo"],
    14: ["Donnarumpingu", "Marquinpingu", "Banquisio", "Kimpingbembe", "Verrattoiseau", "Mbappingu", "Neymanchot"],
    15: ["Buffanton", "Chiellefant", "Bonuccorne", "Pirlophant", "Trompezeguet", "Del Pachyderme", "Ronaldefense"],
}


def team_name(animal):
    return TEAMS[animal][0] if animal in TEAMS else "?"


def team_color(animal, default=0x5865F2):
    return TEAMS[animal][2] if animal in TEAMS else default


def footballer(animal, number):
    try:
        return FOOTBALLERS[animal][number]
    except (KeyError, IndexError, TypeError):
        return "?"


# --- rangs (data/elo.scr, échelle v2) : du plus haut au plus bas ---

RANKS = [
    # (min, identifiant, couleur, emoji de secours)
    (1800, "Challenger", 0xE654D6, "👑"),
    (1500, "Diamant", 0x70A6FF, "💎"),
    (1200, "Platine", 0x78E6CC, "💠"),
    (900, "Or", 0xFFD700, "🥇"),
    (600, "Argent", 0xC0C0C0, "🥈"),
    (300, "Bronze", 0xCD7F32, "🥉"),
    (0, "Bois", 0xA67C52, "🪵"),
]
DIVISIONS = 3

RANK_NAMES = {
    "fr": {"Challenger": "Challenger", "Diamant": "Diamant", "Platine": "Platine", "Or": "Or", "Argent": "Argent", "Bronze": "Bronze", "Bois": "Bois"},
    "en": {"Challenger": "Challenger", "Diamant": "Diamond", "Platine": "Platinum", "Or": "Gold", "Argent": "Silver", "Bronze": "Bronze", "Bois": "Wood"},
    "pl": {"Challenger": "Challenger", "Diamant": "Diament", "Platine": "Platyna", "Or": "Złoto", "Argent": "Srebro", "Bronze": "Brąz", "Bois": "Drewno"},
}


class Tier:
    """Palier précis : rang, division (3, 2, 1 ; 0 pour Challenger), bornes [low, high[ et image du badge."""

    def __init__(self, elo):
        i = next((k for k, r in enumerate(RANKS) if elo >= r[0]), len(RANKS) - 1)
        self.min, self.rank, self.color, self.emoji = RANKS[i]
        if i == 0:
            self.division, self.low, self.high = 0, self.min, None
            self.badge = "T_Rank_%s.png" % self.rank
        else:
            width = (RANKS[i - 1][0] - self.min) // DIVISIONS
            pos = max(0, min(DIVISIONS - 1, (elo - self.min) // width))
            self.division = DIVISIONS - pos
            self.low, self.high = self.min + pos * width, self.min + (pos + 1) * width
            self.badge = "T_Rank_%s_%d.png" % (self.rank, self.division)

    def label(self, lang):
        name = RANK_NAMES[lang][self.rank]
        return "%s %d" % (name, self.division) if self.division else name

    def key(self):
        return (self.rank, self.division)


SCHEMES = {
    "fr": {"ORIGINE": "Jeu d'origine", "EQUILIBRE": "Équilibre", "BETON": "Béton", "CONTRE": "Contre", "INDIVIDUEL": "Individuel", "ATTAQUE": "Attaque"},
    "en": {"ORIGINE": "Original game", "EQUILIBRE": "Balanced", "BETON": "Park the bus", "CONTRE": "Counter", "INDIVIDUEL": "Man marking", "ATTAQUE": "Attack"},
    "pl": {"ORIGINE": "Gra oryginalna", "EQUILIBRE": "Równowaga", "BETON": "Beton", "CONTRE": "Kontra", "INDIVIDUEL": "Krycie indywidualne", "ATTAQUE": "Atak"},
}

SUPERS = {
    "fr": ["Tir", "Feinte", "Vitesse", "Mur", "Gel", "Ballon fou", "Aimant", "Tir double"],
    "en": ["Shot", "Feint", "Speed", "Wall", "Freeze", "Crazy ball", "Magnet", "Double shot"],
    "pl": ["Strzał", "Zwód", "Szybkość", "Mur", "Zamrożenie", "Szalona piłka", "Magnes", "Podwójny strzał"],
}

KINDS = {
    "fr": {"ranked": "Classé", "private": "Salon privé", "league": "Ligue", "cup": "Tournoi"},
    "en": {"ranked": "Ranked", "private": "Private room", "league": "League", "cup": "Tournament"},
    "pl": {"ranked": "Rankingowy", "private": "Prywatny pokój", "league": "Liga", "cup": "Turniej"},
}


def scheme_name(scheme, lang):
    return SCHEMES[lang].get(scheme, scheme) if scheme else "?"


# --- textes du bot ---

T = {
    "fr": {
        "not_found": "Aucun joueur classé ne s'appelle **{name}**.",
        "match_not_found": "Le match n°{id} n'existe pas.",
        "rank_pos": "#{pos} sur {total}",
        "elo": "Elo",
        "peak": "Record",
        "record": "Bilan",
        "winrate": "Victoires",
        "wdl": "{w} V · {d} N · {l} D",
        "form": "Forme",
        "next": "{n} pts avant **{tier}**",
        "top": "Au sommet du classement",
        "teams": "Équipes préférées",
        "team_line": "{n} matchs · {pct} % de victoires",
        "tactic": "Tactique préférée",
        "tactics": "Tactiques",
        "averages": "Moyennes par match",
        "avg_line": "⚽ {goals} buts · 🎯 {shots} tirs · 🕹️ {poss} % possession · 📨 {passes} % passes réussies",
        "last_matches": "Derniers matchs",
        "no_match": "Pas encore de match.",
        "last_seen": "Vu {ago}",
        "placement": "Placement : {n}/10 matchs",
        "leaderboard": "Classement",
        "leaderboard_rank": "Classement · {rank}",
        "leaderboard_empty": "Personne n'est encore classé ici.",
        "players_count": "{n} joueurs classés",
        "match_title": "Match n°{id}",
        "forfeit": "Forfait de {name}",
        "golden": "But en or",
        "stats": "Statistiques",
        "st_shots": "Tirs",
        "st_poss": "Possession",
        "st_passes": "Passes",
        "st_rec": "Récupérations",
        "st_saves": "Arrêts",
        "st_supers": "Supers",
        "goals": "Buts",
        "own_goal": "c.s.c.",
        "promoted": "⬆️ **{name}** monte en **{tier}** !",
        "demoted": "⬇️ **{name}** descend en **{tier}**",
        "duration": "{m} min",
        "live": "En direct",
        "live_empty": "Aucun match en cours. Lance une partie rapide !",
        "spectators": "{n} spectateurs",
        "half_time": "{half}ᵉ mi-temps",
        "golden_time": "But en or",
        "ended": "Terminé",
        "status": "Serveur de jeu",
        "status_off": "🔴 Le serveur de jeu ne répond pas.",
        "online": "En ligne",
        "queued": "En file d'attente",
        "playing": "Matchs en cours",
        "totals": "Depuis le début",
        "totals_line": "{players} joueurs · {matches} matchs · {goals} buts",
        "meta": "Méta des équipes",
        "meta_desc": "Score des équipes en {kind} (victoire = 1, nul = ½), {n} matchs.",
        "meta_line": "{score} % · {n} matchs",
        "meta_empty": "Pas assez de matchs pour une méta.",
        "all_kinds": "tous les modes",
        "site": "Voir sur le site",
        "presence": "{online} en ligne · {live} matchs",
        "new_result": "Nouveau résultat",
    },
    "en": {
        "not_found": "No ranked player is called **{name}**.",
        "match_not_found": "Match #{id} does not exist.",
        "rank_pos": "#{pos} of {total}",
        "elo": "Elo",
        "peak": "Peak",
        "record": "Record",
        "winrate": "Win rate",
        "wdl": "{w} W · {d} D · {l} L",
        "form": "Form",
        "next": "{n} pts to **{tier}**",
        "top": "Top of the ladder",
        "teams": "Favourite teams",
        "team_line": "{n} games · {pct}% wins",
        "tactic": "Favourite tactic",
        "tactics": "Tactics",
        "averages": "Per-game averages",
        "avg_line": "⚽ {goals} goals · 🎯 {shots} shots · 🕹️ {poss}% possession · 📨 {passes}% passes completed",
        "last_matches": "Recent matches",
        "no_match": "No match yet.",
        "last_seen": "Seen {ago}",
        "placement": "Placement: {n}/10 games",
        "leaderboard": "Leaderboard",
        "leaderboard_rank": "Leaderboard · {rank}",
        "leaderboard_empty": "Nobody is ranked here yet.",
        "players_count": "{n} ranked players",
        "match_title": "Match #{id}",
        "forfeit": "{name} forfeited",
        "golden": "Golden goal",
        "stats": "Stats",
        "st_shots": "Shots",
        "st_poss": "Possession",
        "st_passes": "Passes",
        "st_rec": "Recoveries",
        "st_saves": "Saves",
        "st_supers": "Supers",
        "goals": "Goals",
        "own_goal": "o.g.",
        "promoted": "⬆️ **{name}** is promoted to **{tier}**!",
        "demoted": "⬇️ **{name}** drops to **{tier}**",
        "duration": "{m} min",
        "live": "Live",
        "live_empty": "No match right now. Start a quick match!",
        "spectators": "{n} spectators",
        "half_time": "Half {half}",
        "golden_time": "Golden goal",
        "ended": "Finished",
        "status": "Game server",
        "status_off": "🔴 The game server is not answering.",
        "online": "Online",
        "queued": "In queue",
        "playing": "Live matches",
        "totals": "All time",
        "totals_line": "{players} players · {matches} matches · {goals} goals",
        "meta": "Team meta",
        "meta_desc": "Team score in {kind} (win = 1, draw = ½), {n} matches.",
        "meta_line": "{score}% · {n} games",
        "meta_empty": "Not enough matches for a meta yet.",
        "all_kinds": "all modes",
        "site": "Open on the website",
        "presence": "{online} online · {live} matches",
        "new_result": "New result",
    },
    "pl": {
        "not_found": "Żaden gracz rankingowy nie nazywa się **{name}**.",
        "match_not_found": "Mecz nr {id} nie istnieje.",
        "rank_pos": "#{pos} z {total}",
        "elo": "Elo",
        "peak": "Rekord",
        "record": "Bilans",
        "winrate": "Zwycięstwa",
        "wdl": "{w} W · {d} R · {l} P",
        "form": "Forma",
        "next": "{n} pkt do **{tier}**",
        "top": "Szczyt rankingu",
        "teams": "Ulubione drużyny",
        "team_line": "{n} meczów · {pct}% zwycięstw",
        "tactic": "Ulubiona taktyka",
        "tactics": "Taktyki",
        "averages": "Średnio na mecz",
        "avg_line": "⚽ {goals} goli · 🎯 {shots} strzałów · 🕹️ {poss}% posiadania · 📨 {passes}% celnych podań",
        "last_matches": "Ostatnie mecze",
        "no_match": "Brak meczów.",
        "last_seen": "Widziany {ago}",
        "placement": "Kwalifikacje: {n}/10 meczów",
        "leaderboard": "Ranking",
        "leaderboard_rank": "Ranking · {rank}",
        "leaderboard_empty": "Nikt nie jest tu jeszcze sklasyfikowany.",
        "players_count": "{n} graczy w rankingu",
        "match_title": "Mecz nr {id}",
        "forfeit": "Walkower: {name}",
        "golden": "Złoty gol",
        "stats": "Statystyki",
        "st_shots": "Strzały",
        "st_poss": "Posiadanie",
        "st_passes": "Podania",
        "st_rec": "Odbiory",
        "st_saves": "Obrony",
        "st_supers": "Supery",
        "goals": "Gole",
        "own_goal": "sam.",
        "promoted": "⬆️ **{name}** awansuje do **{tier}**!",
        "demoted": "⬇️ **{name}** spada do **{tier}**",
        "duration": "{m} min",
        "live": "Na żywo",
        "live_empty": "Brak meczów. Zagraj szybki mecz!",
        "spectators": "{n} widzów",
        "half_time": "{half}. połowa",
        "golden_time": "Złoty gol",
        "ended": "Koniec",
        "status": "Serwer gry",
        "status_off": "🔴 Serwer gry nie odpowiada.",
        "online": "Online",
        "queued": "W kolejce",
        "playing": "Mecze na żywo",
        "totals": "Od początku",
        "totals_line": "{players} graczy · {matches} meczów · {goals} goli",
        "meta": "Meta drużyn",
        "meta_desc": "Wynik drużyn w trybie {kind} (zwycięstwo = 1, remis = ½), {n} meczów.",
        "meta_line": "{score}% · {n} meczów",
        "meta_empty": "Za mało meczów na metę.",
        "all_kinds": "wszystkie tryby",
        "site": "Zobacz na stronie",
        "presence": "{online} online · {live} meczów",
        "new_result": "Nowy wynik",
    },
}

AGO = {
    "fr": lambda n, u: "il y a %d %s" % (n, {"s": "s", "min": "min", "h": "h", "d": "j"}[u]),
    "en": lambda n, u: "%d %s ago" % (n, u),
    "pl": lambda n, u: "%d %s temu" % (n, {"s": "s", "min": "min", "h": "godz.", "d": "dzień" if n == 1 else "dni"}[u]),
}


def ago(seconds, lang):
    s = max(0, int(seconds))
    if s < 60:
        return AGO[lang](s, "s")
    if s < 3600:
        return AGO[lang](s // 60, "min")
    if s < 86400:
        return AGO[lang](s // 3600, "h")
    return AGO[lang](s // 86400, "d")


def number(n, lang):
    """Milliers séparés à la façon de chaque langue."""
    text = "{:,}".format(int(n))
    return text.replace(",", " " if lang in ("fr", "pl") else ",")


# --- noms et descriptions des commandes slash (Translator de bot.py) ---
# Clé = texte anglais de la commande dans bot.py ; Discord montre la version de la langue du client.
COMMAND_TEXTS = {
    "profile": {"fr": "profil", "pl": "profil"},
    "Player card: Elo, rank, form and recent matches": {
        "fr": "Fiche d'un joueur : Elo, rang, forme et derniers matchs",
        "pl": "Karta gracza: Elo, ranga, forma i ostatnie mecze"},
    "player": {"fr": "joueur", "pl": "gracz"},
    "Player name": {"fr": "Pseudo du joueur", "pl": "Nazwa gracza"},
    "leaderboard": {"fr": "classement", "pl": "ranking"},
    "Top players of the online ladder": {"fr": "Meilleurs joueurs du classement en ligne", "pl": "Najlepsi gracze rankingu online"},
    "rank": {"fr": "rang", "pl": "ranga"},
    "Only one rank": {"fr": "Un seul rang", "pl": "Tylko jedna ranga"},
    "match": {"fr": "match", "pl": "mecz"},
    "Match sheet: score, goals and stats": {"fr": "Feuille de match : score, buts et statistiques", "pl": "Karta meczu: wynik, gole i statystyki"},
    "id": {"fr": "numero", "pl": "numer"},
    "Match number (on the website)": {"fr": "Numéro du match (sur le site)", "pl": "Numer meczu (na stronie)"},
    "live": {"fr": "direct", "pl": "na-zywo"},
    "Matches being played right now": {"fr": "Matchs en cours en ce moment", "pl": "Mecze rozgrywane teraz"},
    "status": {"fr": "serveur", "pl": "serwer"},
    "Game server: players online and queue": {"fr": "Serveur de jeu : joueurs en ligne et file d'attente", "pl": "Serwer gry: gracze online i kolejka"},
    "meta": {"fr": "meta", "pl": "meta"},
    "Best teams of the moment": {"fr": "Meilleures équipes du moment", "pl": "Najlepsze drużyny obecnie"},
    "mode": {"fr": "mode", "pl": "tryb"},
    "Game mode": {"fr": "Mode de jeu", "pl": "Tryb gry"},
    "Ranked": {"fr": "Classé", "pl": "Rankingowy"},
    "League": {"fr": "Ligue", "pl": "Liga"},
    "Private room": {"fr": "Salon privé", "pl": "Prywatny pokój"},
    "Tournament": {"fr": "Tournoi", "pl": "Turniej"},
    "All modes": {"fr": "Tous les modes", "pl": "Wszystkie tryby"},
}
