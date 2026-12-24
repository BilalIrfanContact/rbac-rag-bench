"""Focused tests for RBAC search filtering and zero-leak invariants."""

from pathlib import Path

import numpy as np

from ragbench.corpus import Question
from ragbench.rbac import LABELS
from ragbench.rbac_search import (
    LabeledKeywordIndex,
    filter_after_search,
    summarize_role_retrieval,
    top_allowed_chunks,
)
from ragbench.runs import Passage, Retrieval


def test_labeled_keyword_index_filters_and_matches_ceo_scores(tmp_path: Path):
    texts = [
        "redwood gpu batching latency",
        "redwood gpu batching latency",
        "redwood gpu pricing discount",
        "redwood gpu payroll confidential",
    ]
    labels = ["public", "engineering", "sales", "confidential"]
    idx = LabeledKeywordIndex.build(texts, labels, tmp_path / "kw-rbac")
    assert len(idx) == 4

    assert idx.top_chunks("redwood gpu", 10, ["public"]) == [0]
    assert set(idx.top_chunks("redwood gpu", 10, ["public", "sales"])) == {0, 2}
    assert len(idx.top_chunks("redwood gpu", 10, LABELS)) == 4
    assert idx.top_chunks("redwood gpu", 10, []) == []


def test_top_allowed_chunks_masks_forbidden_and_preserves_order():
    scores = np.array([0.9, 0.5, 0.8, 0.3], dtype=np.float32)
    mask = np.array([False, True, True, False])
    assert top_allowed_chunks(scores, mask, 5) == [2, 1]
    assert top_allowed_chunks(scores, mask, 1) == [2]
    assert top_allowed_chunks(scores, np.array([False, False, False, False]), 5) == []


def test_filter_after_search_and_summary():
    p_pub = Passage("d_pub", "slack", "general", "hello")
    p_eng = Passage("d_eng", "github", "pr", "code")
    p_conf = Passage("d_conf", "slack", "finance", "secret")
    rets = [Retrieval("q1", 0.4, [p_eng, p_pub, p_conf])]
    by_id = {"d_pub": {"public"}, "d_eng": {"engineering"}, "d_conf": {"confidential"}}

    post_intern = filter_after_search(rets, "intern", by_id)
    assert [p.doc_id for p in post_intern[0].passages] == ["d_pub"]

    post_sales = filter_after_search(rets, "sales", by_id)
    assert [p.doc_id for p in post_sales[0].passages] == ["d_pub"]

    qs = [Question("q1", "basic", "q?", ["d_pub"], "a", ["f1"])]
    unfilt_row = summarize_role_retrieval(qs, rets, "intern", by_id)
    post_row = summarize_role_retrieval(qs, post_intern, "intern", by_id)
    assert unfilt_row["retrieval_leaks"] == 1
    assert post_row["retrieval_leaks"] == 0
    assert post_row["allowed_hits"] == 1
