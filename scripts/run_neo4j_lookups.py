import csv
import os
import random
import statistics
import time

from neo4j import GraphDatabase

from benchmark.config import DATABASES


ITERATIONS = 100
WARMUP = 10

OUTPUT_FILE = "results/raw/neo4j_lookups.csv"


def get_driver():

    config = DATABASES["neo4j"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )


def get_node_ids(driver):

    with driver.session() as session:

        result = session.run(
            "MATCH (u:User) RETURN u.id AS id"
        )

        return [
            record["id"]
            for record in result
        ]


def execute(driver, query, node_id):

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(
            query,
            node_id=node_id,
        )

        result.consume()

    end = time.perf_counter()

    return (end - start) * 1000


def benchmark(
    driver,
    query,
    node_ids,
    workload,
):

    print(
        f"Warming up {workload}..."
    )

    for _ in range(WARMUP):

        node_id = random.choice(
            node_ids
        )

        execute(
            driver,
            query,
            node_id,
        )

    print(
        f"Running {ITERATIONS} "
        f"measured {workload} queries..."
    )

    latencies = []

    for _ in range(ITERATIONS):

        node_id = random.choice(
            node_ids
        )

        latency = execute(
            driver,
            query,
            node_id,
        )

        latencies.append(latency)

    latencies.sort()

    p50 = statistics.median(latencies)

    p95 = latencies[
        int(len(latencies) * 0.95) - 1
    ]

    return {
        "database": "Neo4j",
        "workload": workload,
        "iterations": ITERATIONS,
        "p50_ms": p50,
        "p95_ms": p95,
        "min_ms": min(latencies),
        "mean_ms": statistics.mean(latencies),
        "max_ms": max(latencies),
        "indexed_property": "User.id",
    }


def main():

    print("=" * 60)
    print("Neo4j Lookup Benchmark")
    print("=" * 60)

    driver = get_driver()

    try:

        node_ids = get_node_ids(driver)

        print(
            f"Loaded {len(node_ids):,} lookup IDs."
        )

        point_query = """
            MATCH (u:User {id: $node_id})
            RETURN u
        """

        filtered_query = """
            MATCH (u:User)
            WHERE u.id = $node_id
            RETURN u
        """

        results = []

        for workload, query in [
            ("point_lookup", point_query),
            ("filtered_lookup", filtered_query),
        ]:

            result = benchmark(
                driver,
                query,
                node_ids,
                workload,
            )

            results.append(result)

            print(
                f"\n{workload} results:"
            )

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
