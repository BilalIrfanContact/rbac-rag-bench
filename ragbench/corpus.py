"""Read the benchmark's questions and documents from the downloaded dataset."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq

DATA = Path(__file__).resolve().parent.parent / "data" / "enterprise-rag-bench" / "data"


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    text: str
    expected_doc_ids: list[str]  # empty for questions no single document answers
    gold_answer: str
    answer_facts: list[str]


def load_questions() -> list[Question]:
    rows = pq.read_table(DATA / "questions" / "test.parquet").to_pylist()
    return [
        Question(
            id=row["question_id"],
            type=row["question_type"],
            text=row["question"],
            expected_doc_ids=row["expected_doc_ids"] or [],
            gold_answer=row["gold_answer"],
            answer_facts=row["answer_facts"] or [],
        )
        for row in rows
    ]


def fetch_documents(rows: Iterable[int]) -> dict[int, dict[str, str]]:
    """Return the documents at these row numbers, without holding all 512k in memory."""
    wanted = sorted(set(rows))
    found: dict[int, dict[str, str]] = {}
    first, position = 0, 0
    for batch in pq.ParquetFile(DATA / "documents" / "test.parquet").iter_batches(5000):
        here = []
        while position < len(wanted) and wanted[position] < first + batch.num_rows:
            here.append(wanted[position])
            position += 1
        if here:
            picked = batch.take([row - first for row in here]).to_pylist()
            found.update(zip(here, picked))
        first += batch.num_rows
    return found
