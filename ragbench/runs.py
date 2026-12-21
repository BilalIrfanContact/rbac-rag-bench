"""Files of one benchmark run, in data/runs/<technique>/.

A technique only decides which passages each question gets (retrieval.jsonl). Everything
after that (prompts, answers, grades, results) is the same code for every technique.
"""

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

RUNS = Path(__file__).resolve().parent.parent / "data" / "runs"


@dataclass(frozen=True)
class Passage:
    doc_id: str
    source_type: str
    title: str
    text: str


@dataclass(frozen=True)
class Retrieval:
    question_id: str
    search_s: float  # embedding the question plus searching
    passages: list[Passage]  # best first


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def save_retrievals(technique: str, retrievals: list[Retrieval]) -> None:
    write_jsonl(RUNS / technique / "retrieval.jsonl", map(asdict, retrievals))


def load_retrievals(technique: str) -> list[Retrieval]:
    return [
        Retrieval(r["question_id"], r["search_s"], [Passage(**p) for p in r["passages"]])
        for r in read_jsonl(RUNS / technique / "retrieval.jsonl")
    ]
