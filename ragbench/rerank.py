"""Re-ranking: search for a longer shortlist, then keep the passages a second model likes best.

    uv run python -m ragbench.rerank shortlist rerank
    # score data/runs/rerank/shortlist.jsonl with notebooks/rerank_passages.ipynb on Colab
    uv run python -m ragbench.rerank time      # once: what re-ranking costs on the laptop
    uv run python -m ragbench.rerank finish rerank

Two techniques differ only in where the shortlist comes from: "rerank" takes the baseline's
search, "hybrid-rerank" takes hybrid's.
"""

import json
import random
import sys
import time
from statistics import median

from ragbench import baseline, hybrid
from ragbench.corpus import load_questions
from ragbench.passages import TOP_K, read_passages, save_search
from ragbench.runs import RUNS, read_jsonl, write_jsonl
from ragbench.score import MODEL, load_model, score
from ragbench.vectors import load_vectors

SHORTLIST = 50
SEARCHES = {"rerank": baseline.search, "hybrid-rerank": hybrid.search}
TIMED_QUESTIONS = 20
TIMING = RUNS / "rerank" / "laptop-timing.json"


def shortlist(technique: str) -> None:
    questions = load_questions()
    found, chunks = SEARCHES[technique](questions, SHORTLIST)
    write_jsonl(
        RUNS / technique / "shortlist.jsonl",
        (
            {
                "question_id": question.id,
                "question": question.text,
                "search_s": search_s,
                "chunks": best,
                "passages": [passage.text for passage in passages],
            }
            for question, (search_s, best), passages in zip(
                questions, found, read_passages(found, chunks), strict=True
            )
        ),
    )


def time_on_laptop() -> None:
    """Colab's GPU does the scoring, but every technique's search speed is the laptop's."""
    rows = random.Random(0).sample(
        read_jsonl(RUNS / "rerank" / "shortlist.jsonl"), TIMED_QUESTIONS
    )
    model = load_model("cpu")
    score(model, rows[0]["question"], rows[0]["passages"][:4])  # warm up
    seconds = []
    for row in rows:
        began = time.perf_counter()
        score(model, row["question"], row["passages"])
        seconds.append(time.perf_counter() - began)
        print(f"{len(seconds)}/{len(rows)}: {seconds[-1]:.1f}s", flush=True)
    timing = {"model": MODEL, "passages": SHORTLIST, "seconds": seconds}
    TIMING.write_text(json.dumps(timing))
    print(f"median {median(seconds):.1f}s to re-rank {SHORTLIST} passages")


def best_chunks(chunks: list[int], scores: list[float], k: int) -> list[int]:
    """The k highest-scored chunks, best first. Equal scores keep the shortlist's order."""
    order = sorted(range(len(chunks)), key=lambda i: -scores[i])
    return [chunks[i] for i in order[:k]]


def finish(technique: str) -> None:
    questions = load_questions()
    rerank_s = median(json.loads(TIMING.read_text())["seconds"])
    shortlists = read_jsonl(RUNS / technique / "shortlist.jsonl")
    scored = {row["question_id"]: row for row in read_jsonl(RUNS / technique / "scores.jsonl")}
    found = []
    for question, row in zip(questions, shortlists, strict=True):
        scores = scored[question.id]
        if row["question_id"] != question.id or scores["chunks"] != row["chunks"]:
            raise ValueError(f"the scores of {question.id} belong to another shortlist")
        best = best_chunks(row["chunks"], scores["scores"], TOP_K)
        found.append((row["search_s"] + rerank_s, best))
    save_search(technique, questions, found, load_vectors(baseline.DATA / "vectors").chunks)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["shortlist", technique]:
            shortlist(technique)
        case ["time"]:
            time_on_laptop()
        case ["finish", technique]:
            finish(technique)
        case _:
            sys.exit(__doc__)
