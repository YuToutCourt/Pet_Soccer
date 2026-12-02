# Bot Discord

Le bot lit la base du serveur de jeu, sans jamais y écrire, et répond en embeds dans la langue du joueur qui tape la commande (français, anglais ou polonais, selon la langue de son client Discord).

| Commande (fr / en / pl) | Ce qu'elle affiche |
|---|---|
| `/profil` · `/profile` · `/profil` | Elo, rang et division, barre de progression jusqu'à la division suivante, bilan, forme, équipes et tactique préférées, moyennes, 5 derniers matchs |
| `/classement` · `/leaderboard` · `/ranking` | Top 15, en entier ou pour un seul rang |
| `/match` · `/match` · `/mecz` | Score, Elo gagné ou perdu, montées et descentes de rang, buteurs, statistiques, tactiques |
| `/direct` · `/live` · `/na-zywo` | Matchs en cours, minute, score et nombre de spectateurs |
| `/serveur` · `/status` · `/serwer` | Joueurs en ligne, file d'attente, matchs en cours, totaux |
| `/meta` | Tier list des équipes (S à D), en classé, en ligue, en salon privé ou tous modes confondus |

Le bot fait aussi deux choses tout seul :
- il poste la feuille de chaque match fini dans les salons de `RESULTS_CHANNELS`, chacun dans sa langue ;
- son statut affiche le nombre de joueurs en ligne et de matchs en cours.

Au premier démarrage, il envoie les logos d'équipe et les badges de rang comme émojis de l'application (39 images, prises dans `web/public/img`). Les embeds les utilisent ensuite à la place des émojis classiques.

## Mise en place

1. Sur https://discord.com/developers/applications, ouvre **New Application**, puis l'onglet **Bot** › **Reset Token**, et copie le jeton.
2. Dans **OAuth2** › **URL Generator**, coche les scopes `bot` et `applications.commands`, puis les permissions `Send Messages`, `Embed Links` et `Use External Emojis`. Ouvre l'URL obtenue pour inviter le bot.
3. Dans le `.env` du VPS, remplis :
   ```
   COMPOSE_PROFILES=discord
   DISCORD_TOKEN=...
   DISCORD_GUILD_ID=...          # clic droit sur le serveur > Copier l'identifiant (mode développeur)
   RESULTS_CHANNELS=111:fr,222:en,333:pl
   SITE_URL=https://ton-site
   ```
4. `docker compose up -d --build discord`, puis `docker compose logs -f discord`.

Sans `DISCORD_GUILD_ID`, les commandes sont globales et peuvent mettre jusqu'à une heure à apparaître. Sans `SITE_URL`, les embeds n'ont ni liens ni images.

## Aperçu sans Discord

```
python discord_bot/preview.py --lang en --out apercu.html
```

Le script lit la base locale (`--db`, par défaut le Postgres de développement sur le port 54320) et écrit une page qui imite l'affichage de Discord. Il faut `pip install -r discord_bot/requirements.txt`.

Les équipes, rangs et textes du jeu sont recopiés de `web/lib/game.ts` dans `texts.py` : si tu modifies l'un des deux, modifie aussi l'autre.
