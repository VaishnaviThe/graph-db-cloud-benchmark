import random
import time


def get_user_ids(driver, count=100):
    """
    Retrieve a deterministic sample of user IDs.
    """

    with driver.session() as session:

        result = session.run(
            """
            MATCH (u:User)
            RETURN u.id AS id
            ORDER BY u.id
            """
        )

        ids = [
            record["id"]
            for record in result
        ]

    if len(ids) <= count:
        return ids

    random.seed(42)

    return random.sample(ids, count)


def execute_lookup(driver, query, user_id):
    """
    Execute one lookup and measure latency in milliseconds.
    """

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(
            query,
            user_id=user_id,
        )

        result.consume()

    end = time.perf_counter()

    return (end - start) * 1000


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


def benchmark_lookup(
    driver,
    workload,
    iterations=100,
    warmup_iterations=20,
):

    queries = {

        "point_lookup": """
            MATCH (u:User {id: $user_id})
            RETURN u.id AS id
        """,

        "filtered_lookup": """
            MATCH (u:User)
            WHERE u.id = $user_id
            RETURN u.id AS id
        """,
    }

    query = queries[workload]

    required = (
        iterations + warmup_iterations
    )

    user_ids = get_user_ids(
        driver,
        required,
    )

    warmup_ids = user_ids[
        :warmup_iterations
    ]

    measurement_ids = user_ids[
        warmup_iterations:
        warmup_iterations + iterations
    ]

    print(
        f"\nWarming up {workload}..."
    )

    for user_id in warmup_ids:

        execute_lookup(
            driver,
            query,
            user_id,
        )

    print(
        f"Running {iterations} measured "
        f"{workload} queries..."
    )

    latencies = []

    for user_id in measurement_ids:

        latency = execute_lookup(
            driver,
            query,
            user_id,
        )

        latencies.append(latency)

    return {
        "database": "CognoDB",
        "workload": workload,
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
        "indexed_property": "User.id",
    }
