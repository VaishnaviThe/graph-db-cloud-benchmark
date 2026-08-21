import csv
import os
import statistics
import time

from neo4j import GraphDatabase

from benchmark.config import DATABASES


ITERATIONS = 100
WARMUP = 10

OUTPUT_FILE = "results/raw/neo4j_aggregation.csv"


def get_driver():

    config = DATABASES["neo4j"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )


def benchmark(driver, query, workload):

    print(f"Warming up {workload}...")

    for _ in range(WARMUP):

        with driver.session() as session:
            session.run(query).consume()

    print(
        f"Running {ITERATIONS} measured "
        f"{workload} queries..."
    )

    latencies = []
    result_value = None

    for _ in range(ITERATIONS):

        start = time.perf_counter()

        with driver.session() as session:

            result = session.run(query)

            record = result.single()

            if record:
                result_value = record["count"]

        end = time.perf_counter()

        latencies.append(
            (end - start) * 1000
        )

    latencies.sort()

    p50 = statistics.median(latencies)

    p95 = latencies[
        int(len(latencies) * 0.95) - 1
    ]

    return {
        "database": "Neo4j",
        "workload": workload,
        "iterations": ITERATIONS,
        "result": result_value,
        "p50_ms": p50,
        "p95_ms": p95,
        "min_ms": min(latencies),
        "mean_ms": statistics.mean(latencies),
        "max_ms": max(latencies),
    }


def main():

    print("=" * 60)
    print("Neo4j Aggregation Benchmark")
    print("=" * 60)

    driver = get_driver()

    try:

        queries = [
            (
                "user_count",
                """
                MATCH (u:User)
                RETURN count(u) AS count
                """
            ),
            (
                "relationship_count",
                """
                MATCH ()-[r:VOTED_FOR]->()
                RETURN count(r) AS count
                """
            ),
        ]

        results = []

        for workload, query in queries:

            result = benchmark(
                driver,
                query,
                workload,
            )

            results.append(result)

            print(
                f"\n{workload} results:"
            )

            print(
                f"result: {result['result']}"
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
