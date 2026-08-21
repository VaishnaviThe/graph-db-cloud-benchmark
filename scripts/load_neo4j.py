import csv
import time

from neo4j import GraphDatabase

from benchmark.config import DATABASES


NODES_FILE = "data/processed/nodes.csv"
RELATIONSHIPS_FILE = "data/processed/relationships.csv"

BATCH_SIZE = 500


class Neo4jLoader:

    def __init__(self):
        config = DATABASES["neo4j"]

        self.driver = GraphDatabase.driver(
            config["uri"],
            auth=(
                config["username"],
                config["password"],
            ),
        )

    def close(self):
        self.driver.close()

    def create_index(self):
        with self.driver.session() as session:
            session.run(
                "CREATE INDEX user_id_index IF NOT EXISTS "
                "FOR (u:User) ON (u.id)"
            ).consume()

    def load_nodes(self):

        with open(NODES_FILE, newline="") as file:
            reader = csv.DictReader(file)
            nodes = list(reader)

        start = time.perf_counter()

        with self.driver.session() as session:

            for i in range(0, len(nodes), BATCH_SIZE):

                batch = nodes[i:i + BATCH_SIZE]

                session.run(
                    """
                    UNWIND $nodes AS node
                    MERGE (u:User {id: toInteger(node.id)})
                    """,
                    nodes=batch,
                ).consume()

        elapsed = time.perf_counter() - start

        return len(nodes), elapsed

    def load_relationships(self):

        with open(RELATIONSHIPS_FILE, newline="") as file:
            reader = csv.DictReader(file)
            relationships = list(reader)

        start = time.perf_counter()

        with self.driver.session() as session:

            for i in range(
                0,
                len(relationships),
                BATCH_SIZE,
            ):

                batch = relationships[i:i + BATCH_SIZE]

                session.run(
                    """
                    UNWIND $relationships AS rel

                    MATCH (source:User {
                        id: toInteger(rel.source)
                    })

                    MATCH (target:User {
                        id: toInteger(rel.target)
                    })

                    MERGE (source)-[:VOTED_FOR]->(target)
                    """,
                    relationships=batch,
                ).consume()

        elapsed = time.perf_counter() - start

        return len(relationships), elapsed

    def verify(self):

        with self.driver.session() as session:

            node_count = session.run(
                "MATCH (u:User) RETURN count(u) AS count"
            ).single()["count"]

            relationship_count = session.run(
                """
                MATCH ()-[r:VOTED_FOR]->()
                RETURN count(r) AS count
                """
            ).single()["count"]

        return node_count, relationship_count


def main():

    print("=" * 60)
    print("Neo4j Benchmark Dataset Loader")
    print("=" * 60)

    loader = Neo4jLoader()

    try:

        print("\nConnected to Neo4j.")

        print("Creating User.id index...")
        loader.create_index()
        print("Index creation completed.")

        print("\nLoading nodes...")

        node_count, node_time = loader.load_nodes()

        print(f"Nodes loaded: {node_count:,}")
        print(f"Node load time: {node_time:.3f} seconds")

        print(
            f"Node throughput: "
            f"{node_count / node_time:,.2f} nodes/sec"
        )

        print("\nLoading relationships...")

        relationship_count, relationship_time = (
            loader.load_relationships()
        )

        print(
            f"Relationships loaded: "
            f"{relationship_count:,}"
        )

        print(
            f"Relationship load time: "
            f"{relationship_time:.3f} seconds"
        )

        print(
            f"Relationship throughput: "
            f"{relationship_count / relationship_time:,.2f} "
            f"relationships/sec"
        )

        print("\nVerifying database counts...")

        db_nodes, db_relationships = loader.verify()

        print(f"Database nodes: {db_nodes:,}")
        print(
            f"Database relationships: "
            f"{db_relationships:,}"
        )

        print("\n" + "=" * 60)

        if (
            db_nodes == node_count
            and db_relationships == relationship_count
        ):
            print(
                "✅ Dataset loaded and verified successfully"
            )
        else:
            print("❌ Dataset verification failed")

        print("=" * 60)

    finally:
        loader.close()


if __name__ == "__main__":
    main()
