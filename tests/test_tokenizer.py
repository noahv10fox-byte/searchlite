from searchlite.tokenizer import tokenize, normalize_text


def test_normalize_accents():
    assert normalize_text("Café") == "cafe"


def test_tokenize_stopwords():
    toks = tokenize("The quick brown fox jumps over the lazy dog")
    assert "the" not in toks
    assert "quick" in toks


def test_min_len():
    assert tokenize("a big ox", min_len=3) == ["big"]