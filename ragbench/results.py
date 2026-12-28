"""Put a finished run's numbers into results/results.csv, one row per technique.

    uv run python -m ragbench.results baseline

Also copies the evidence behind the row to results/<technique>/: the answers, the grades and
the ids of the documents retrieved for each question (not their text, which is large).
"""

import csv
import sys
from datetime import date
from pathlib import Path
from statistics import mean, median

from ragbench.corpus import Question, load_questions
from ragbench.metrics import retrieval_scores
from ragbench.runs import RUNS, Retrieval, load_retrievals, read_jsonl, write_jsonl

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS = RESULTS_DIR / "results.csv"
UNITS_PER_HOUR = {"L4": 2.73, "T4": 1.32}  # as Colab shows them
# Answers ran on an L4, except these. Answer times compare only on the same GPU.
OTHER_GPUS = {"words": "T4"}


def summarize(
    technique: str,
    questions: list[Question],
    retrievals: list[Retrieval],
    answers: list[dict],
    grades: list[dict],
) -> dict[str, object]:
    """One results row. Refuses a half-finished run, which would not compare."""
    for name, rows in (("answered", answers), ("graded", grades)):
        if {row["question_id"] for row in rows} != {q.id for q in questions}:
            raise ValueError(f"{len(rows)} of {len(questions)} questions are {name}")
    hit_rate, recall = retrieval_scores(questions, retrievals)
    answer_s = [row["seconds"] for row in answers]
    gpu = OTHER_GPUS.get(technique, "L4")
    return {
        "technique": technique,
        "date": date.today().isoformat(),
        "questions": len(questions),
        "hit_rate": round(hit_rate, 4),
        "recall": round(recall, 4),
        "accuracy": round(mean(g["correct"] for g in grades), 4),
        # Share of all key facts, so a question with many facts counts for more.
        "facts_found": round(
            sum(g["facts_found"] for g in grades) / sum(g["facts"] for g in grades), 4
        ),
        "leaks": "not measured yet",  # documents have no access levels yet
        "search_s_median": round(median(r.search_s for r in retrievals), 3),
        "answer_s_median": round(median(answer_s), 2),
        "prompt_tokens_mean": round(mean(row["prompt_tokens"] for row in answers)),
        "output_tokens_mean": round(mean(row["output_tokens"] for row in answers)),
        # Answering time only; each Colab session also spends a few minutes setting up.
        "units_per_1000_answers": round(mean(answer_s) * 1000 / 3600 * UNITS_PER_HOUR[gpu], 2),
        "gpu": gpu,
    }


def save(row: dict[str, object], path: Path = RESULTS) -> None:
    """Add the technique's row, or replace it if it is already there."""
    rows: list[dict] = []
    if path.exists():
        with path.open(newline="") as file:
            rows = [old for old in csv.DictReader(file) if old["technique"] != row["technique"]]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(row), restval="L4", lineterminator="\n")
        writer.writeheader()
        writer.writerows([*rows, row])


def publish_evidence(technique: str, retrievals: list[Retrieval]) -> None:
    """Copy what the row rests on into results/<technique>/, small enough to commit."""
    run, out = RUNS / technique, RESULTS_DIR / technique
    for name in ("answers.jsonl", "grades.jsonl"):
        write_jsonl(out / name, read_jsonl(run / name))
    if (run / "queries.jsonl").exists():  # what query rewriting searched for
        write_jsonl(out / "queries.jsonl", read_jsonl(run / "queries.jsonl"))
    write_jsonl(
        out / "retrieved.jsonl",
        (
            {"question_id": r.question_id, "doc_ids": [p.doc_id for p in r.passages]}
            for r in retrievals
        ),
    )


def main(technique: str) -> None:
    run = RUNS / technique
    retrievals = load_retrievals(technique)
    row = summarize(
        technique,
        load_questions(),
        retrievals,
        read_jsonl(run / "answers.jsonl"),
        read_jsonl(run / "grades.jsonl"),
    )
    save(row)
    publish_evidence(technique, retrievals)
    print("\n".join(f"{name}: {value}" for name, value in row.items()))


if __name__ == "__main__":
    main(sys.argv[1])
