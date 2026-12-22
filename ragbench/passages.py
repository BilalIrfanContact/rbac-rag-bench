"""What happens to every technique's search results before Colab answers."""

from collections.abc import Sequence

import numpy as np
import pyarrow as pa

from ragbench.chunk import document_text
from ragbench.corpus import Question, fetch_documents
from ragbench.metrics import retrieval_scores
from ragbench.prompts import write_prompts
from ragbench.runs import RUNS, Passage, Retrieval, save_retrievals

TOP_K = 10  # passages the model gets; must stay the same for every technique

# Per question: the seconds its search took and the rows of chunks it found, best first.
Found = Sequence[tuple[float, Sequence[int]]]


def read_passages(found: Found, chunks: pa.Table) -> list[list[Passage]]:
    """The found chunks of every question, with their text and document details."""
    picked = [chunks.take(pa.array(best)).to_pylist() for _, best in found]
    documents = fetch_documents(chunk["row"] for best in picked for chunk in best)
    passages = []
    for best in picked:
        passages.append([])
        for chunk in best:
            document = documents[chunk["row"]]
            text = document_text(document["title"], document["content"])
            passages[-1].append(
                Passage(
                    doc_id=chunk["doc_id"],
                    source_type=document["source_type"],
                    title=document["title"],
                    text=text[chunk["start"] : chunk["end"]],
                )
            )
    return passages


def save_search(
    technique: str, questions: Sequence[Question], found: Found, chunks: pa.Table
) -> None:
    """Save passages and prompts, and print the hit rate. Each question has TOP_K chunks."""
    retrievals = [
        Retrieval(question.id, search_s, passages)
        for question, (search_s, _), passages in zip(
            questions, found, read_passages(found, chunks), strict=True
        )
    ]

    save_retrievals(technique, retrievals)
    write_prompts(technique, list(questions), retrievals)
    hit_rate, recall = retrieval_scores(questions, retrievals)
    median = float(np.median([r.search_s for r in retrievals]))
    print(f"hit rate@{TOP_K} {hit_rate:.1%}, recall@{TOP_K} {recall:.1%}")
    print(f"median search {median:.2f}s. Prompts are in {RUNS / technique / 'prompts.jsonl'}")
