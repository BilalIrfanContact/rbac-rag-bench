import csv
from pathlib import Path

import httpx2
import pytest
from openai import APIConnectionError

from ragbench import grade
from ragbench.corpus import Question
from ragbench.grade import ask_judge, grade_answer, is_rule, parse_quotes
from ragbench.results import save, summarize
from ragbench.llm import Completion
from ragbench.runs import Passage, Retrieval, read_jsonl, write_jsonl

QUESTIONS = [Question(i, "basic", "?", ["a"], "", ["f"]) for i in ("1", "2")]
RETRIEVALS = [Retrieval(i, 0.5, [Passage("a", "slack", "", "")]) for i in ("1", "2")]
ANSWERS = [
    {"question_id": i, "seconds": 3.6, "prompt_tokens": 10, "output_tokens": 2} for i in "12"
]
GRADES = [
    {"question_id": "1", "correct": True, "facts_found": 1, "facts": 1},
    {"question_id": "2", "correct": False, "facts_found": 0, "facts": 1},
]


def test_a_fact_counts_only_with_a_real_quote_and_a_rule_only_without_one():
    facts = ["TTL is 5 s", "It is new", "The answer must not guess"]
    question = Question("1", "basic", "?", [], "", facts)
    answer = "The **TTL** is 5 s.\n- It may be slow."
    assert grade_answer(question, answer, ["The TTL is 5 s.", "It is new.", None]) == [
        True,
        False,  # the judge made this quote up
        True,
    ]
    joined = ["TTL ... 5 s", "TTL ... new", None]
    assert grade_answer(question, answer, joined) == [True, False, True]
    assert grade_answer(question, answer, [None, None, "It may be slow."]) == [False, False, False]


def test_the_judges_numbered_lines_are_read_one_per_item():
    assert parse_quotes("1: a: b\n2: NOT FOUND\n", 2) == ["a: b", None]
    assert parse_quotes("1: a\n2. b", 2) == ["a", "b"]  # the judge mixes styles at times
    assert parse_quotes("NOT FOUND", 1) == [None]
    with pytest.raises(ValueError):
        parse_quotes("I cannot check this.", 2)


def test_a_numbered_list_inside_a_quote_is_not_taken_for_the_judges_own_lines():
    assert parse_quotes("1: NOT FOUND\n2: 1. x\n  2. y\n  3. z\n3: c", 3) == [None, "1. x", "c"]


def test_a_skipped_item_counts_as_not_found_and_an_extra_one_is_ignored():
    assert parse_quotes("1: a\n3: c", 3) == ["a", None, "c"]
    assert parse_quotes("1: a\n2: b", 1) == ["a"]


def test_the_judge_is_asked_again_after_a_server_hiccup(monkeypatch: pytest.MonkeyPatch):
    class FlakyClient:
        calls = 0

        def chat(self, messages, max_tokens):
            self.calls += 1
            if self.calls == 1:
                raise APIConnectionError(request=httpx2.Request("POST", "http://judge"))
            return "reply"

    monkeypatch.setattr(grade.time, "sleep", lambda seconds: None)
    assert ask_judge(FlakyClient(), []) == "reply"  # pyright: ignore[reportArgumentType]


def test_one_question_asked_by_several_roles_keeps_a_grade_for_each(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    replies = {"a": "1: a", "b": "1: NOT FOUND", "c": "1: c", "d": "no numbers\nhere"}

    def judge(client, messages):
        text = replies[messages[1]["content"][-1]]
        return Completion(text, "gemini", "judge", 0.0, 0, 0, cached=True)

    asked = {"1__intern": "a", "1__sales": "b", "2": "c", "2__ceo": "d"}
    rows = [{"question_id": i, "answer": a} for i, a in asked.items()]
    write_jsonl(tmp_path / "run" / "answers.jsonl", rows)
    questions = [Question(i, "basic", "?", [], "", ["f", "g"][:n]) for i, n in (("1", 1), ("2", 2))]
    monkeypatch.setattr(grade, "RUNS", tmp_path)
    monkeypatch.setattr(grade, "load_questions", lambda: questions)
    monkeypatch.setattr(grade, "ask_judge", judge)

    grade.main("run")
    grades = read_jsonl(tmp_path / "run" / "grades.jsonl")
    assert [(g["question_id"], g["facts_found"]) for g in grades] == [
        ("1__intern", 1),
        ("1__sales", 0),
        ("2", 1),
    ]
    assert "could not be read for: 2__ceo" in capsys.readouterr().out


def test_results_keep_one_row_per_technique(tmp_path: Path):
    row = summarize("baseline", QUESTIONS, RETRIEVALS, ANSWERS, GRADES)
    assert (row["hit_rate"], row["accuracy"], row["units_per_1000_answers"]) == (1.0, 0.5, 2.73)
    save(row, tmp_path / "r.csv")
    save(row | {"accuracy": 0.6}, tmp_path / "r.csv")
    with (tmp_path / "r.csv").open() as file:
        assert [r["accuracy"] for r in csv.DictReader(file)] == ["0.6"]


def test_a_run_on_another_gpu_is_costed_and_marked_as_such():
    row = summarize("words", QUESTIONS, RETRIEVALS, ANSWERS, GRADES)
    assert (row["gpu"], row["units_per_1000_answers"]) == ("T4", 1.32)


def test_a_half_graded_run_is_refused():
    with pytest.raises(ValueError, match="1 of 2 questions are graded"):
        summarize("baseline", QUESTIONS, RETRIEVALS, ANSWERS, GRADES[:1])


def test_rules_about_the_answer_are_told_apart_from_facts():
    assert is_rule("Do not claim the root cause was DNS.")
    assert not is_rule("Do not send new telemetry headers by default.")
    assert not is_rule("If a customer requests credits, Support should not approve them.")
