"""Command line interface for Searchlite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .index import InvertedIndex
from .query import execute
from .storage import index_from_jsonl, load_index, save_index
from .tokenizer import tokenize


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="searchlite", description="Searchlite search engine")
    sub = parser.add_subparsers(dest="command", required=True)

    idx = sub.add_parser("index", help="Build an index from a JSONL file")
    idx.add_argument("input", help="JSONL file with documents")
    idx.add_argument("-o", "--output", default="index.json", help="Output index path")

    sch = sub.add_parser("search", help="Search an index")
    sch.add_argument("index", help="Index JSON path")
    sch.add_argument("query", nargs="+", help="Query terms")
    sch.add_argument("-k", "--limit", type=int, default=10)
    sch.add_argument("--json", action="store_true", help="Emit JSON")

    tok = sub.add_parser("tokenize", help="Tokenize text")
    tok.add_argument("text", nargs="+")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "index":
        index = index_from_jsonl(args.input)
        save_index(index, args.output)
        print(f"Indexed {index.document_count()} documents -> {args.output}")
        return 0
    if args.command == "search":
        index = load_index(args.index)
        query = " ".join(args.query)
        results = execute(index, query, limit=args.limit)
        if args.json:
            print(json.dumps([{"doc_id": d, "score": round(s, 4)} for d, s in results], indent=2))
        else:
            for doc_id, score in results:
                print(f"{doc_id}\t{score:.4f}")
        return 0
    if args.command == "tokenize":
        print(" ".join(tokenize(" ".join(args.text))))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())