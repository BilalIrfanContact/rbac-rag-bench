from pathlib import Path

import numpy as np

from ragbench import embed
from ragbench.baseline import top_chunks
from ragbench.corpus import Question
from ragbench.metrics import retrieval_scores
from ragbench.runs import Passage, Retrieval


def test_top_chunks_are_the_most_similar_first():
    matrix = np.array([[0.0, 1.0], [1.0, 0.0], [0.6, 0.8]], dtype=np.float32)
    assert top_chunks(matrix, np.array([1.0, 0.0], dtype=np.float32), 2).tolist() == [1, 2]


def test_scores_skip_questions_without_answering_documents():
    def question(id: str, expected: list[str]) -> Question:
        return Question(id, "basic", "?", expected, "", [])

    def found(id: str, *doc_ids: str) -> Retrieval:
        return Retrieval(id, 0.0, [Passage(d, "slack", "", "") for d in doc_ids])

    questions = [question("1", ["a", "b"]), question("2", ["c"]), question("3", [])]
    retrievals = [found("1", "a", "x"), found("2", "x"), found("3", "x")]
    assert retrieval_scores(questions, retrievals) == (0.5, 0.25)


def test_question_vectors_are_embedded_once(tmp_path: Path, monkeypatch):
    embedded: list[str] = []

    class FakeEmbedder:
        def query(self, text: str) -> np.ndarray:
            embedded.append(text)
            return np.full(2, len(text), dtype=np.float32)

    monkeypatch.setattr(embed, "Embedder", FakeEmbedder)
    first = embed.query_vectors(["why", "when"], tmp_path / "q.npz")
    embedded.clear()
    again = embed.query_vectors(["when", "why", "where"], tmp_path / "q.npz")

    assert embedded == ["warm up", "where"]
    assert again[1][0].tolist() == first[0][0].tolist() and again[1][1] == first[0][1]
