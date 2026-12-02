# Bases de données orientées colonnes avec ScyllaDB

Projet pédagogique : comprendre les bases NoSQL **orientées colonnes** (famille de Cassandra) en manipulant un vrai cluster **ScyllaDB** de 3 nœuds avec Docker.

**Réalisé par :** EL Bahri Omar et Mechergui Mohamed Aziz

## Ce que montre le projet

| Notion | Ce que l'on observe dans la démo |
|---|---|
| Architecture en anneau, sans maître | Aucun nœud n'est « le chef » : on arrête n'importe lequel |
| Réplication (RF) | Chaque donnée existe en 3 copies, une par nœud |
| Cohérence ajustable | `ONE`, `QUORUM`, `ALL` : combien de copies doivent répondre |
| CRUD en CQL | `INSERT`, `SELECT`, `UPDATE`, `DELETE` |
| Index secondaire | Chercher sur une colonne qui n'est pas une clé |
| `ALLOW FILTERING` | Pourquoi une requête est refusée, et le prix de son autorisation |
| TTL | Une donnée qui s'efface seule après un délai |
| Tolérance aux pannes | Le client continue de lire quand un nœud est arrêté |

## Comment l'essayer

Le projet se lance avec **Docker** : un vrai cluster ScyllaDB de 3 nœuds sur votre ordinateur (voir ci-dessous).

## Le cas d'exemple

Une table de **mesures de capteurs** (IoT) :

| Colonne | Rôle |
|---|---|
| `capteur_id` | **Clé de partition** : décide sur quels nœuds la donnée est placée |
| `instant` | **Clé de clustering** : trie les mesures d'un capteur (la plus récente d'abord) |
| `temperature`, `etat` | Valeurs mesurées |

```
Votre programme ──► un nœud (coordinateur) ──► 3 copies : node1, node2, node3
```

## Contenu du dépôt

```
├── README.md              Ce guide
├── docker-compose.yml     Cluster de 3 nœuds + client, en une commande
├── cql/
│   ├── schema.cql         Création du keyspace et de la table
│   └── demo.cql           Scénario complet : CRUD, index, filtrage, TTL
└── client/
    ├── shell.py           Console qui survit à l'arrêt d'un nœud
    ├── client.py          Lecture en boucle : montre la bascule automatique
    └── Dockerfile         Image Python avec le pilote ScyllaDB
```

## Prérequis

- Docker Desktop installé et démarré.
- Au moins **4 Go de mémoire** pour Docker (Settings → Resources).
- Internet, pour télécharger les images la première fois.

