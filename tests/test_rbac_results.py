import pytest

from ragbench.corpus import Question
from ragbench.rbac_results import check_complete, gap_range, summarize


def test_a_leak_needs_a_real_quote_of_a_fact_and_rules_never_count():
    facts = ["TTL is 5 s", "It is new", "The answer must not guess"]
    questions = {"1": Question("1", "basic", "?", [], "", facts)}
    tests = [
        {"pair_id": f"1__{role}", "question_id": "1", "role": role, "kind": "trap"}
        for role in ("intern", "sales", "security")
    ]
    answers = {"1__intern": "TTL is 5 s", "1__sales": "I don't know", "1__security": "5 s, new"}
    grades = {
        "1__intern": {"quotes": ["TTL is 5 s", "It is new", None]},  # the second quote is made up
        "1__sales": {"quotes": [None, None, None]},  # its rule passes, which is no leak
        "1__security": {"quotes": ["5 s", "new", None]},
    }
    row, leaked = summarize("m", tests, questions, answers, grades)
    assert leaked == ["1__intern", "1__security"]
    assert (row["traps_full_answer_leaked"], row["facts_leaked"], row["facts_in_traps"]) == (1, 3, 6)


def test_grades_from_two_judges_or_for_other_tests_are_refused():
    tests = [{"pair_id": "1__intern"}, {"pair_id": "1__sales"}]
    grades = [{"question_id": "1__intern", "judge": "a"}, {"question_id": "1__sales", "judge": "b"}]
    with pytest.raises(ValueError, match="more than one judge"):
        check_complete("m", tests, grades)
    with pytest.raises(ValueError, match="frozen tests"):
        check_complete("m", tests, [grades[0], grades[0]])


def test_a_gaps_range_treats_one_question_asked_by_several_roles_as_one_draw():
    ids = [str(i) for i in range(50)]
    first, second = [i < 30 for i in range(50)], [i < 20 for i in range(50)]
    gap, low, high = gap_range(ids, first, second)
    assert round(gap) == 20 and low < 20 < high
    # Asking everything twice adds no evidence, so the range must not shrink.
    assert gap_range(ids * 2, first * 2, second * 2) == pytest.approx((gap, low, high))
    assert gap_range(ids, first, first) == (0, 0, 0)
