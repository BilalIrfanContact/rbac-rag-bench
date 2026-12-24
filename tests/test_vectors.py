from pathlib import Path

import numpy as np
import pyarrow as pa
import pytest

from ragbench.chunk import chunk_spans, document_text
from ragbench.vectors import DIMENSIONS, embed_corpus, load_vectors

LONG = "A paragraph about deployments.\n\n" * 200
DOCUMENTS = pa.table(
    {
        "doc_id": ["a", "b", "c"],
        "source_type": ["jira", "jira", "jira"],
        "title": ["One", "Two", "Three"],
        "content": [LONG, "Hi", LONG],
    }
)


def fake_encode(texts: list[str]) -> np.ndarray:
    """Each vector carries its text's length, so it can be matched back to its chunk."""
    return np.array([np.full(DIMENSIONS, len(text)) for text in texts], dtype=np.float32)


def test_dropped_run_resumes_and_loads_in_order(tmp_path: Path):
    calls = []

    def drops_on_second_part(texts: list[str]) -> np.ndarray:
        calls.append(len(texts))
        if len(calls) == 2:
            raise ConnectionError("session dropped")
        return fake_encode(texts)

    with pytest.raises(ConnectionError):
        embed_corpus(DOCUMENTS, tmp_path, drops_on_second_part, part_documents=1)
    with pytest.raises(ValueError, match="2 of 3 parts are missing"):
        load_vectors(tmp_path)

    resumed: list[str] = []
    embed_corpus(DOCUMENTS, tmp_path, lambda t: resumed.extend(t) or fake_encode(t), part_documents=1)
    assert len(resumed) == len(chunk_spans(document_text("Two", "Hi"))) + len(
        chunk_spans(document_text("Three", LONG))
    )
    loaded = load_vectors(tmp_path)

    texts = [document_text(d["title"], d["content"]) for d in DOCUMENTS.to_pylist()]
    for chunk, vector in zip(loaded.chunks.to_pylist(), loaded.matrix, strict=True):
        assert chunk["doc_id"] == "abc"[chunk["row"]]
        assert vector[0] == len(texts[chunk["row"]][chunk["start"] : chunk["end"]])
    assert loaded.chunks["row"].to_pylist() == sorted(loaded.chunks["row"].to_pylist())


def test_headers_change_what_is_embedded_but_not_the_chunks(tmp_path: Path):
    seen: dict[bool, list[str]] = {False: [], True: []}
    for headers, texts in seen.items():
        out = tmp_path / str(headers)
        embed_corpus(
            DOCUMENTS, out, lambda t: texts.extend(t) or fake_encode(t), headers=headers
        )
    assert load_vectors(tmp_path / "True").chunks == load_vectors(tmp_path / "False").chunks

    first = len(chunk_spans(document_text("One", LONG)))
    titles = ["One"] * first + ["Two"] + ["Three"] * first
    assert seen[True] == [
        f"jira: {title}\n\n{text}" for title, text in zip(titles, seen[False], strict=True)
    ]

    with pytest.raises(ValueError, match="other settings"):
        embed_corpus(DOCUMENTS, tmp_path / "False", fake_encode, headers=True)
