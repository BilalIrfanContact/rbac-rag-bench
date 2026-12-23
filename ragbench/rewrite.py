"""Query rewriting: search with the question and three queries the answering model wrote for it.

    uv run python -m ragbench.rewrite prompts
    # run them with notebooks/rewrite_questions.ipynb on Colab, which writes rewrites.jsonl
    uv run python -m ragbench.rewrite search

The three queries are of different kinds, because plain rewordings came out nearly the same as
the question. Only the search uses them. The answering prompt keeps the original question.
"""

import re
import sys
import time

from ragbench.baseline import DATA, top_chunks
from ragbench.corpus import load_questions
from ragbench.embed import query_vectors
from ragbench.hybrid import CANDIDATES, fuse
from ragbench.passages import TOP_K, save_search
from ragbench.runs import RUNS, read_jsonl, write_jsonl
from ragbench.vectors import load_vectors

FOLDER = RUNS / "rewrite"
KINDS = ("KEYWORDS", "TITLE", "PASSAGE")

# Frozen on 2026-12-23, after 5 examples were approved and before any hit rate was looked at.
INSTRUCTIONS = """\
You help search a company's internal documents: chats, emails, tickets, wiki pages, meeting notes \
and code. They often use other words than the question does. Write 3 search queries for the \
question, each of a different kind:
- KEYWORDS: a short keyword search. A few words, not a full sentence.
- TITLE: the title of a document that would answer the question. A guess is fine.
- PASSAGE: one sentence as that document might state the answer. A guess is fine.

Copy IDs, names, quoted phrases and technical terms exactly as the question writes them. Change \
only the wording around them.
Reply with these 3 lines and nothing else:
KEYWORDS: <keyword search>
TITLE: <document title>
PASSAGE: <sentence>"""


def write_rewrite_prompts() -> None:
    write_jsonl(
        FOLDER / "rewrite_prompts.jsonl",
        (
            {
                "question_id": question.id,
                "messages": [
                    {"role": "system", "content": INSTRUCTIONS},
                    {"role": "user", "content": question.text},
                ],
            }
            for question in load_questions()
        ),
    )


def parse_queries(reply: str) -> dict[str, str]:
    """The query of each kind. A kind the model left out is missing."""
    lines = re.findall(rf"^\W*({'|'.join(KINDS)})\W*:[ *]*(\S.*?)\s*$", reply, re.MULTILINE)
    return dict(reversed(lines))  # reversed, so the first line of a kind wins


def search() -> None:
    """The baseline's search for the question and each query, joined by rank like hybrid's."""
    questions = load_questions()
    replies = {row["question_id"]: row for row in read_jsonl(FOLDER / "rewrites.jsonl")}
    queries = [parse_queries(replies[question.id]["answer"]) for question in questions]
    write_jsonl(
        FOLDER / "queries.jsonl",
        ({"question_id": q.id, **found} for q, found in zip(questions, queries, strict=True)),
    )
    incomplete = [q.id for q, found in zip(questions, queries, strict=True) if len(found) < 3]
    print(f"{len(incomplete)} questions have fewer than 3 queries: {incomplete}")

    texts = [[q.text, *found.values()] for q, found in zip(questions, queries, strict=True)]
    flat = [text for group in texts for text in group]
    embedded = iter(query_vectors(flat, DATA / "question_vectors.npz"))
    vectors = load_vectors(DATA / "vectors")
    results = []
    for question, group in zip(questions, texts, strict=True):
        pairs = [next(embedded) for _ in group]
        began = time.perf_counter()
        rankings = [top_chunks(vectors.matrix, v, CANDIDATES).tolist() for v, _ in pairs]
        best = fuse(rankings, TOP_K)
        # Someone asking waits for the rewriting too. It ran on Colab's GPU, the rest here.
        seconds = replies[question.id]["seconds"] + sum(s for _, s in pairs)
        results.append((seconds + time.perf_counter() - began, best))
    save_search("rewrite", questions, results, vectors.chunks)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["prompts"]:
            write_rewrite_prompts()
        case ["search"]:
            search()
        case _:
            sys.exit(__doc__)
