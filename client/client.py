import socket
import time

from cassandra import ConsistencyLevel
from cassandra.cluster import Cluster, ExecutionProfile, EXEC_PROFILE_DEFAULT
from cassandra.policies import RoundRobinPolicy

NOEUDS = ["scylla-node1", "scylla-node2", "scylla-node3"]
noms = {}  # adresse IP -> nom du conteneur


def actualiser_noms():
    for nom in NOEUDS:
        try:
            noms[socket.gethostbyname(nom)] = nom
        except OSError:
            pass  # nœud arrêté


profil = ExecutionProfile(
    load_balancing_policy=RoundRobinPolicy(),
    consistency_level=ConsistencyLevel.QUORUM,
    request_timeout=5,
)
cluster = Cluster(NOEUDS, execution_profiles={EXEC_PROFILE_DEFAULT: profil})
session = cluster.connect("demo")
print("Connecté. Ctrl+C pour quitter.")

try:
    while True:
        actualiser_noms()
        try:
            res = session.execute("SELECT * FROM mesures WHERE capteur_id = 'C1'")
            hote = res.response_future.coordinator_host
            ip = str(getattr(hote, "address", hote)).split(":")[0]
            print(f"OK - coordinateur : {noms.get(ip, ip)} - {len(list(res))} lignes")
        except Exception as e:
            print(f"Échec : {type(e).__name__}")
        time.sleep(2)
except KeyboardInterrupt:
    pass
finally:
    cluster.shutdown()
