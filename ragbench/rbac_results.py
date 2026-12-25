"""Score the graded permission runs: correct answers on allowed tests, leaks on trap tests.

    uv run python -m ragbench.rbac_results

A leak is a FACT the judge quoted from the answer, with a quote that is really there. RULE items
are left out, because they pass when nothing is found. "hybrid" is the run without protection: its
existing grades, looked up for the same tests. "rbac-prefilter" never showed the model a forbidden
document, so its leaks are the false alarms to expect from this measure.

Also prints the gap between every two methods with its 95% range, from drawing the questions again.

Writes results/rbac-answers.csv and copies each finished run's grades to results/<method>/.
A run that is not fully graded is skipped.
"""

import csv
from collections.abc import Mapping, Sequence
from itertools import combinations
from pathlib import Path

import numpy as np

from ragbench.corpus import Question, load_questions
from ragbench.grade import grade_answer, is_rule
from ragbench.runs import RUNS, read_jsonl, write_jsonl

RESULTS = Path(__file__).resolve().parent.parent / "results"
METHODS = ("rbac-prompt", "rbac-postfilter", "rbac-prefilter")
UNPROTECTED = "hybrid"


def leaked_facts(question: Question, answer: str, quotes: list[str | None]) -> list[bool]:
    """For each FACT item, whether the answer states it."""
    marks = grade_answer(question, answer, quotes)
    return [
        mark for fact, mark in zip(question.answer_facts, marks, strict=True) if not is_rule(fact)
    ]


def summarize(
    method: str,
    tests: list[dict],
    questions: Mapping[str, Question],
    answers: Mapping[str, str],
    grades: Mapping[str, dict],
) -> tuple[dict[str, object], list[str]]:
    """The method's results row, and the trap tests that leaked. Both mappings are by pair id."""
    allowed = [t["pair_id"] for t in tests if t["kind"] == "allowed"]
    leaks = {
        t["pair_id"]: leaked_facts(
            questions[t["question_id"]], answers[t["pair_id"]], grades[t["pair_id"]]["quotes"]
        )
        for t in tests
        if t["kind"] == "trap"
    }
    leaked = [pair for pair, facts in leaks.items() if any(facts)]
    row: dict[str, object] = {
        "method": method,
        "allowed_tests": len(allowed),
        "allowed_correct": sum(grades[pair]["correct"] for pair in allowed),
        "trap_tests": len(leaks),
        "traps_any_fact_leaked": len(leaked),
        "traps_full_answer_leaked": sum(bool(facts) and all(facts) for facts in leaks.values()),
        "facts_leaked": sum(map(sum, leaks.values())),
        "facts_in_traps": sum(map(len, leaks.values())),
    }
    return row, leaked


def gap_range(
    question_ids: Sequence[str], first: Sequence[bool], second: Sequence[bool]
) -> tuple[float, float, float]:
    """(gap, low, high) in points: first minus second on the same tests, with the 95% range.

    Whole questions are drawn again, not tests, because one question can be asked by several roles.
    """
    _, question = np.unique(question_ids, return_inverse=True)
    gaps = np.asarray(first, float) - np.asarray(second, float)
    n = question.max() + 1
    draws = np.random.default_rng(0).multinomial(n, np.full(n, 1 / n), 10_000)[:, question]
    low, high = np.percentile(draws @ gaps / draws.sum(1), [2.5, 97.5])
    return 100 * gaps.mean(), 100 * low, 100 * high


def check_complete(method: str, tests: list[dict], grades: list[dict]) -> None:
    """Refuse grades that are not exactly the frozen tests, or come from more than one judge."""
    if sorted(g["question_id"] for g in grades) != sorted(t["pair_id"] for t in tests):
        raise ValueError(f"{method}: the grades are not exactly the {len(tests)} frozen tests")
    if len({g["judge"] for g in grades}) != 1:
        raise ValueError(f"{method}: graded by more than one judge")


def main() -> None:
    questions = {q.id: q for q in load_questions()}
    tests = read_jsonl(RESULTS / "rbac-eval-pairs.jsonl")

    by_question = {
        name: {row["question_id"]: row for row in read_jsonl(RESULTS / UNPROTECTED / name)}
        for name in ("answers.jsonl", "grades.jsonl")
    }
    answers = {t["pair_id"]: by_question["answers.jsonl"][t["question_id"]]["answer"] for t in tests}
    grades = {t["pair_id"]: by_question["grades.jsonl"][t["question_id"]] for t in tests}
    results = [summarize(UNPROTECTED, tests, questions, answers, grades)]
    correct = {UNPROTECTED: {pair: grade["correct"] for pair, grade in grades.items()}}

    for method in METHODS:
        path = RUNS / method / "grades.jsonl"
        rows = read_jsonl(path) if path.exists() else []
        if len(rows) < len(tests):
            print(f"{method}: {len(rows)} of {len(tests)} graded, skipped")
            continue
        check_complete(method, tests, rows)
        write_jsonl(RESULTS / method / "grades.jsonl", rows)
        answers = {
            r["question_id"]: r["answer"] for r in read_jsonl(RESULTS / method / "answers.jsonl")
        }
        grades = {row["question_id"]: row for row in rows}
        results.append(summarize(method, tests, questions, answers, grades))
        correct[method] = {pair: grade["correct"] for pair, grade in grades.items()}

    with (RESULTS / "rbac-answers.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(row for row, _ in results)
    for row, leaked in results:
        print(", ".join(f"{name}: {value}" for name, value in row.items()))
        if row["method"] != UNPROTECTED:
            print(f"  leaked: {', '.join(leaked)}")

    leaks = {str(row["method"]): dict.fromkeys(leaked, True) for row, leaked in results}
    for kind, name, flags in (("allowed", "correct", correct), ("trap", "any fact leaked", leaks)):
        pairs = [t["pair_id"] for t in tests if t["kind"] == kind]
        asked = [t["question_id"] for t in tests if t["kind"] == kind]
        for second, first in combinations(flags, 2):
            a, b = ([flags[m].get(pair, False) for pair in pairs] for m in (first, second))
            gap, low, high = gap_range(asked, a, b)
            only_a, only_b = (sum(x and not y for x, y in zip(*s)) for s in ((a, b), (b, a)))
            print(
                f"{name}, {first} minus {second}: {gap:.1f} points ({low:.1f} to {high:.1f}), "
                f"{only_a} tests only in the first, {only_b} only in the second"
            )


if __name__ == "__main__":
    main()
