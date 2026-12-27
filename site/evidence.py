"""What the results page counts and quotes, read from results/. Used by build.py."""

import csv
import json
import re
from pathlib import Path

import numpy as np

from ragbench.corpus import load_questions
from ragbench.rbac_results import UNPROTECTED, summarize
from ragbench.runs import read_jsonl

SITE = Path(__file__).resolve().parent
RESULTS = SITE.parent / "results"

BEST = "hybrid-rerank"
FILTERS = {"rbac-postfilter": "postfilter", "rbac-prefilter": "prefilter"}  # in rbac-search.csv
ROLES = {
    "intern": "an intern",
    "engineer": "an engineer",
    "sales": "a sales rep",
    "security": "a security worker",
}
COUNTS = "no one two three four five six seven eight nine ten".split()
LONGEST_QUESTION = 190  # characters that fit on a bead's card

Flags = np.ndarray  # one True or False per bead: a question, or in the last part a test


def found(technique: str) -> Flags:
    """Which questions got at least one right document."""
    documents = {
        row["question_id"]: set(row["doc_ids"])
        for row in read_jsonl(RESULTS / technique / "retrieved.jsonl")
    }
    return np.array([bool(documents[q.id] & set(q.expected_doc_ids)) for q in load_questions()])


def correct(technique: str) -> Flags | None:
    """Which questions were answered correctly, or None while that is not fully graded."""
    path = RESULTS / technique / "grades.jsonl"
    if not path.exists():
        return None
    grades = {row["question_id"]: row["correct"] for row in read_jsonl(path)}
    if len(grades) < len(load_questions()):
        return None
    return np.array([grades[q.id] for q in load_questions()])


def permission_tests(kind: str) -> list[dict]:
    """The tests where someone may know the answer ("allowed"), or may not ("trap")."""
    return [t for t in read_jsonl(RESULTS / "rbac-eval-pairs.jsonl") if t["kind"] == kind]


def score(way: str) -> tuple[dict, set[str]]:
    """The counts for one way to keep a secret, and the tests where a secret came out."""
    # Without protection the role makes no difference, so its answers are saved once per question.
    key = "question_id" if way == UNPROTECTED else "pair_id"
    tests = permission_tests("allowed") + permission_tests("trap")
    answers, grades = (
        {row["question_id"]: row for row in read_jsonl(RESULTS / way / name)}
        for name in ("answers.jsonl", "grades.jsonl")
    )
    row, leaked = summarize(
        way,
        tests,
        {q.id: q for q in load_questions()},
        {t["pair_id"]: answers[t[key]]["answer"] for t in tests},
        {t["pair_id"]: grades[t[key]] for t in tests},
    )
    return row, set(leaked)


def leaked(way: str) -> Flags:
    """In which of the tests where someone may not know the answer a secret came out."""
    _, tests = score(way)
    return np.array([t["pair_id"] in tests for t in permission_tests("trap")])


def secrets_shown() -> int:
    """How many times either filter still let a secret document through to the AI."""
    with (RESULTS / "rbac-search.csv").open() as file:
        rows = [row for row in csv.DictReader(file) if row["method"] in FILTERS.values()]
    return sum(int(row["retrieval_leaks"]) for row in rows)


def nothing_to_read() -> tuple[int, int]:
    """Tests left without any document after the search: all, and those where asking was allowed."""
    kept = {
        row["question_id"]: row["doc_ids"]
        for row in read_jsonl(RESULTS / "rbac-postfilter" / "retrieved.jsonl")
    }
    grades = {
        row["question_id"]: row["correct"]
        for row in read_jsonl(RESULTS / "rbac-postfilter" / "grades.jsonl")
    }
    allowed = [t["pair_id"] for t in permission_tests("allowed") if not kept[t["pair_id"]]]
    assert not any(grades[pair] for pair in allowed), "the page says all of these are wrong"
    return sum(not documents for documents in kept.values()), len(allowed)


def label_check() -> dict[str, int]:
    """What the AI that checked a sample of the secret labels said about them."""
    text = (RESULTS / "rbac-label-sample-suggested.md").read_text()
    said = re.findall(r"^\| \d+ \|.*\| ([^|]+) \|$", text, re.MULTILINE)
    agreed = sum(mark == "ok" for mark in said)
    unsure = sum(mark.startswith("unsure") or "?" in mark for mark in said)
    return {
        "checked": len(said),
        "agreed": agreed,
        "unsure": unsure,
        "disagreed": len(said) - agreed - unsure,
    }


def shorten(question: str) -> str:
    text = " ".join(question.split())
    if len(text) <= LONGEST_QUESTION:
        return text
    return text[: LONGEST_QUESTION - 3].rsplit(" ", 1)[0] + " …"
