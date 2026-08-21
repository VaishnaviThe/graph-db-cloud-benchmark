import os

from dotenv import load_dotenv


load_dotenv()


DATABASES = {
    "cognodb": {
        "uri": os.getenv("COGNODB_URI"),
        "username": os.getenv("COGNODB_USER", "cognodb"),
        "password": os.getenv("COGNODB_PASSWORD"),
    },
    "neo4j": {
        "uri": os.getenv("NEO4J_URI"),
        "username": os.getenv("NEO4J_USER"),
        "password": os.getenv("NEO4J_PASSWORD"),
    },
    "memgraph": {
        "uri": os.getenv("MEMGRAPH_URI"),
        "username": os.getenv("MEMGRAPH_USER"),
        "password": os.getenv("MEMGRAPH_PASSWORD"),
    },
}