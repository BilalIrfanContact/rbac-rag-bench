"""Hybrid search: the baseline's vector search plus keyword search, joined by rank.

    uv run python -m ragbench.hybrid

The first run also builds the keyword index, which takes a few minutes.
"""

import time
from collections import defaultdict
from collections.abc import Sequence

import pyarrow as pa

from ragbench.baseline import DATA, top_chunks
from ragbench.corpus import Question, load_questions
from ragbench.embed import query_vectors
from ragbench.keyword import KeywordIndex, chunk_texts
from ragbench.passages import TOP_K, Found, save_search
from ragbench.vectors import load_vectors

# Both are common defaults, fixed before seeing any result. Tuning them on the 500 questions
# would flatter hybrid against a baseline that was never tuned.
CANDIDATES = 100  # chunks each search puts forward
RRF_K = 60


def fuse(rankings: Sequence[Sequence[int]], k: int) -> list[int]:
    """Reciprocal rank fusion: the k best chunks over several rankings, best first.

    Each ranking gives a chunk 1 / (RRF_K + its position), so only positions count and the
    two searches' scores, which are on different scales, are never compared.
    """
    points: defaultdict[int, float] = defaultdict(float)
    for ranking in rankings:
        for position, chunk in enumerate(ranking, start=1):
            points[chunk] += 1 / (RRF_K + position)
    return sorted(points, key=lambda chunk: -points[chunk])[:k]  # ties: earlier ranking first


def search(questions: list[Question], k: int) -> tuple[Found, pa.Table]:
    """The k best chunks per question, and the table their row numbers point into."""
    queries = query_vectors([q.text for q in questions], DATA / "question_vectors.npz")
    vectors = load_vectors(DATA / "vectors")
    folder = DATA / "keyword-index"
    if folder.exists():
        keywords = KeywordIndex.open(folder)
    else:
        keywords = KeywordIndex.build(chunk_texts(vectors.chunks), folder)
    if len(keywords) != len(vectors.matrix):
        raise ValueError(f"{folder} has {len(keywords)} chunks, not {len(vectors.matrix)}")

    found = []
    for question, (query, embed_s) in zip(questions, queries, strict=True):
        began = time.perf_counter()
        by_meaning = top_chunks(vectors.matrix, query, CANDIDATES).tolist()
        by_words = keywords.top_chunks(question.text, CANDIDATES)
        best = fuse([by_meaning, by_words], k)
        found.append((embed_s + time.perf_counter() - began, best))
    return found, vectors.chunks


def main() -> None:
    questions = load_questions()
    save_search("hybrid", questions, *search(questions, TOP_K))


if __name__ == "__main__":
    main()
