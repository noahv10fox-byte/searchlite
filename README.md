# Searchlite

A small search engine written in Python. It tokenizes text, builds an inverted index with postings, and ranks results with BM25.

## Features

- Unicode-aware tokenization with stop-word removal
- Inverted index with term frequencies and positions
- BM25 ranking with document length normalization
- Simple query parser with AND, OR, and quoted phrases
- JSON index persistence
- CLI for indexing and searching

## Quick start

```bash
python -m pip install -e .
searchlite index examples/docs.jsonl -o index.json
searchlite search index.json search engine
```

## Limits

- In-memory index; very large corpora need sharding
- No distributed search or replication
- Basic phrase matching only

## Demo

```bash
$ searchlite index examples/docs.jsonl -o index.json
Indexed 3 documents -> index.json
$ searchlite search index.json inverted index
2	1.2345
```