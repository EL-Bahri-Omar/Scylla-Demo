from cassandra import ConsistencyLevel
from cassandra.cluster import Cluster, ExecutionProfile, EXEC_PROFILE_DEFAULT
from cassandra.policies import RoundRobinPolicy
from cassandra.query import SimpleStatement

NODES = ["scylla-node1", "scylla-node2", "scylla-node3"]

profile = ExecutionProfile(load_balancing_policy=RoundRobinPolicy(), request_timeout=10)
cluster = Cluster(NODES, execution_profiles={EXEC_PROFILE_DEFAULT: profile})
session = cluster.connect("demo")
level = ConsistencyLevel.ONE

print("Connected. End commands with ';'. Type exit; to quit.")
buffer = ""
try:
    while True:
        line = input("...> " if buffer else "shell> ").strip()
        if not line or line.startswith("--"):
            continue
        buffer = f"{buffer} {line}".strip()
        if not buffer.endswith(";"):
            continue
        query, buffer = buffer.rstrip(";").strip(), ""
        words = query.upper().split()
        if not words:
            continue
        if words[0] in ("EXIT", "QUIT"):
            break
        if words[0] == "CONSISTENCY":
            if len(words) == 2 and words[1] in ConsistencyLevel.name_to_value:
                level = ConsistencyLevel.name_to_value[words[1]]
            print("Consistency:", ConsistencyLevel.value_to_name[level])
            continue
        try:
            result = session.execute(SimpleStatement(query, consistency_level=level))
            host = result.response_future.coordinator_host
            rows = list(result)
            if result.column_names:
                print(" | ".join(result.column_names))
                for row in rows:
                    print(" | ".join(str(value) for value in row))
                print(f"({len(rows)} rows)")
            print("answered by", host)
        except Exception as error:
            print("Error:", error)
except (KeyboardInterrupt, EOFError):
    print()
finally:
    cluster.shutdown()
