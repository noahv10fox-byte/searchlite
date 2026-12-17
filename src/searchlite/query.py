"""Query parsing and execution for Searchlite."""

from __future__ import annotations

import re
from typing import Iterable

from .index import InvertedIndex
from .tokenizer import tokenize


def parse_query(query: str) -> dict:
    """Parse a small query language.

    Supports quoted phrases, ``AND``, ``OR`` and implicit AND.
    """
    tokens = re.findall(r'"[^"]*"|\S+', query)
    clauses: list = []
    current: list[str] = []
    mode = "and"
    for tok in tokens:
        upper = tok.upper()
        if upper == "AND":
            mode = "and"
            continue
        if upper == "OR":
            if current:
                clauses.append(("and", current))
                current = []
            mode = "or"
            continue
        current.append(tok)
    if current:
        clauses.append((mode, current))
    if not clauses:
        return {"type": "empty"}
    if len(clauses) == 1:
        return {"type": "and", "terms": clauses[0][1]}
    return {"type": "or", "clauses": clauses}


def _phrase_positions(index: InvertedIndex, phrase: str) -> set[str]:
    terms = tokenize(phrase.strip('"'))
    if not terms:
        return set()
    # First term postings
    first = terms[0]
    candidates: dict[str, list[int]] = {}
    for posting in index.postings.get(first, []):
        candidates[posting.doc_id] = list(posting.positions)
    for term in terms[1:]:
        next_candidates: dict[str, list[int]] = {}
        for posting in index.postings.get(term, []):
            if posting.doc_id not in candidates:
                continue
            # keep positions that follow previous term by ~1 token gap (char approx)
            prev_positions = candidates[posting.doc_id]
            ok_positions = []
            for pos in posting.positions:
                if any(abs(pos - p) <= 8 for p in prev_positions):
                    ok_positions.append(pos)
            if ok_positions:
                next_candidates[posting.doc_id] = ok_positions
        candidates = next_candidates
    return set(candidates)


def execute(index: InvertedIndex, query: str, *, limit: int = 10) -> list[tuple[str, float]]:
    parsed = parse_query(query)
    if parsed["type"] == "empty":
        return []
    if parsed["type"] == "and":
        terms = []
        phrases = []
        for t in parsed["terms"]:
            if t.startswith('"') and t.endswith('"'):
                phrases.append(t)
            else:
                terms.extend(tokenize(t))
        if not terms and not phrases:
            return []
        # combine scores from BM25 for terms
        base = index.search(" ".join(terms), limit=1000) if terms else [(d, 0.0) for d in index.documents]
        score_map = dict(base)
        if phrases:
            allowed = set(index.documents)
            for ph in phrases:
                allowed &= _phrase_positions(index, ph)
            score_map = {d: s for d, s in score_map.items() if d in allowed}
            # include phrase-only docs with small score
            for d in allowed:
                score_map.setdefault(d, 0.5)
        ranked = sorted(score_map.items(), key=lambda kv: kv[1], reverse=True)
        return ranked[:limit]
    # or
    merged: dict[str, float] = {}
    for mode, terms in parsed["clauses"]:
        res = execute(index, " ".join(terms), limit=1000)
        for doc_id, score in res:
            if mode == "or":
                merged[doc_id] = max(merged.get(doc_id, 0.0), score)
            else:
                merged[doc_id] = merged.get(doc_id, 0.0) + score
    ranked = sorted(merged.items(), key=lambda kv: kv[1], reverse=True)
    return ranked[:limit]