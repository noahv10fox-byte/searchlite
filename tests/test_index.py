import json
import tempfile
from pathlib import Path

from searchlite.index import InvertedIndex


def test_add_and_search():
    idx = InvertedIndex()
    idx.add_document("1", "the cat sat on the mat")
    idx.add_document("2", "the dog sat on the log")
    res = idx.search("cat mat")
    assert res and res[0][0] == "1"


def test_bm25_ranks_relevant():
    idx = InvertedIndex()
    idx.add_document("a", "python search engine")
    idx.add_document("b", "python python python")
    res = dict(idx.search("python", limit=5))
    assert res["b"] > res["a"]


def test_remove_document():
    idx = InvertedIndex()
    idx.add_document("x", "hello world")
    assert idx.remove_document("x")
    assert idx.search("hello") == []


def test_save_load_roundtrip():
    idx = InvertedIndex()
    idx.add_document("d", "distributed systems")
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "i.json"
        idx.save(str(p))
        loaded = InvertedIndex.load(str(p))
        assert loaded.search("distributed")