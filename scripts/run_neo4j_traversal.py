import csv
import os
import random
import time
import statistics

from neo4j import GraphDatabase

from benchmark.config import DATABASES


ITERATIONS = 100
WARMUP = 10
OUTPUT_FILE = "results/raw/neo4j_traversal.csv"


def get_driver():
    config = DATABASES["neo4j"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )


def get_start_nodes(driver):

    with driver.session() as session:

        result = session.run(
            "MATCH (u:User) RETURN u.id AS id"
        )

        nodes = [record["id"] for record in result]

    return nodes


def execute_query(driver, query, node_id):

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(
            query,
            node_id=node_id,
        )

        # Consume the complete result so we measure
        # actual query completion time.
        result.consume()

    end = time.perf_counter()

    return (end - start) * 1000


def benchmark(driver, query, node_ids, hop):

    # Warm-up
    print(f"Warming up {hop}-hop traversal...")

    for i in range(WARMUP):

        node_id = random.choice(node_ids)

        execute_query(
            driver,
            query,
            node_id,
        )

    print(
        f"Running {ITERATIONS} measured "
        f"{hop}-hop queries..."
    )

    latencies = []

    for i in range(ITERATIONS):

        node_id = random.choice(node_ids)

        latency = execute_query(
            driver,
            query,
            node_id,
        )

        latencies.append(latency)

    latencies.sort()

    p50 = statistics.median(latencies)

    p95_index = int(
        len(latencies) * 0.95
    ) - 1

    p95 = latencies[p95_index]

    return {
        "database": "Neo4j",
        "workload": f"{hop}-hop",
        "iterations": ITERATIONS,
        "p50_ms": p50,
        "p95_ms": p95,
        "min_ms": min(latencies),
        "mean_ms": statistics.mean(latencies),
        "max_ms": max(latencies),
    }


def main():

    print("=" * 60)
    print("Neo4j Traversal Benchmark")
    print("=" * 60)

    driver = get_driver()

    try:

        node_ids = get_start_nodes(driver)

        print(
            f"Loaded {len(node_ids):,} start nodes."
        )

        queries = {
            1: """
                MATCH (start:User {id: $node_id})
                      -[:VOTED_FOR]->(target)
                RETURN target
                LIMIT 100
            """,

            2: """
                MATCH (start:User {id: $node_id})
                      -[:VOTED_FOR]->()
                      -[:VOTED_FOR]->(target)
                RETURN target
                LIMIT 100
            """,

            3: """
                MATCH (start:User {id: $node_id})
                      -[:VOTED_FOR]->()
                      -[:VOTED_FOR]->()
                      -[:VOTED_FOR]->(target)
                RETURN target
                LIMIT 100
            """,
        }

        results = []

        for hop in [1, 2, 3]:

            result = benchmark(
                driver,
                queries[hop],
                node_ids,
                hop,
            )

            results.append(result)

            print(f"\n{hop}-hop results:")
            print(
                f"p50: {result['p50_ms']:.3f} ms"
            )
            print(
                f"p95: {result['p95_ms']:.3f} ms"
            )
            print(
                f"mean: {result['mean_ms']:.3f} ms"
            )

        os.makedirs(
            os.path.dirname(OUTPUT_FILE),
            exist_ok=True,
        )

        with open(
            OUTPUT_FILE,
            "w",
            newline="",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys(),
            )

            writer.writeheader()
            writer.writerows(results)

        print(
            f"\nResults saved to: {OUTPUT_FILE}"
        )

        print("\nBenchmark completed.")

    finally:

        driver.close()


if __name__ == "__main__":
    main()
