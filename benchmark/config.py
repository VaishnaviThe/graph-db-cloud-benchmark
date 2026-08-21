import os

from dotenv import load_dotenv


load_dotenv()


DATABASES = {
    "cognodb": {
        "uri": os.getenv("COGNODB_URI"),
        "username": "cognodb",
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

    "falkordb": {
        "host": os.getenv("FALKORDB_HOST"),
        "port": os.getenv("FALKORDB_PORT"),
        "username": os.getenv("FALKORDB_USER"),
        "password": os.getenv("FALKORDB_PASSWORD"),
    },

    "neptune": {
        "endpoint": os.getenv("NEPTUNE_ENDPOINT"),
        "port": os.getenv("NEPTUNE_PORT", "8182"),
    },
}