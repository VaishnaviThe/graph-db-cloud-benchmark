from neo4j import GraphDatabase

from benchmark.config import DATABASES
from benchmark.metrics import save_result

from benchmark.workloads.mixed import (
    run_mixed_workload,
)


def create_driver():

    config = DATABASES["cognodb"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )


def main():

    print("=" * 60)
    print("CognoDB Mixed Read/Write Benchmark")
    print("=" * 60)

    driver = create_driver()

    try:

        results = []

        for concurrency in [
            1,
            10,
            40,
        ]:

            result = run_mixed_workload(
                driver,
                concurrency=concurrency,
                duration_seconds=30,
                read_ratio=0.8,
            )

            result["database"] = "CognoDB"
            result["concurrency"] = concurrency
            result["read_ratio"] = 0.8
            result["write_ratio"] = 0.2

            results.append(result)

            print(
                f"\nConcurrency: {concurrency}"
            )

            print(
                f"Total operations: "
                f"{result['total']:,}"
            )

            print(
                f"Successful: "
                f"{result['successful']:,}"
            )

            print(
                f"Failed: "
                f"{result['failed']:,}"
            )

            print(
                f"QPS: "
                f"{result['qps']:.2f}"
            )

            print(
                f"Successful QPS: "
                f"{result['successful_qps']:.2f}"
            )

            print(
                f"Read QPS: "
                f"{result['read_qps']:.2f}"
            )

            print(
                f"Write QPS: "
                f"{result['write_qps']:.2f}"
            )

            print(
                f"Error rate: "
                f"{result['error_rate'] * 100:.2f}%"
            )

        save_result(
            "cognodb_mixed.csv",
            results,
        )

        print(
            "\nMixed workload benchmark completed."
        )

    finally:

        driver.close()


if __name__ == "__main__":
    main()
