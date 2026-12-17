"""Inverted index and BM25 ranking for Searchlite."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable

from .tokenizer import tokenize, tokenize_with_positions


@dataclass
class Posting:
    doc_id: str
    tf: int
    positions: list[int] = field(default_factory=list)


@dataclass
class Document:
    doc_id: str
    text: str
    metadata: dict = field(default_factory=dict)
    length: int = 0


class InvertedIndex:
    def __init__(self, *, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.documents: dict[str, Document] = {}
        self.postings: dict[str, list[Posting]] = defaultdict(list)
        self.doc_lengths: dict[str, int] = {}
        self._avgdl: float = 0.0
        self._dirty_avg = True

    def add_document(self, doc_id: str, text: str, metadata: dict | None = None) -> None:
        if doc_id in self.documents:
            self.remove_document(doc_id)
        tokens = tokenize(text)
        positions = tokenize_with_positions(text)
        pos_by_token: dict[str, list[int]] = defaultdict(list)
        for token, pos in positions:
            pos_by_token[token].append(pos)
        tf_counts: dict[str, int] = defaultdict(int)
        for token in tokens:
            tf_counts[token] += 1
        doc = Document(doc_id=doc_id, text=text, metadata=metadata or {}, length=len(tokens))
        self.documents[doc_id] = doc
        self.doc_lengths[doc_id] = len(tokens)
        for token, tf in tf_counts.items():
            self.postings[token].append(Posting(doc_id=doc_id, tf=tf, positions=pos_by_token[token]))
        self._dirty_avg = True

    def remove_document(self, doc_id: str) -> bool:
        if doc_id not in self.documents:
            return False
        del self.documents[doc_id]
        self.doc_lengths.pop(doc_id, None)
        for token in list(self.postings):
            self.postings[token] = [p for p in self.postings[token] if p.doc_id != doc_id]
            if not self.postings[token]:
                del self.postings[token]
        self._dirty_avg = True
        return True

    def document_count(self) -> int:
        return len(self.documents)

    def avgdl(self) -> float:
        if self._dirty_avg:
            if self.documents:
                self._avgdl = sum(self.doc_lengths.values()) / len(self.documents)
            else:
                self._avgdl = 0.0
            self._dirty_avg = False
        return self._avgdl

    def idf(self, term: str) -> float:
        n = len(self.documents)
        df = len(self.postings.get(term, []))
        if df == 0:
            return 0.0
        return math.log(1.0 + (n - df + 0.5) / (df + 0.5))

    def search(self, query: str, *, limit: int = 10) -> list[tuple[str, float]]:
        terms = tokenize(query)
        if not terms:
            return []
        scores: dict[str, float] = defaultdict(float)
        avgdl = self.avgdl() or 1.0
        for term in terms:
            idf = self.idf(term)
            for posting in self.postings.get(term, []):
                doc_len = self.doc_lengths.get(posting.doc_id, 0) or 1
                tf = posting.tf
                denom = tf + self.k1 * (1 - self.b + self.b * (doc_len / avgdl))
                score = idf * (tf * (self.k1 + 1)) / denom
                scores[posting.doc_id] += score
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        return ranked[:limit]

    def to_dict(self) -> dict:
        return {
            "k1": self.k1,
            "b": self.b,
            "documents": {
                did: {"text": d.text, "metadata": d.metadata, "length": d.length}
                for did, d in self.documents.items()
            },
            "postings": {
                term: [{"doc_id": p.doc_id, "tf": p.tf, "positions": p.positions} for p in ps]
                for term, ps in self.postings.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict) -> "InvertedIndex":
        idx = cls(k1=data.get("k1", 1.5), b=data.get("b", 0.75))
        for did, info in data.get("documents", {}).items():
            doc = Document(doc_id=did, text=info.get("text", ""), metadata=info.get("metadata", {}), length=info.get("length", 0))
            idx.documents[did] = doc
            idx.doc_lengths[did] = doc.length
        for term, ps in data.get("postings", {}).items():
            idx.postings[term] = [Posting(doc_id=p["doc_id"], tf=p["tf"], positions=p.get("positions", [])) for p in ps]
        idx._dirty_avg = True
        return idx

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str) -> "InvertedIndex":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))