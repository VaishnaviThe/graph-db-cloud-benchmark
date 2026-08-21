import random
import time
from concurrent.futures import ThreadPoolExecutor


READ_QUERY = """
    MATCH (u:User)
    RETURN u.id AS id
    LIMIT 1
"""


WRITE_QUERY = """
    MATCH (source:User {id: $source_id})
    MATCH (target:User {id: $target_id})
    MERGE (source)-[:BENCHMARK_WRITE]->(target)
"""


CLEANUP_QUERY = """
    MATCH ()-[r:BENCHMARK_WRITE]->()
    DELETE r
"""


def get_user_ids(driver):

    with driver.session() as session:

        result = session.run(
            """
            MATCH (u:User)
            RETURN u.id AS id
            """
        )

        return [
            record["id"]
            for record in result
        ]


def read_operation(driver):

    start = time.perf_counter()

    try:

        with driver.session() as session:

            result = session.run(
                READ_QUERY
            )

            result.consume()

        return True, (
            time.perf_counter()
            - start
        )

    except Exception:

        return False, (
            time.perf_counter()
            - start
        )


def write_operation(
    driver,
    source_id,
    target_id,
):

    start = time.perf_counter()

    try:

        with driver.session() as session:

            session.run(
                WRITE_QUERY,
                source_id=source_id,
                target_id=target_id,
            ).consume()

        return True, (
            time.perf_counter()
            - start
        )

    except Exception:

        return False, (
            time.perf_counter()
            - start
        )


def worker(
    driver,
    user_ids,
    end_time,
    read_ratio,
):

    total = 0
    successful = 0
    failed = 0
    reads = 0
    writes = 0

    while time.perf_counter() < end_time:

        if random.random() < read_ratio:

            success, _ = read_operation(
                driver
            )

            reads += 1

        else:

            source_id = random.choice(
                user_ids
            )

            target_id = random.choice(
                user_ids
            )

            success, _ = write_operation(
                driver,
                source_id,
                target_id,
            )

            writes += 1

        total += 1

        if success:
            successful += 1
        else:
            failed += 1

    return {
        "total": total,
        "successful": successful,
        "failed": failed,
        "reads": reads,
        "writes": writes,
    }


def cleanup(driver):

    with driver.session() as session:

        session.run(
            CLEANUP_QUERY
        ).consume()


def run_mixed_workload(
    driver,
    concurrency=10,
    duration_seconds=30,
    read_ratio=0.8,
):

    user_ids = get_user_ids(driver)

    end_time = (
        time.perf_counter()
        + duration_seconds
    )

    print(
        f"\nStarting mixed workload:"
    )

    print(
        f"Concurrency: {concurrency}"
    )

    print(
        f"Duration: {duration_seconds}s"
    )

    print(
        f"Read ratio: "
        f"{read_ratio * 100:.0f}%"
    )

    print(
        f"Write ratio: "
        f"{(1 - read_ratio) * 100:.0f}%"
    )

    start = time.perf_counter()

    with ThreadPoolExecutor(
        max_workers=concurrency
    ) as executor:

        futures = [
            executor.submit(
                worker,
                driver,
                user_ids,
                end_time,
                read_ratio,
            )
            for _ in range(concurrency)
        ]

        results = [
            future.result()
            for future in futures
        ]

    elapsed = (
        time.perf_counter()
        - start
    )

    totals = {
        "total": sum(
            r["total"]
            for r in results
        ),
        "successful": sum(
            r["successful"]
            for r in results
        ),
        "failed": sum(
            r["failed"]
            for r in results
        ),
        "reads": sum(
            r["reads"]
            for r in results
        ),
        "writes": sum(
            r["writes"]
            for r in results
        ),
    }

    cleanup(driver)

    totals["elapsed_seconds"] = elapsed

    totals["qps"] = (
        totals["total"]
        / elapsed
    )

    totals["successful_qps"] = (
        totals["successful"]
        / elapsed
    )

    totals["read_qps"] = (
        totals["reads"]
        / elapsed
    )

    totals["write_qps"] = (
        totals["writes"]
        / elapsed
    )

    totals["error_rate"] = (
        totals["failed"]
        / totals["total"]
        if totals["total"]
        else 0
    )

    return totals
