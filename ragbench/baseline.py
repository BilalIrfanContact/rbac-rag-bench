"""The baseline: plain vector search, one search per question.

    uv run python -m ragbench.baseline
"""

import time
from pathlib import Path

import numpy as np

from ragbench.corpus import load_questions
from ragbench.embed import query_vectors
from ragbench.passages import TOP_K, save_search
from ragbench.vectors import load_vectors

DATA = Path(__file__).resolve().parent.parent / "data"


def top_chunks(matrix: np.ndarray, query: np.ndarray, k: int) -> np.ndarray:
    """Row numbers of the k most similar vectors, best first. Vectors are normalised."""
    scores = matrix @ query
    best = np.argpartition(scores, -k)[-k:]
    return best[np.argsort(scores[best])[::-1]]


def main() -> None:
    questions = load_questions()
    queries = query_vectors([q.text for q in questions], DATA / "question_vectors.npz")
    vectors = load_vectors(DATA / "vectors")

    found = []
    for query, embed_s in queries:
        began = time.perf_counter()
        best = top_chunks(vectors.matrix, query, TOP_K)
        found.append((embed_s + time.perf_counter() - began, best.tolist()))
    save_search("baseline", questions, found, vectors.chunks)


if __name__ == "__main__":
    main()
