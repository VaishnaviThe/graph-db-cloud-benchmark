import time


def measure_query(session, query, parameters=None):
    """
    Execute a query and return its latency in milliseconds.
    """

    start = time.perf_counter()

    result = session.run(
        query,
        parameters or {}
    )

    result.consume()

    end = time.perf_counter()

    latency_ms = (end - start) * 1000

    return latency_ms

