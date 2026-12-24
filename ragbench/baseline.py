"""The baseline: plain vector search, one search per question.

    uv run python -m ragbench.baseline
"""

import time
from pathlib import Path

import numpy as np
import pyarrow as pa

from ragbench.corpus import Question, load_questions
from ragbench.embed import query_vectors
from ragbench.passages import TOP_K, Found, save_search
from ragbench.vectors import load_vectors

DATA = Path(__file__).resolve().parent.parent / "data"


def top_chunks(matrix: np.ndarray, query: np.ndarray, k: int) -> np.ndarray:
    """Row numbers of the k most similar vectors, best first. Vectors are normalised."""
    scores = matrix @ query
    best = np.argpartition(scores, -k)[-k:]
    return best[np.argsort(scores[best])[::-1]]


def search(
    questions: list[Question], k: int, folder: Path = DATA / "vectors"
) -> tuple[Found, pa.Table]:
    """The k best chunks per question, and the table their row numbers point into."""
    queries = query_vectors([q.text for q in questions], DATA / "question_vectors.npz")
    vectors = load_vectors(folder)

    found = []
    for query, embed_s in queries:
        began = time.perf_counter()
        best = top_chunks(vectors.matrix, query, k)
        found.append((embed_s + time.perf_counter() - began, best.tolist()))
    return found, vectors.chunks


def main() -> None:
    questions = load_questions()
    save_search("baseline", questions, *search(questions, TOP_K))


if __name__ == "__main__":
    main()
