import json
from pathlib import Path

from searchlite.cli import main


def test_index_and_search(tmp_path):
    inp = tmp_path / "docs.jsonl"
    inp.write_text(json.dumps({"id": "1", "text": "hello world"}) + "\n" + json.dumps({"id": "2", "text": "goodbye world"}) + "\n")
    idx = tmp_path / "idx.json"
    assert main(["index", str(inp), "-o", str(idx)]) == 0
    assert main(["search", str(idx), "hello"]) == 0