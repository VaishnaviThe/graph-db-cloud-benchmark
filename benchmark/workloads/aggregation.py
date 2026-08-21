import time


AGGREGATION_QUERIES = {
    "user_count": """
        MATCH (u:User)
        RETURN count(u) AS count
    """,

    "relationship_count": """
        MATCH ()-[r:VOTED_FOR]->()
        RETURN count(r) AS count
    """,
}


def execute_aggregation(
    driver,
    query,
):

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(query)

        record = result.single()

        value = record["count"]

    end = time.perf_counter()

    latency_ms = (
        end - start
    ) * 1000

    return latency_ms, value


def percentile(
    values,
    percentile_value,
):

    values = sorted(values)

    if not values:
        return None

    index = (
        len(values) - 1
    ) * (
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
            values[upper]
            - values[lower]
        ) * fraction
    )


def benchmark_aggregation(
    driver,
    workload,
    iterations=100,
    warmup_iterations=20,
):

    query = AGGREGATION_QUERIES[
        workload
    ]

    print(
        f"\nWarming up {workload}..."
    )

    for _ in range(
        warmup_iterations
    ):

        execute_aggregation(
            driver,
            query,
        )

    print(
        f"Running {iterations} measured "
        f"{workload} queries..."
    )

    latencies = []

    result_value = None

    for _ in range(iterations):

        latency, value = (
            execute_aggregation(
                driver,
                query,
            )
        )

        latencies.append(latency)

        result_value = value

    return {
        "database": "CognoDB",
        "workload": workload,
        "iterations": len(latencies),
        "result": result_value,
        "p50_ms": percentile(
            latencies,
            50,
        ),
        "p95_ms": percentile(
            latencies,
            95,
        ),
        "min_ms": min(latencies),
        "mean_ms": (
            sum(latencies)
            / len(latencies)
        ),
        "max_ms": max(latencies),
    }
