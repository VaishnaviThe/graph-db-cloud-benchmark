import csv
import time
from pathlib import Path

from neo4j import GraphDatabase

from benchmark.config import DATABASES

from benchmark.metrics import save_result

NODES_FILE = Path("data/processed/nodes.csv")
RELATIONSHIPS_FILE = Path("data/processed/relationships.csv")

BATCH_SIZE = 500


def create_driver():
    config = DATABASES["cognodb"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )


def create_indexes(driver):
    print("Creating User.id index...")

    with driver.session() as session:
        session.run(
            """
            CREATE INDEX user_id_index IF NOT EXISTS
            FOR (u:User)
            ON (u.id)
            """
        ).consume()

    print("Index creation request completed.")


def load_nodes(driver):
    total_nodes = 0
    start = time.perf_counter()

    batch = []

    with open(NODES_FILE, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        with driver.session() as session:

            for row in reader:
                batch.append({
                    "id": int(row["id"])
                })

                if len(batch) >= BATCH_SIZE:

                    session.run(
                        """
                        UNWIND $nodes AS node
                        MERGE (u:User {id: node.id})
                        """,
                        nodes=batch,
                    ).consume()

                    total_nodes += len(batch)
                    batch.clear()

            if batch:
                session.run(
                    """
                    UNWIND $nodes AS node
                    MERGE (u:User {id: node.id})
                    """,
                    nodes=batch,
                ).consume()

                total_nodes += len(batch)

    elapsed = time.perf_counter() - start

    return total_nodes, elapsed


def load_relationships(driver):
    total_relationships = 0
    start = time.perf_counter()

    batch = []

    with open(
        RELATIONSHIPS_FILE,
        newline="",
        encoding="utf-8",
    ) as file:

        reader = csv.DictReader(file)

        with driver.session() as session:

            for row in reader:

                batch.append({
                    "source": int(row["source"]),
                    "target": int(row["target"]),
                })

                if len(batch) >= BATCH_SIZE:

                    session.run(
                        """
                        UNWIND $relationships AS rel

                        MATCH (source:User {id: rel.source})
                        MATCH (target:User {id: rel.target})

                        MERGE (source)-[:VOTED_FOR]->(target)
                        """,
                        relationships=batch,
                    ).consume()

                    total_relationships += len(batch)
                    batch.clear()

            if batch:
                session.run(
                    """
                    UNWIND $relationships AS rel

                    MATCH (source:User {id: rel.source})
                    MATCH (target:User {id: rel.target})

                    MERGE (source)-[:VOTED_FOR]->(target)
                    """,
                    relationships=batch,
                ).consume()

                total_relationships += len(batch)

    elapsed = time.perf_counter() - start

    return total_relationships, elapsed


def verify_counts(driver):

    with driver.session() as session:

        node_count = session.run(
            """
            MATCH (u:User)
            RETURN count(u) AS count
            """
        ).single()["count"]

        relationship_count = session.run(
            """
            MATCH (:User)-[r:VOTED_FOR]->(:User)
            RETURN count(r) AS count
            """
        ).single()["count"]

    return node_count, relationship_count


def main():

    print("=" * 60)
    print("CognoDB Benchmark Dataset Loader")
    print("=" * 60)

    driver = create_driver()

    try:

        print("\nConnected to CognoDB.")

        # --------------------------------------------------
        # Index
        # --------------------------------------------------

        create_indexes(driver)

        # --------------------------------------------------
        # Nodes
        # --------------------------------------------------

        print("\nLoading nodes...")

        node_count, node_time = load_nodes(driver)

        node_throughput = (
            node_count / node_time
            if node_time > 0
            else 0
        )

        print(f"Nodes loaded: {node_count:,}")
        print(f"Node load time: {node_time:.3f} seconds")
        print(
            f"Node throughput: "
            f"{node_throughput:,.2f} nodes/sec"
        )

        # --------------------------------------------------
        # Relationships
        # --------------------------------------------------

        print("\nLoading relationships...")

        relationship_count, relationship_time = (
            load_relationships(driver)
        )

        relationship_throughput = (
            relationship_count / relationship_time
            if relationship_time > 0
            else 0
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
            f"{relationship_throughput:,.2f} relationships/sec"
        )
        save_result(
    "cognodb_ingest.csv",
    [
        {
            "database": "CognoDB",
            "nodes": node_count,
            "relationships": relationship_count,
            "node_load_time_sec": round(node_time, 6),
            "nodes_per_sec": round(node_throughput, 2),
            "relationship_load_time_sec": round(
                relationship_time,
                6,
            ),
            "relationships_per_sec": round(
                relationship_throughput,
                2,
            ),
        }
    ],
)
        # --------------------------------------------------
        # Verification
        # --------------------------------------------------

        print("\nVerifying database counts...")

        actual_nodes, actual_relationships = (
            verify_counts(driver)
        )

        print(f"Database nodes: {actual_nodes:,}")
        print(
            f"Database relationships: "
            f"{actual_relationships:,}"
        )

        # --------------------------------------------------
        # Validation
        # --------------------------------------------------

        if actual_nodes != node_count:
            raise RuntimeError(
                "Node count mismatch!"
            )

        if actual_relationships != relationship_count:
            raise RuntimeError(
                "Relationship count mismatch!"
            )

        print("\n" + "=" * 60)
        print("✅ Dataset loaded and verified successfully")
        print("=" * 60)

    finally:

        driver.close()


if __name__ == "__main__":
    main()