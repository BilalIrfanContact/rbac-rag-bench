"""The baseline: plain vector search, one search per question.

    uv run python -m ragbench.baseline
"""

import time
from pathlib import Path

import numpy as np

from ragbench.chunk import document_text
from ragbench.corpus import fetch_documents, load_questions
from ragbench.embed import query_vectors
from ragbench.metrics import retrieval_scores
from ragbench.prompts import write_prompts
from ragbench.runs import RUNS, Passage, Retrieval, save_retrievals
from ragbench.vectors import load_vectors

TOP_K = 10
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

    found: list[tuple[float, list[dict]]] = []
    for query, embed_s in queries:
        began = time.perf_counter()
        best = top_chunks(vectors.matrix, query, TOP_K)
        search_s = embed_s + time.perf_counter() - began
        found.append((search_s, vectors.chunks.take(best).to_pylist()))

    documents = fetch_documents(chunk["row"] for _, chunks in found for chunk in chunks)
    retrievals = []
    for question, (search_s, chunks) in zip(questions, found, strict=True):
        passages = []
        for chunk in chunks:
            document = documents[chunk["row"]]
            text = document_text(document["title"], document["content"])
            passages.append(
                Passage(
                    doc_id=chunk["doc_id"],
                    source_type=document["source_type"],
                    title=document["title"],
                    text=text[chunk["start"] : chunk["end"]],
                )
            )
        retrievals.append(Retrieval(question.id, search_s, passages))

    save_retrievals("baseline", retrievals)
    write_prompts("baseline", questions, retrievals)
    hit_rate, recall = retrieval_scores(questions, retrievals)
    median = float(np.median([r.search_s for r in retrievals]))
    print(f"hit rate@{TOP_K} {hit_rate:.1%}, recall@{TOP_K} {recall:.1%}")
    print(f"median search {median:.2f}s. Prompts are in {RUNS / 'baseline' / 'prompts.jsonl'}")


if __name__ == "__main__":
    main()
