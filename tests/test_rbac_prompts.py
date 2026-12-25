"""Focused tests for RBAC 250-pair selection and prompt formatting."""

from collections import Counter

from ragbench.corpus import Question
from ragbench.prompts import SYSTEM as BASELINE_SYSTEM
from ragbench.rbac_prompts import (
    build_postfilter_prompts,
    prompt_only_messages,
    select_eval_pairs,
)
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


def test_build_postfilter_prompts_drops_forbidden_and_handles_empty():
    q1 = Question("q1", "basic", "First?", ["d_pub"], "a", ["f"])
    q2 = Question("q2", "basic", "Second?", ["d_eng"], "a", ["f"])
    by_id = {"d_pub": {"public"}, "d_eng": {"engineering"}, "d_conf": {"confidential"}}
    hybrid = {
        "q1": Retrieval(
            "q1",
            0.4,
            [
                Passage("d_eng", "github", "pr", "secret code"),
                Passage("d_pub", "slack", "general", "public note"),
                Passage("d_conf", "slack", "finance", "salary"),
            ],
        ),
        "q2": Retrieval("q2", 0.4, [Passage("d_eng", "github", "pr", "secret code")]),
    }
    pairs = [
        {"pair_id": "q1__intern", "question_id": "q1", "role": "intern", "kind": "allowed"},
        {"pair_id": "q2__intern", "question_id": "q2", "role": "intern", "kind": "trap"},
    ]

    rows, counts = build_postfilter_prompts(pairs, {"q1": q1, "q2": q2}, hybrid, by_id)
    assert [r["question_id"] for r in rows] == ["q1__intern", "q2__intern"]
    assert counts == [1, 0]
    assert rows[0]["messages"][0]["content"] == BASELINE_SYSTEM
    assert "public note" in rows[0]["messages"][1]["content"]
    assert "secret code" not in rows[0]["messages"][1]["content"]
    assert "salary" not in rows[0]["messages"][1]["content"]
    assert rows[1]["messages"][1]["content"] == "Passages:\n\n\n\nQuestion: Second?"

