import time

from benchmark.databases.cognodb import CognoDBClient
from benchmark.workloads.traversal import TRAVERSAL_QUERIES


def main():
    client = CognoDBClient()

    try:
        with client.driver.session() as session:

            record = session.run(
                """
                MATCH (u:User)
                RETURN u.id AS id
                LIMIT 1
                """
            ).single()

            start_id = record["id"]

            print(f"Testing 3-hop traversal from node: {start_id}")

            start = time.perf_counter()

            result = session.run(
                TRAVERSAL_QUERIES[3],
                start_id=start_id,
            )

            records = list(result)

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            print(
                f"Returned records: {len(records)}"
            )

            print(
                f"Latency: {elapsed:.3f} ms"
            )

    finally:
        client.close()


if __name__ == "__main__":
    main()
