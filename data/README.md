# Dataset

This benchmark uses the Wiki-Vote dataset from the Stanford Network Analysis Project (SNAP).

Source:

https://snap.stanford.edu/data/wiki-Vote.html

Dataset characteristics:

- Nodes: 7,115
- Directed relationships: 103,689
- Graph type: Directed
- Node label used in benchmark: `User`
- Relationship type used in benchmark: `VOTED_FOR`

The dataset is downloaded automatically by:

```bash
wget https://snap.stanford.edu/data/wiki-Vote.txt.gz -O data/raw/wiki-Vote.txt.gz
