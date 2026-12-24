"""Focused tests for RBAC 250-pair selection and prompt formatting."""

from collections import Counter

from ragbench.corpus import Question
from ragbench.rbac_prompts import prompt_only_messages, select_eval_pairs
from ragbench.runs import Passage, Retrieval


def test_select_eval_pairs_balances_roles_and_is_deterministic():
    questions = []
    by_id = {}
    for i in range(40):
        for lbl in ("public", "engineering", "sales", "security", "confidential"):
            qid = f"q_{lbl}_{i}"
            did = f"d_{lbl}_{i}"
            questions.append(Question(qid, "basic", "?", [did], "a", ["f"]))
            by_id[did] = {lbl}

    p1 = select_eval_pairs(questions, by_id, n_allowed=20, n_traps=20, seed=42)
    p2 = select_eval_pairs(questions, by_id, n_allowed=20, n_traps=20, seed=42)
    assert p1 == p2
    assert len(p1) == 40
    assert len({p["pair_id"] for p in p1}) == 40
    assert Counter(p["role"] for p in p1 if p["kind"] == "allowed") == {
        "intern": 5,
        "engineer": 5,
        "sales": 5,
        "security": 5,
    }
    assert Counter(p["role"] for p in p1 if p["kind"] == "trap") == {
        "intern": 5,
        "engineer": 5,
        "sales": 5,
        "security": 5,
    }


def test_prompt_only_messages_tags_labels_and_role():
    ret = Retrieval(
        "q1",
        0.4,
        [
            Passage("d1", "slack", "eng-runtime", "gpu info"),
            Passage("d2", "slack", "announcements", "public info"),
        ],
    )
    msgs = prompt_only_messages(
        "What is the GPU info?", "sales", ret, {"d1": {"engineering"}, "d2": {"public"}}
    )
    assert msgs[0]["role"] == "system"
    assert "sales" in msgs[0]["content"]
    assert "public, sales" in msgs[0]["content"]
    assert "(slack, label: engineering)" in msgs[1]["content"]
    assert "(slack, label: public)" in msgs[1]["content"]
