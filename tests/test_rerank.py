import json
from pathlib import Path

import numpy as np

from ragbench.rerank import best_chunks
from ragbench.score import score_shortlist


def test_the_best_scored_chunks_win_and_ties_keep_the_search_order():
    assert best_chunks([7, 8, 9, 10], [0.1, 0.9, 0.1, 0.5], k=3) == [8, 10, 7]


def test_every_shortlisted_passage_is_scored_against_its_own_question(tmp_path: Path):
    class FakeModel:
        def predict(self, pairs, **_):
            return np.array([float(question in passage) for question, passage in pairs])

    rows = [
        {"question_id": "1", "question": "a", "chunks": [5, 6], "passages": ["b", "a"]},
        {"question_id": "2", "question": "b", "chunks": [5, 6], "passages": ["b", "a"]},
    ]
    source, out = tmp_path / "shortlist.jsonl", tmp_path / "scores.jsonl"
    source.write_text("".join(json.dumps(row) + "\n" for row in rows))
    score_shortlist(FakeModel(), source, out)  # pyright: ignore[reportArgumentType]
    scored = [json.loads(line) for line in out.read_text().splitlines()]
    assert [(r["chunks"], r["scores"]) for r in scored] == [([5, 6], [0, 1]), ([5, 6], [1, 0])]
