from neo4j import GraphDatabase

from benchmark.config import DATABASES


class CognoDBClient:

    def __init__(self):
        config = DATABASES["cognodb"]

        self.driver = GraphDatabase.driver(
            config["uri"],
            auth=(
                config["username"],
                config["password"],
            ),
        )

    def verify_connection(self):
        with self.driver.session() as session:
            result = session.run("RETURN 1 AS value")
            record = result.single()

            return record["value"] == 1

    def close(self):
        self.driver.close()
