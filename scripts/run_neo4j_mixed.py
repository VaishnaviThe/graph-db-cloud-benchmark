import csv
import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from neo4j import GraphDatabase

from benchmark.config import DATABASES


DURATION_SECONDS = 30
READ_RATIO = 0.8
WRITE_RATIO = 0.2

CONCURRENCIES = [1, 10, 40]

OUTPUT_FILE = "results/raw/neo4j_mixed.csv"


def get_driver():

    config = DATABASES["neo4j"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
        max_connection_pool_size=100,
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


def worker(driver, node_ids, stop_event):

    total = 0
    successful = 0
    failed = 0
    reads = 0
    writes = 0

    while not stop_event.is_set():

        node_id = random.choice(node_ids)

        is_read = random.random() < READ_RATIO

        try:

            with driver.session() as session:

                if is_read:

                    session.run(
                        """
                        MATCH (u:User {id: $node_id})
                        RETURN u
                        """,
                        node_id=node_id,
                    ).consume()

                    reads += 1

                else:

                    # Lightweight write workload.
                    # We create a temporary relationship
                    # and remove it immediately so the
                    # benchmark does not continuously grow
                    # the dataset.
                    target_id = random.choice(node_ids)

                    session.run(
                        """
                        MATCH (a:User {id: $source_id})
                        MATCH (b:User {id: $target_id})

                        MERGE (a)-[r:BENCHMARK_WRITE]->(b)

                        WITH r
                        DELETE r
                        """,
                        source_id=node_id,
                        target_id=target_id,
                    ).consume()

                    writes += 1

            successful += 1

        except Exception:
            failed += 1

        total += 1

    return {
        "total": total,
        "successful": successful,
        "failed": failed,
        "reads": reads,
        "writes": writes,
    }


def run_concurrency(driver, node_ids, concurrency):

    print(
        f"\nRunning concurrency={concurrency}"
    )

    stop_event = threading.Event()

    start = time.perf_counter()

    results = []

    with ThreadPoolExecutor(
        max_workers=concurrency
    ) as executor:

        futures = [
            executor.submit(
                worker,
                driver,
                node_ids,
                stop_event,
            )
            for _ in range(concurrency)
        ]

        time.sleep(DURATION_SECONDS)

        stop_event.set()

        for future in as_completed(futures):

            results.append(
                future.result()
            )

    elapsed = time.perf_counter() - start

    total = sum(
        r["total"]
        for r in results
    )

    successful = sum(
        r["successful"]
        for r in results
    )

    failed = sum(
        r["failed"]
        for r in results
    )

    reads = sum(
        r["reads"]
        for r in results
    )

    writes = sum(
        r["writes"]
        for r in results
    )

    qps = total / elapsed

    successful_qps = successful / elapsed

    read_qps = reads / elapsed

    write_qps = writes / elapsed

    error_rate = (
        failed / total
        if total
        else 0
    )

    result = {
        "total": total,
        "successful": successful,
        "failed": failed,
        "reads": reads,
        "writes": writes,
        "elapsed_seconds": elapsed,
        "qps": qps,
        "successful_qps": successful_qps,
        "read_qps": read_qps,
        "write_qps": write_qps,
        "error_rate": error_rate,
        "database": "Neo4j",
        "concurrency": concurrency,
        "read_ratio": READ_RATIO,
        "write_ratio": WRITE_RATIO,
    }

    print(
        f"Total operations: {total}"
    )

    print(
        f"Successful: {successful}"
    )

    print(
        f"Failed: {failed}"
    )

    print(
        f"QPS: {qps:.2f}"
    )

    print(
        f"Read QPS: {read_qps:.2f}"
    )

    print(
        f"Write QPS: {write_qps:.2f}"
    )

    print(
        f"Error rate: {error_rate:.2%}"
    )

    return result


def main():

    print("=" * 60)
    print("Neo4j Mixed Read/Write Benchmark")
    print("=" * 60)

    driver = get_driver()

    try:

        node_ids = get_node_ids(driver)

        print(
            f"Loaded {len(node_ids):,} nodes."
        )

        results = []

        for concurrency in CONCURRENCIES:

            result = run_concurrency(
                driver,
                node_ids,
                concurrency,
            )

            results.append(result)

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
