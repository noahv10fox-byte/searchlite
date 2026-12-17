"""Persistence helpers for Searchlite indexes."""

from __future__ import annotations

import json
from pathlib import Path

from .index import InvertedIndex


def save_index(index: InvertedIndex, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    index.save(path)


def load_index(path: str) -> InvertedIndex:
    return InvertedIndex.load(path)


def index_from_jsonl(path: str) -> InvertedIndex:
    index = InvertedIndex()
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            doc_id = str(obj.get("id") or obj.get("doc_id") or len(index.documents))
            text = obj.get("text") or obj.get("content") or obj.get("body") or ""
            metadata = {k: v for k, v in obj.items() if k not in {"id", "doc_id", "text", "content", "body"}}
            index.add_document(doc_id, text, metadata)
    return index