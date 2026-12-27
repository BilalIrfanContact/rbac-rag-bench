"""RBAC retrieval: after-search filtering and before-search filtering on hybrid search.

    uv run python -m ragbench.rbac_search

Reuses the exact hybrid search settings (vectors, question_vectors, en_stem BM25,
CANDIDATES=100, RRF_K=60, TOP_K=10). Builds a separate labeled Tantivy index at
data/keyword-index-rbac so data/keyword-index stays untouched.
"""

from collections.abc import Iterable
import json
import os
from pathlib import Path
import re
import shutil
from statistics import mean, median
import time

import numpy as np
import pyarrow as pa
import tantivy

from ragbench.baseline import DATA
from ragbench.corpus import Question, load_questions
from ragbench.embed import query_vectors
from ragbench.hybrid import CANDIDATES, fuse
from ragbench.keyword import WRITER_MEMORY, chunk_texts
from ragbench.passages import TOP_K, Found, read_passages
from ragbench.rbac import (
    LABEL_TO_ID,
    LABELS,
    ROLES,
    doc_id_labels,
    load_row_labels,
    question_access,
)
from ragbench.runs import Retrieval, load_retrievals
from ragbench.vectors import load_chunks, load_vectors

RBAC_INDEX_DIR = DATA / "keyword-index-rbac"


def _labeled_schema() -> tantivy.Schema:
    builder = tantivy.SchemaBuilder()
    builder.add_integer_field("chunk", stored=True)
    builder.add_text_field("text", tokenizer_name="en_stem")
    builder.add_text_field("label", tokenizer_name="raw")
    return builder.build()


class LabeledKeywordIndex:
    """BM25 index over chunks with a raw label field for zero-score pre-filtering."""

    def __init__(self, index: tantivy.Index) -> None:
        self.index = index
        self.schema = index.schema
        self.searcher = index.searcher()

    @classmethod
    def build(
        cls,
        texts: Iterable[str],
        labels: Iterable[str],
        folder: Path = RBAC_INDEX_DIR,
    ) -> "LabeledKeywordIndex":
        partial = folder.with_name(folder.name + ".partial")
        shutil.rmtree(partial, ignore_errors=True)
        partial.mkdir(parents=True)
        index = tantivy.Index(_labeled_schema(), path=str(partial))
        writer = index.writer(heap_size=WRITER_MEMORY)
        for number, (text, label) in enumerate(zip(texts, labels, strict=True)):
            writer.add_document(tantivy.Document(chunk=number, text=text, label=label))
        writer.commit()
        writer.wait_merging_threads()
        os.replace(partial, folder)
        return cls.open(folder)

    @classmethod
    def open(cls, folder: Path = RBAC_INDEX_DIR) -> "LabeledKeywordIndex":
        return cls(tantivy.Index.open(str(folder)))

    def __len__(self) -> int:
        return self.searcher.num_docs

    def top_chunks(self, question: str, k: int, allowed_labels: Iterable[str]) -> list[int]:
        """Top-k allowed chunk numbers with exact BM25 scoring (zero boost on label filter)."""
        allowed = sorted(set(allowed_labels))
        if not allowed or k <= 0:
            return []
        words = " ".join(re.findall(r"[^\W_]+", question.lower()))
        text_query = self.index.parse_query(words, ["text"])
        label_filter = tantivy.Query.const_score_query(
            tantivy.Query.term_set_query(self.schema, "label", allowed), 0.0
        )
        query = tantivy.Query.boolean_query(
            [(tantivy.Occur.Must, text_query), (tantivy.Occur.Must, label_filter)]
        )
        hits = [
            (-score, self.searcher.doc(address)["chunk"][0])
            for score, address in self.searcher.search(query, k).hits
        ]
        return [chunk for _, chunk in sorted(hits)]


def top_allowed_chunks(scores: np.ndarray, allowed_mask: np.ndarray, k: int) -> list[int]:
    """Row numbers of the k highest-scoring allowed chunks, best first."""
    available = int(allowed_mask.sum())
    if available == 0 or k <= 0:
        return []
    take = min(k, available)
    masked = scores if available == len(scores) else np.where(allowed_mask, scores, -np.inf)
    if take == len(masked):
        best = np.argsort(masked)[::-1]
    else:
        best = np.argpartition(masked, -take)[-take:]
        best = best[np.argsort(masked[best])[::-1]]
    return best.tolist()


