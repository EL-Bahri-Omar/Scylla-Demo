-- Schéma de la démo : un keyspace répliqué 3 fois et une table de mesures de capteurs.
-- tablets désactivés : permet l'index secondaire avec un seul rack (cluster Docker).
CREATE KEYSPACE IF NOT EXISTS demo
  WITH replication = {'class': 'NetworkTopologyStrategy', 'replication_factor': 3}
  AND tablets = {'enabled': false};
USE demo;
CREATE TABLE IF NOT EXISTS mesures (
  capteur_id  text,
  instant     timestamp,
  temperature double,
  etat        text,
  PRIMARY KEY (capteur_id, instant)
) WITH CLUSTERING ORDER BY (instant DESC);
