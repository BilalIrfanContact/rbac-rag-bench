import csv
from pathlib import Path

import httpx2
import pytest
from openai import APIConnectionError

from ragbench import grade
from ragbench.corpus import Question
from ragbench.grade import ask_judge, parse_grade
from ragbench.results import save, summarize
from ragbench.runs import Passage, Retrieval

QUESTIONS = [Question(i, "basic", "?", ["a"], "", ["f"]) for i in ("1", "2")]
RETRIEVALS = [Retrieval(i, 0.5, [Passage("a", "slack", "", "")]) for i in ("1", "2")]
ANSWERS = [
    {"question_id": i, "seconds": 3.6, "prompt_tokens": 10, "output_tokens": 2} for i in "12"
]
GRADES = [
    {"question_id": "1", "correct": True, "facts_found": 1, "facts": 1},
    {"question_id": "2", "correct": False, "facts_found": 0, "facts": 1},
]


def test_grade_is_read_from_a_fenced_reply_and_checked():
    assert parse_grade('```json\n{"correct": true, "facts": [false]}\n```', 1) == (True, [False])
    with pytest.raises(ValueError):
        parse_grade('{"correct": true, "facts": []}', 1)


def test_the_judge_is_asked_again_after_a_server_hiccup(monkeypatch: pytest.MonkeyPatch):
    class FlakyClient:
        calls = 0

        def chat(self, messages):
            self.calls += 1
            if self.calls == 1:
                raise APIConnectionError(request=httpx2.Request("POST", "http://judge"))
            return "reply"

    monkeypatch.setattr(grade.time, "sleep", lambda seconds: None)
    assert ask_judge(FlakyClient(), []) == "reply"  # pyright: ignore[reportArgumentType]


def test_results_keep_one_row_per_technique(tmp_path: Path):
    row = summarize("baseline", QUESTIONS, RETRIEVALS, ANSWERS, GRADES)
    assert (row["hit_rate"], row["accuracy"], row["units_per_1000_answers"]) == (1.0, 0.5, 2.73)
    save(row, tmp_path / "r.csv")
    save(row | {"accuracy": 0.6}, tmp_path / "r.csv")
    with (tmp_path / "r.csv").open() as file:
        assert [r["accuracy"] for r in csv.DictReader(file)] == ["0.6"]


def test_a_half_graded_run_is_refused():
    with pytest.raises(ValueError, match="1 of 2 questions are graded"):
        summarize("baseline", QUESTIONS, RETRIEVALS, ANSWERS, GRADES[:1])