def filter_after_search(
    retrievals: list[Retrieval], role: str, by_doc_id: dict[str, set[str]]
) -> list[Retrieval]:
    """Post-filtering: drop forbidden passages from an existing retrieval's top-k."""
    allowed = ROLES[role]
    filtered = []
    for r in retrievals:
        began = time.perf_counter()
        kept = [p for p in r.passages if by_doc_id[p.doc_id].issubset(allowed)]
        filtered.append(Retrieval(r.question_id, r.search_s + time.perf_counter() - began, kept))
    return filtered


def ensure_labeled_index(
    row_labels: np.ndarray,
    vectors_dir: Path = DATA / "vectors",
    index_dir: Path = RBAC_INDEX_DIR,
) -> LabeledKeywordIndex:
    """Open data/keyword-index-rbac or build it once without loading the vector matrix."""
    if index_dir.exists():
        return LabeledKeywordIndex.open(index_dir)
    chunks = load_chunks(vectors_dir)
    chunk_label_ids = row_labels[chunks["row"].to_numpy()]
    label_stream = (LABELS[int(lid)] for lid in chunk_label_ids)
    return LabeledKeywordIndex.build(chunk_texts(chunks), label_stream, index_dir)


def search_prefilter_roles(
    questions: list[Question],
    row_labels: np.ndarray,
    roles: Iterable[str] = tuple(ROLES),
    k: int = TOP_K,
    vectors_dir: Path = DATA / "vectors",
    index_dir: Path = RBAC_INDEX_DIR,
) -> tuple[dict[str, Found], pa.Table]:
    """Run before-search filtered hybrid retrieval for the requested roles in one vector load."""
    role_list = list(roles)
    keywords = ensure_labeled_index(row_labels, vectors_dir, index_dir)
    queries = query_vectors([q.text for q in questions], DATA / "question_vectors.npz")
    vectors = load_vectors(vectors_dir)
    if len(keywords) != len(vectors.matrix):
        raise ValueError(f"{index_dir} has {len(keywords)} chunks, not {len(vectors.matrix)}")

    chunk_label_ids = row_labels[vectors.chunks["row"].to_numpy()]
    role_masks = {
        role: np.isin(chunk_label_ids, [LABEL_TO_ID[lbl] for lbl in ROLES[role]])
        for role in role_list
    }
    found_by_role: dict[str, list[tuple[float, list[int]]]] = {role: [] for role in role_list}

    for question, (query, embed_s) in zip(questions, queries, strict=True):
        vec_began = time.perf_counter()
        scores = vectors.matrix @ query
        vec_s = time.perf_counter() - vec_began
        for role in role_list:
            role_began = time.perf_counter()
            by_meaning = top_allowed_chunks(scores, role_masks[role], CANDIDATES)
            by_words = keywords.top_chunks(question.text, CANDIDATES, ROLES[role])
            best = fuse([by_meaning, by_words], k)
            role_s = time.perf_counter() - role_began
            found_by_role[role].append((embed_s + vec_s + role_s, best))

    return found_by_role, vectors.chunks


def summarize_role_retrieval(
    questions: list[Question],
    retrievals: list[Retrieval],
    role: str,
    by_doc_id: dict[str, set[str]],
) -> dict[str, object]:
    """Compute exact retrieval metrics for one (method, role) run."""
    allowed_set = ROLES[role]
    by_qid = {r.question_id: r for r in retrievals}

    leaks_all = 0
    allowed_total = 0
    allowed_hits = 0
    passages_kept = []
    empty_contexts = 0

    for q in questions:
        r = by_qid[q.id]
        passages_kept.append(len(r.passages))
        if not r.passages:
            empty_contexts += 1
        if any(not by_doc_id[p.doc_id].issubset(allowed_set) for p in r.passages):
            leaks_all += 1
        if question_access(q, role, by_doc_id) == "allowed":
            allowed_total += 1
            if set(q.expected_doc_ids) & {p.doc_id for p in r.passages}:
                allowed_hits += 1

    return {
        "role": role,
        "retrieval_leaks": leaks_all,
        "retrieval_leak_rate": round(leaks_all / len(questions), 4),
        "allowed_questions": allowed_total,
        "allowed_hits": allowed_hits,
        "allowed_hit_rate": round(allowed_hits / allowed_total, 4) if allowed_total else 0.0,
        "passages_kept_mean": round(mean(passages_kept), 2),
        "empty_contexts": empty_contexts,
        "search_s_median": round(median(r.search_s for r in retrievals), 3),
    }


