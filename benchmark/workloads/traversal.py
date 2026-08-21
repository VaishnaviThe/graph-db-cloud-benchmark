import random
import time


TRAVERSAL_QUERIES = {
    1: """
        MATCH (start:User {id: $start_id})
              -[:VOTED_FOR]->(a)
        RETURN DISTINCT a.id AS id
        LIMIT 100
    """,

    2: """
        MATCH (start:User {id: $start_id})
              -[:VOTED_FOR]->(a)
              -[:VOTED_FOR]->(b)
        RETURN DISTINCT b.id AS id
        LIMIT 100
    """,

    3: """
        MATCH (start:User {id: $start_id})
              -[:VOTED_FOR]->(a)
              -[:VOTED_FOR]->(b)
              -[:VOTED_FOR]->(c)
        RETURN DISTINCT c.id AS id
        LIMIT 100
    """,
}


def get_random_start_nodes(driver, count=100):
    """
    Select random User IDs from the benchmark database.
    """

    with driver.session() as session:

        result = session.run(
            """
            MATCH (u:User)
            RETURN u.id AS id
            """
        )

        ids = [record["id"] for record in result]

    if len(ids) < count:
        return ids

    return random.sample(ids, count)


def execute_query(driver, query, start_id):
    """
    Execute one traversal and measure latency in milliseconds.
    """

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(
            query,
            start_id=start_id,
        )

        # Consume the complete result.
        result.consume()

    end = time.perf_counter()

    return (end - start) * 1000


def warm_up(driver, query, start_ids):
    """
    Warm up the database before measurements.
    """

    for start_id in start_ids:

        execute_query(
            driver,
            query,
            start_id,
        )


def percentile(values, percentile_value):

    values = sorted(values)

    if not values:
        return None

    index = (len(values) - 1) * (
        percentile_value / 100
    )

    lower = int(index)
    upper = min(
        lower + 1,
        len(values) - 1,
    )

    if lower == upper:
        return values[lower]

    fraction = index - lower

    return (
        values[lower]
        + (
            values[upper] - values[lower]
        ) * fraction
    )


def benchmark_traversal(
    driver,
    depth,
    iterations=100,
    warmup_iterations=20,
):
    """
    Benchmark one traversal depth.
    """

    query = TRAVERSAL_QUERIES[depth]

    total_required = (
        iterations + warmup_iterations
    )

    start_ids = get_random_start_nodes(
        driver,
        total_required,
    )

    warmup_ids = start_ids[
        :warmup_iterations
    ]

    measurement_ids = start_ids[
        warmup_iterations:
        warmup_iterations + iterations
    ]

    print(
        f"\nWarming up {depth}-hop traversal..."
    )

    warm_up(
        driver,
        query,
        warmup_ids,
    )

    print(
        f"Running {iterations} measured "
        f"{depth}-hop queries..."
    )

    latencies = []

    for start_id in measurement_ids:

        latency = execute_query(
            driver,
            query,
            start_id,
        )

        latencies.append(latency)

    return {
        "database": "CognoDB",
        "workload": f"{depth}-hop",
        "iterations": len(latencies),
        "p50_ms": percentile(
            latencies,
            50,
        ),
        "p95_ms": percentile(
            latencies,
            95,
        ),
        "min_ms": min(latencies),
        "mean_ms": sum(latencies)
        / len(latencies),
        "max_ms": max(latencies),
    }
