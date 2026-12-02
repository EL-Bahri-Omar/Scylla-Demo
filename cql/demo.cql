-- Scénario complet (à exécuter après schema.cql, de préférence bloc par bloc).
USE demo;

-- CREATE
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C1', '2026-11-29 10:00:00+0000', 21.5, 'OK');
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C1', '2026-11-29 11:00:00+0000', 23.0, 'OK');
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C1', '2026-11-29 12:00:00+0000', 35.2, 'ALERTE');
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C2', '2026-11-29 10:00:00+0000', 18.4, 'OK');

-- READ
SELECT * FROM mesures WHERE capteur_id = 'C1';

-- UPDATE
UPDATE mesures SET temperature = 22.0 WHERE capteur_id = 'C1' AND instant = '2026-11-29 10:00:00+0000';

-- DELETE
DELETE FROM mesures WHERE capteur_id = 'C2' AND instant = '2026-11-29 10:00:00+0000';

-- Interrogations
SELECT * FROM mesures WHERE capteur_id = 'C1' AND instant >= '2026-11-29 10:30:00+0000';
SELECT * FROM mesures WHERE capteur_id = 'C1' ORDER BY instant ASC LIMIT 2;
SELECT count(*), min(temperature), max(temperature), avg(temperature) FROM mesures WHERE capteur_id = 'C1';

-- Index secondaire
CREATE INDEX IF NOT EXISTS idx_etat ON mesures (etat);
SELECT * FROM mesures WHERE etat = 'ALERTE';

-- ALLOW FILTERING (la première requête est refusée : c'est normal)
-- SELECT * FROM mesures WHERE temperature > 22;
SELECT * FROM mesures WHERE temperature > 22 ALLOW FILTERING;

-- TTL
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C3', '2026-11-29 13:00:00+0000', 20.0, 'TEMP') USING TTL 60;
SELECT capteur_id, temperature, TTL(temperature) FROM mesures WHERE capteur_id = 'C3';