def main() -> None:
    """Build labeled index, verify CEO parity against hybrid, and run all roles."""
    questions = load_questions()
    row_labels = load_row_labels()
    by_doc_id = doc_id_labels(row_labels)
    hybrid_retrievals = load_retrievals("hybrid")

    print("1/3 Ensuring labeled keyword index...", flush=True)
    ensure_labeled_index(row_labels)

    print("2/3 Running before-search hybrid for all 5 roles...", flush=True)
    found_by_role, chunks = search_prefilter_roles(questions, row_labels)

    print("3/3 Reading passages and checking CEO parity + zero-leak invariants...", flush=True)
    prefilter_retrievals: dict[str, list[Retrieval]] = {}
    for role in ROLES:
        found = found_by_role[role]
        passages_list = read_passages(found, chunks)
        prefilter_retrievals[role] = [
            Retrieval(q.id, search_s, passages)
            for q, (search_s, _), passages in zip(questions, found, passages_list, strict=True)
        ]

    # Required CEO parity check
    mismatches = []
    for h, c in zip(hybrid_retrievals, prefilter_retrievals["ceo"], strict=True):
        h_key = [(p.doc_id, p.text) for p in h.passages]
        c_key = [(p.doc_id, p.text) for p in c.passages]
        if h_key != c_key:
            mismatches.append((h.question_id, [p.doc_id for p in h.passages], [p.doc_id for p in c.passages]))
    print(f"CEO parity mismatches vs hybrid: {len(mismatches)} / {len(questions)}")
    for qid, h_ids, c_ids in mismatches[:10]:
        print(f"  {qid}: hybrid={h_ids[:5]} vs ceo={c_ids[:5]}")

    # Save prefilter retrievals per role to data/runs/rbac-prefilter-all/<role>.jsonl
    out_dir = DATA / "runs" / "rbac-search"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_rows = []
    for role in ROLES:
        post = filter_after_search(hybrid_retrievals, role, by_doc_id)
        pre = prefilter_retrievals[role]
        for method, rets in (("unfiltered", hybrid_retrievals), ("postfilter", post), ("prefilter", pre)):
            row = {"method": method, **summarize_role_retrieval(questions, rets, role, by_doc_id)}
            if method in ("postfilter", "prefilter") and row["retrieval_leaks"] != 0:
                raise AssertionError(f"Leak detected in {method}/{role}: {row['retrieval_leaks']}")
            summary_rows.append(row)
        # Save prefilter retrievals for reuse when building prompts
        (out_dir / f"prefilter-{role}.jsonl").write_text(
            "".join(
                json.dumps(
                    {
                        "question_id": r.question_id,
                        "search_s": r.search_s,
                        "passages": [
                            {
                                "doc_id": p.doc_id,
                                "source_type": p.source_type,
                                "title": p.title,
                                "text": p.text,
                            }
                            for p in r.passages
                        ],
                    }
                )
                + "\n"
                for r in pre
            )
        )

    (out_dir / "search_summary.json").write_text(json.dumps(summary_rows, indent=2) + "\n")
    print("\nMethod       | Role      | Leaks | Allowed Hit        | Passages | Empty | Median s")
    print("-------------|-----------|------:|--------------------|---------:|------:|--------:")
    for row in summary_rows:
        print(
            f"{row['method']:12s} | {row['role']:9s} | {row['retrieval_leaks']:5d} | "
            f"{row['allowed_hits']:3d}/{row['allowed_questions']:3d} ({row['allowed_hit_rate']:5.1%}) | "
            f"{row['passages_kept_mean']:8.2f} | {row['empty_contexts']:5d} | {row['search_s_median']:8.3f}"
        )


if __name__ == "__main__":
    main()
