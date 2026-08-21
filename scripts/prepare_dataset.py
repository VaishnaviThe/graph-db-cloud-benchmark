import gzip
import csv
from pathlib import Path


RAW_FILE = Path("data/raw/wiki-Vote.txt.gz")
PROCESSED_DIR = Path("data/processed")

NODES_FILE = PROCESSED_DIR / "nodes.csv"
RELATIONSHIPS_FILE = PROCESSED_DIR / "relationships.csv"


def prepare_dataset():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    nodes = set()
    relationships = []

    with gzip.open(RAW_FILE, "rt", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            # Ignore comments and empty lines
            if not line or line.startswith("#"):
                continue

            source, target = line.split()

            source = int(source)
            target = int(target)

            nodes.add(source)
            nodes.add(target)

            relationships.append((source, target))

    print(f"Nodes found: {len(nodes):,}")
    print(f"Relationships found: {len(relationships):,}")

    with open(NODES_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow(["id"])

        for node_id in sorted(nodes):
            writer.writerow([node_id])

    with open(RELATIONSHIPS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow(["source", "target"])

        for source, target in relationships:
            writer.writerow([source, target])

    print(f"Created: {NODES_FILE}")
    print(f"Created: {RELATIONSHIPS_FILE}")


if __name__ == "__main__":
    prepare_dataset()