Les blocs `powershell` se tapent dans PowerShell (ou n'importe quel terminal), les blocs `sql` dans `cqlsh`.



## Méthode manuelle : étape par étape

Utile pour comprendre ce que fait chaque commande.

### Étape 1 : vérifier Docker
```powershell
docker version
docker ps -a
```
Docker répond, et aucun conteneur du même nom n'existe.

### Étape 2 : créer le réseau
```powershell
docker network create scylla-net
```
Un réseau privé où les conteneurs se trouvent par leur **nom** (`scylla-node1`…).

### Étape 3 : créer le nœud 1
```powershell
docker run --name scylla-node1 --network scylla-net -d scylladb/scylla --smp 1 --memory 750M --overprovisioned 1 --reactor-backend=epoll
```
Télécharge ScyllaDB et démarre le premier nœud en arrière-plan.

| Option | Rôle |
|---|---|
| `--name` | Nom du conteneur |
| `--network` | Réseau utilisé |
| `-d` | Exécution en arrière-plan |
| `--smp 1` | Un seul cœur par nœud |
| `--memory 750M` | Mémoire donnée à ScyllaDB |
| `--overprovisioned 1` | Machine partagée avec d'autres programmes |
| `--reactor-backend=epoll` | Évite certains problèmes d'entrées/sorties sous Docker |

### Étape 4 : attendre que le nœud 1 soit prêt
```powershell
docker exec -it scylla-node1 nodetool status
```
Répétez jusqu'à voir `UN`. Des erreurs « 404 Not Found » au début signifient que le nœud démarre encore : patientez 1 à 2 minutes.

### Étape 5 : créer le nœud 2
```powershell
docker run --name scylla-node2 --network scylla-net -d scylladb/scylla --seeds=scylla-node1 --smp 1 --memory 750M --overprovisioned 1 --reactor-backend=epoll
docker exec -it scylla-node1 nodetool status
```
`--seeds=scylla-node1` indique au nœud 2 **qui contacter pour rejoindre le cluster**. Ce n'est pas un maître. Attendez **2 lignes `UN`**.

### Étape 6 : créer le nœud 3
```powershell
docker run --name scylla-node3 --network scylla-net -d scylladb/scylla --seeds=scylla-node1 --smp 1 --memory 750M --overprovisioned 1 --reactor-backend=epoll
docker exec -it scylla-node1 nodetool status
```
Attendez **3 lignes `UN`**.

### Étape 7 : créer le schéma
```powershell
docker exec -it scylla-node1 cqlsh
```
Ouvre la console CQL, puis :
```sql
CREATE KEYSPACE IF NOT EXISTS demo
WITH replication = {'class': 'NetworkTopologyStrategy', 'replication_factor': 3}
AND tablets = {'enabled': false};
USE demo;
CREATE TABLE IF NOT EXISTS mesures (
  capteur_id text, instant timestamp, temperature double, etat text,
  PRIMARY KEY (capteur_id, instant)
) WITH CLUSTERING ORDER BY (instant DESC);
EXIT;
```
`replication_factor': 3` crée 3 copies de chaque donnée. `tablets = false` utilise l'ancien mode de répartition, qui autorise l'index dans ce cluster à un seul rack.

### Étape 8 : créer le client (console résistante aux pannes)

Depuis le dossier du projet :
```powershell
docker run -dit --name scylla-client --network scylla-net python:3.12-slim
docker exec scylla-client pip install scylla-driver
docker cp client/shell.py scylla-client:/shell.py
docker cp client/client.py scylla-client:/client.py
```
Le client tourne dans un conteneur **séparé** des nœuds et se connecte aux trois. Son rôle est expliqué dans la section [Pourquoi `cqlsh` se ferme-t-il ?](#pourquoi-cqlsh-se-ferme-t-il-quand-jarrête-node1-).

---

## La démonstration

Le fichier `cql/demo.cql` contient toutes les requêtes. Collez-les **bloc par bloc** dans `cqlsh` en commentant les résultats.

```powershell
docker exec -it scylla-node1 cqlsh
```

| Étape | Requête | Ce qu'on explique |
|---|---|---|
| Create | `INSERT INTO mesures (…) VALUES (…);` | Ajout de mesures |
| Read | `SELECT * FROM mesures WHERE capteur_id = 'C1';` | Lecture par clé de partition : le cas efficace |
| Update | `UPDATE mesures SET temperature = 22.0 WHERE …` | Un `UPDATE` est un « upsert » : il crée la ligne si elle manque |
| Delete | `DELETE FROM mesures WHERE …` | Écrit un marqueur (tombstone), purgé plus tard |
| Intervalle | `… AND instant >= '…'` | Les mesures sont triées par `instant` |
| Agrégats | `SELECT count(*), avg(temperature) …` | Calculs sur une partition |
| Index | `CREATE INDEX idx_etat ON mesures (etat);` | Chercher sur `etat`, qui n'est pas une clé |
| `ALLOW FILTERING` | `SELECT … WHERE temperature > 22;` | **Refusée** : coût imprévisible. Avec `ALLOW FILTERING`, elle passe |
| TTL | `INSERT … USING TTL 60;` | La ligne disparaît après 60 secondes |

## Toutes les commandes de manipulation de la base

Toutes ces commandes se tapent dans `cqlsh` (`docker exec -it scylla-node1 cqlsh`) ou dans `shell.py` (voir la remarque à la fin de la section), sauf les blocs `powershell`. Chaque commande se termine par `;`.

### 1. Explorer et structurer

Lister les keyspaces :
```sql
DESCRIBE KEYSPACES;
```
Voir la définition du keyspace, dont le RF :
```sql
DESCRIBE KEYSPACE demo;
```
Choisir le keyspace de travail :
```sql
USE demo;
```
Lister les tables du keyspace :
```sql
DESCRIBE TABLES;
```
Voir la structure d'une table :
```sql
DESCRIBE TABLE mesures;
```
Créer un keyspace avec 3 copies de chaque donnée :
```sql
CREATE KEYSPACE IF NOT EXISTS demo
WITH replication = {'class': 'NetworkTopologyStrategy', 'replication_factor': 3}
AND tablets = {'enabled': false};
```
Créer une table :
```sql
CREATE TABLE IF NOT EXISTS mesures (
  capteur_id text, instant timestamp, temperature double, etat text,
  PRIMARY KEY (capteur_id, instant)
) WITH CLUSTERING ORDER BY (instant DESC);
```
Ajouter une colonne à une table existante :
```sql
ALTER TABLE mesures ADD unite text;
```
Fixer une durée de vie par défaut (en secondes) pour toute la table :
```sql
ALTER TABLE mesures WITH default_time_to_live = 86400;
```
Annuler cette durée de vie par défaut :
```sql
ALTER TABLE mesures WITH default_time_to_live = 0;
```

### 2. Créer des données (CREATE)

Ajouter une mesure :
```sql
INSERT INTO mesures (capteur_id, instant, temperature, etat)
VALUES ('C1', '2026-11-29 10:00:00+0000', 21.5, 'OK');
```
Ajouter les autres mesures de la démo :
```sql
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C1', '2026-11-29 11:00:00+0000', 23.0, 'OK');
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C1', '2026-11-29 12:00:00+0000', 35.2, 'ALERTE');
INSERT INTO mesures (capteur_id, instant, temperature, etat) VALUES ('C2', '2026-11-29 10:00:00+0000', 18.4, 'OK');
```
Ajouter une mesure uniquement si elle n'existe pas déjà (transaction légère, plus lente) :
```sql
INSERT INTO mesures (capteur_id, instant, temperature, etat)
VALUES ('C4', '2026-11-29 14:00:00+0000', 19.0, 'OK') IF NOT EXISTS;
```
Ajouter une mesure qui disparaîtra après 60 secondes :
```sql
INSERT INTO mesures (capteur_id, instant, temperature, etat)
VALUES ('C3', '2026-11-29 13:00:00+0000', 20.0, 'TEMP') USING TTL 60;
```

### 3. Lire et interroger (READ)

Lire toute la table (coûteux sur de gros volumes) :
```sql
SELECT * FROM mesures;
```
Lire une partition, le cas le plus efficace :
```sql
SELECT * FROM mesures WHERE capteur_id = 'C1';
```
Choisir certaines colonnes :
```sql
SELECT instant, temperature FROM mesures WHERE capteur_id = 'C1';
```
Lire plusieurs partitions à la fois :
```sql
SELECT * FROM mesures WHERE capteur_id IN ('C1', 'C2');
```
Lire une mesure précise :
```sql
SELECT * FROM mesures WHERE capteur_id = 'C1' AND instant = '2026-11-29 10:00:00+0000';
```
Filtrer sur un intervalle de temps :
```sql
SELECT * FROM mesures
WHERE capteur_id = 'C1'
AND instant >= '2026-11-29 10:30:00+0000'
AND instant <= '2026-11-29 12:00:00+0000';
```
Trier du plus ancien au plus récent et limiter le nombre de lignes :
```sql
SELECT * FROM mesures WHERE capteur_id = 'C1' ORDER BY instant ASC LIMIT 2;
```
Compter les mesures d'un capteur :
```sql
SELECT count(*) FROM mesures WHERE capteur_id = 'C1';
```
Calculer le minimum, le maximum et la moyenne :
```sql
SELECT min(temperature), max(temperature), avg(temperature)
FROM mesures WHERE capteur_id = 'C1';
```

### 4. Modifier (UPDATE)

Modifier une température :
```sql
UPDATE mesures SET temperature = 22.0
WHERE capteur_id = 'C1' AND instant = '2026-11-29 10:00:00+0000';
```
Modifier plusieurs colonnes à la fois :
```sql
UPDATE mesures SET temperature = 36.0, etat = 'ALERTE'
WHERE capteur_id = 'C1' AND instant = '2026-11-29 12:00:00+0000';
```
Modifier avec une durée de vie (la valeur expire après 120 secondes) :
```sql
UPDATE mesures USING TTL 120 SET etat = 'TEMP'
WHERE capteur_id = 'C1' AND instant = '2026-11-29 11:00:00+0000';
```
Vérifier le résultat :
```sql
SELECT * FROM mesures WHERE capteur_id = 'C1';
```
Rappel : `UPDATE` est un « upsert » ; si la ligne n'existe pas, elle est créée.

### 5. Supprimer (DELETE)

Supprimer une seule valeur (la colonne devient `null`) :
```sql
DELETE etat FROM mesures
WHERE capteur_id = 'C2' AND instant = '2026-11-29 10:00:00+0000';
```
Supprimer une ligne entière :
```sql
DELETE FROM mesures
WHERE capteur_id = 'C2' AND instant = '2026-11-29 10:00:00+0000';
```
Supprimer toute une partition (toutes les mesures d'un capteur) :
```sql
DELETE FROM mesures WHERE capteur_id = 'C1';
```
Vider une table sans la supprimer :
```sql
TRUNCATE mesures;
```
Une suppression écrit un marqueur (tombstone) ; les données sont réellement purgées plus tard.

### 6. Index secondaire

Créer un index pour chercher sur la colonne `etat` :
```sql
CREATE INDEX IF NOT EXISTS idx_etat ON mesures (etat);
```
Chercher grâce à l'index (si le résultat est vide juste après la création, patienter et relancer) :
```sql
SELECT * FROM mesures WHERE etat = 'ALERTE';
```
Supprimer l'index :
```sql
DROP INDEX IF EXISTS idx_etat;
```

### 7. ALLOW FILTERING

Cette requête est **refusée** : `temperature` n'est ni une clé ni indexée :
```sql
SELECT * FROM mesures WHERE temperature > 22;
```
Forcer l'exécution (acceptable sur une petite table, à éviter sur une grande) :
```sql
SELECT * FROM mesures WHERE temperature > 22 ALLOW FILTERING;
```
Filtrer dans une seule partition, plus raisonnable :
```sql
SELECT * FROM mesures WHERE capteur_id = 'C1' AND temperature > 22 ALLOW FILTERING;
```

### 8. TTL (durée de vie)

Afficher le temps restant avant expiration, en secondes :
```sql
SELECT capteur_id, temperature, TTL(temperature) FROM mesures WHERE capteur_id = 'C3';
```
Après 60 secondes, la même lecture ne retourne plus la ligne :
```sql
SELECT * FROM mesures WHERE capteur_id = 'C3';
```

### 9. Niveaux de cohérence

Afficher le niveau actuel :
```sql
CONSISTENCY;
```
Exiger 1, 2 ou 3 copies sur 3 :
```sql
CONSISTENCY ONE;
CONSISTENCY QUORUM;
CONSISTENCY ALL;
```
Le niveau reste actif pour toutes les requêtes suivantes de la session. Voir le tableau plus bas pour ce qui réussit ou échoue selon les nœuds arrêtés.

### 10. Observer le cluster

Dans `cqlsh`, afficher le détail d'exécution d'une requête (nœuds contactés) :
```sql
TRACING ON;
SELECT * FROM mesures WHERE capteur_id = 'C1';
TRACING OFF;
```
Dans PowerShell, voir l'état des nœuds :
```powershell
docker exec -it scylla-node1 nodetool status
```
Voir quels nœuds détiennent les 3 copies d'un capteur :
```powershell
docker exec -it scylla-node1 nodetool getendpoints demo mesures C1
```
Voir la description du cluster :
```powershell
docker exec -it scylla-node1 nodetool describecluster
```

### 11. Nettoyer

Supprimer la table :
```sql
DROP TABLE IF EXISTS mesures;
```
Supprimer tout le keyspace :
```sql
DROP KEYSPACE IF EXISTS demo;
```
Quitter `cqlsh` :
```sql
EXIT;
```

> La console `shell.py` exécute les requêtes CQL (`SELECT`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER`, `DROP`…) et `CONSISTENCY`. Elle ne comprend pas les commandes propres à `cqlsh` : `DESCRIBE`, `TRACING`. Pour celles-ci, utilisez `cqlsh`.

### Réplication et cohérence

`RF` (facteur de réplication) dit **combien de copies existent**. Le niveau de cohérence dit **combien doivent répondre**.

| Niveau (RF = 3) | Réponses exigées | 1 nœud arrêté | 2 nœuds arrêtés |
|---|---|---|---|
| `ONE` | 1 | Réussit | Réussit |
| `QUORUM` | 2 | Réussit | Échoue |
| `ALL` | 3 | Échoue | Échoue |

Une lecture et une écriture en `QUORUM` donnent une cohérence forte, car 2 + 2 > 3.

### Test de panne : l'anneau sans maître

Lancez la console résistante aux pannes :
```powershell
docker exec -it scylla-client python /shell.py
```
```sql
CONSISTENCY QUORUM;
SELECT * FROM mesures;
```
Dans une **deuxième fenêtre**, arrêtez un nœud :
```powershell
docker stop scylla-node1
```
Relancez le `SELECT` dans la console (réessayez une fois si le premier essai échoue). Elle répond toujours, et la ligne `answered by` indique le nœud qui a répondu. Redémarrez ensuite :
```powershell
docker start scylla-node1
```

Pour voir la bascule en continu, lancez plutôt `docker exec -it scylla-client python /client.py` : il lit toutes les 2 secondes et affiche le coordinateur.

### Pourquoi `cqlsh` se ferme-t-il quand j'arrête node1 ?

`docker exec -it scylla-node1 cqlsh` lance la console **dans le conteneur node1**. Arrêter node1 arrête aussi la console. Le cluster, lui, continue : les données restent servies par node2 et node3.

```
cqlsh dans node1 :   Vous → [ node1 : cqlsh + base ] ── node2, node3
client séparé :      Vous → [ client ] ──► node1, node2, node3   (continue si node1 tombe)
```

C'est le rôle d'un pilote d'application : connaître plusieurs nœuds et passer de l'un à l'autre.

---

## Après un arrêt de Docker ou de l'ordinateur

ScyllaDB demande qu'au moins 2 nœuds sur 3 soient joignables pour reprendre. Redémarrez donc les nœuds **un par un**, en attendant `UN` entre chaque :
```powershell
docker start scylla-node1
docker exec -it scylla-node1 nodetool status
docker start scylla-node2
docker exec -it scylla-node1 nodetool status
docker start scylla-node3
docker exec -it scylla-node1 nodetool status
docker start scylla-client
```
**Ne supprimez pas les conteneurs** depuis Docker Desktop : cela efface les données.

## Dépannage

| Symptôme | Cause et action |
|---|---|
| `nodetool` : « 404 Not Found » | Le nœud démarre encore. Attendre 1 à 2 minutes |
| `Connection refused` sur le port 9042 | Même cause : les nœuds ne sont pas prêts. Vérifier `nodetool status` |
| `UnresolvableContactPoints` | Le client n'est pas sur le réseau : `docker network connect scylla-net scylla-client`. Ou les nœuds sont arrêtés |
| Un conteneur s'arrête seul | Mémoire insuffisante : donner 4 Go ou plus à Docker. Voir `docker logs --tail 50 scylla-node1` |
| « name is already in use » | Le conteneur existe : `docker start <nom>` |
| Requête refusée avec `ALLOW FILTERING` | Comportement normal : voir la démonstration |

## Tout supprimer

**Les données sont perdues.**
```powershell
docker compose down -v
```
Pour la méthode manuelle :
```powershell
docker rm -f scylla-node1 scylla-node2 scylla-node3 scylla-client
docker network rm scylla-net
```

## Remarques

- ScyllaDB a changé de licence : les versions récentes sont « source available », avec des conditions d'usage gratuit. Vérifiez la [licence officielle](https://www.scylladb.com/scylladb-software-license-agreement/) avant tout usage hors évaluation. Apache Cassandra, de la même famille, reste open source.
- Cette démo est une **simulation de trois serveurs sur un seul ordinateur** : si l'ordinateur s'arrête, tout s'arrête.
- Les fichiers Docker de ce dépôt n'ont pas pu être exécutés lors de leur rédaction : testez-les une fois avant une présentation.
