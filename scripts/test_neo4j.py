from neo4j import GraphDatabase

from benchmark.config import DATABASES


def main():

    config = DATABASES["neo4j"]

    driver = GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )

    try:

        with driver.session() as session:

            result = session.run(
                "RETURN 1 AS value"
            )

            value = result.single()["value"]

            print(
                f"Neo4j connection successful: {value == 1}"
            )

    finally:

        driver.close()


if __name__ == "__main__":
    main()
