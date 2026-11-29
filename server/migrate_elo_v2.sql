-- Elo en ligne, échelle v2 (mod 1.7) : départ 400 au lieu de 1000, rangs Bois 0 .. Challenger 1800 (voir notes/elo.md).
-- On retire 600 partout : l'Elo ne dépend que des écarts, donc les gains et pertes ne changent pas. Plancher à 0.
-- À lancer UNE SEULE FOIS par base, serveur de jeu arrêté :
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f server/migrate_elo_v2.sql
-- La table elo_scale garde la trace : une deuxième exécution ne fait rien.

BEGIN;

CREATE TABLE IF NOT EXISTS elo_scale (version integer PRIMARY KEY, applied timestamptz NOT NULL DEFAULT now());

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM elo_scale WHERE version = 2) THEN
        RAISE NOTICE 'echelle Elo v2 deja appliquee, rien a faire';
        RETURN;
    END IF;

    UPDATE players SET elo = GREATEST(0, elo - 600), peak = GREATEST(0, peak - 600);
    UPDATE match_players SET elo_before = GREATEST(0, elo_before - 600), elo_after = GREATEST(0, elo_after - 600)
        WHERE elo_before IS NOT NULL;
    UPDATE live_matches SET host_elo = GREATEST(0, host_elo - 600) WHERE host_elo IS NOT NULL AND host_elo > 0;
    UPDATE live_matches SET guest_elo = GREATEST(0, guest_elo - 600) WHERE guest_elo IS NOT NULL AND guest_elo > 0;
    ALTER TABLE players ALTER COLUMN elo SET DEFAULT 400;
    ALTER TABLE players ALTER COLUMN peak SET DEFAULT 400;
    INSERT INTO elo_scale (version) VALUES (2);
END $$;

COMMIT;
