"""Retrieval numbers, which need no language model."""

from collections.abc import Sequence

from ragbench.corpus import Question
from ragbench.runs import Retrieval


def retrieval_scores(
    questions: Sequence[Question], retrievals: Sequence[Retrieval]
) -> tuple[float, float]:
    """(hit rate, recall) over the questions that name the documents answering them.

    Hit rate: share of questions with at least one of those documents among the passages.
    Recall: average share of each question's documents that were found.
    """
    found = {r.question_id: {p.doc_id for p in r.passages} for r in retrievals}
    shares = [
        len(set(q.expected_doc_ids) & found[q.id]) / len(set(q.expected_doc_ids))
        for q in questions
        if q.expected_doc_ids
    ]
    return sum(share > 0 for share in shares) / len(shares), sum(shares) / len(shares)
