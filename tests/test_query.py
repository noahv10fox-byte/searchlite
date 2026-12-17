from searchlite.index import InvertedIndex
from searchlite.query import execute, parse_query


def test_parse_or():
    p = parse_query("cat OR dog")
    assert p["type"] == "or"


def test_phrase_search():
    idx = InvertedIndex()
    idx.add_document("1", "machine learning is fun")
    idx.add_document("2", "learning machine code")
    res = execute(idx, '"machine learning"')
    ids = [r[0] for r in res]
    assert "1" in ids