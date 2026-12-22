from pathlib import Path

from ragbench.hybrid import fuse
from ragbench.keyword import KeywordIndex


def test_a_chunk_both_searches_like_beats_either_searchs_favourite():
    assert fuse([[1, 2, 3], [4, 2, 5]], k=3) == [2, 1, 4]


def test_keyword_search_matches_word_forms_and_prefers_rare_words(tmp_path: Path):
    texts = ["the latency report", "the streaming sessions of MedThink", "the session report"]
    KeywordIndex.build(texts, tmp_path / "index")
    index = KeywordIndex.open(tmp_path / "index")
    assert len(index) == 3
    # Punctuation and words like NOT must be read as plain text, not as search commands.
    assert index.top_chunks('What did "MedThink" say: (NOT) -the session?', k=2) == [1, 2]
