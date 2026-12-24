"""Embed the corpus into resumable part files, and load them back.

Colab calls embed_corpus() with a GPU encoder and a Google Drive folder. The laptop calls
load_vectors() on a downloaded copy of that folder. A part holds the chunks of a fixed range
of documents and appears only once complete, so rerunning skips what is already saved.
"""

import json
import os
import shutil
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ragbench.chunk import OVERLAP, SIZE, chunk_header, chunk_spans, document_text

MODEL = "BAAI/bge-small-en-v1.5"
MODEL_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
DIMENSIONS = 384
PART_DOCUMENTS = 10_000

# Takes chunk texts, returns one normalised vector per text.
Encoder = Callable[[list[str]], np.ndarray]


@dataclass(frozen=True)
class Vectors:
    """Row i of every column describes the same chunk."""

    chunks: pa.Table  # row (in the documents table), doc_id, start, end
    matrix: np.ndarray  # float32, shape (chunks, DIMENSIONS)


def embed_corpus(
    documents: pa.Table,
    out: Path,
    encode: Encoder,
    *,
    headers: bool = False,
    part_documents: int = PART_DOCUMENTS,
) -> None:
    """Write the missing parts for a table with doc_id, source_type, title and content columns.

    With headers, each chunk is embedded behind its document's header. The chunks themselves
    stay the same, so row i means the same chunk with or without headers.
    """
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "model": MODEL,
        "model_revision": MODEL_REVISION,
        "chunk_size": SIZE,
        "chunk_overlap": OVERLAP,
        "documents": documents.num_rows,
        "part_documents": part_documents,
    }
    if headers:  # left out otherwise, to match the manifest of the first vectors
        manifest["headers"] = True
    manifest_path = out / "manifest.json"
    if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
        raise ValueError(f"{out} holds vectors made with other settings; use another folder")
    manifest_path.write_text(json.dumps(manifest, indent=2))

    starts = range(0, documents.num_rows, part_documents)
    for number, first in enumerate(starts):
        path = out / f"part-{number:05}.parquet"
        if _is_complete(path):
            continue
        began = time.perf_counter()
        count = _write_part(path, documents.slice(first, part_documents), first, encode, headers)
        seconds = time.perf_counter() - began
        print(f"part {number + 1}/{len(starts)}: {count} chunks in {seconds:.0f}s", flush=True)


def load_vectors(folder: Path) -> Vectors:
    """Read every part. Fails if the run that made them did not finish."""
    manifest = json.loads((folder / "manifest.json").read_text())
    if (manifest["model"], manifest["model_revision"]) != (MODEL, MODEL_REVISION):
        raise ValueError(f"{folder} was embedded with a different model")
    count = -(-manifest["documents"] // manifest["part_documents"])
    paths = [folder / f"part-{number:05}.parquet" for number in range(count)]
    missing = [path.name for path in paths if not _is_complete(path)]
    if missing:
        raise ValueError(f"{len(missing)} of {count} parts are missing, first {missing[0]}")

    # Fill one preallocated matrix, so the full corpus never exists twice in memory.
    matrix = np.empty((sum(pq.read_metadata(p).num_rows for p in paths), DIMENSIONS), np.float32)
    tables: list[pa.Table] = []
    filled = 0
    for path in paths:
        table = pq.read_table(path)
        flat = table["vector"].combine_chunks().flatten().to_numpy(zero_copy_only=False)
        matrix[filled : filled + table.num_rows] = flat.reshape(-1, DIMENSIONS)
        filled += table.num_rows
        tables.append(table.drop_columns("vector"))
    return Vectors(pa.concat_tables(tables), matrix)


def load_chunks(folder: Path) -> pa.Table:
    """Only the chunks, without their vectors, for a search that does not use them."""
    columns = ["row", "doc_id", "start", "end"]
    return pa.concat_tables(
        [pq.read_table(path, columns=columns) for path in sorted(folder.glob("part-*.parquet"))]
    )


def _is_complete(path: Path) -> bool:
    """A file cut off by a dropped session has no readable footer."""
    try:
        pq.read_metadata(path)
    except (FileNotFoundError, pa.ArrowInvalid):
        return False
    return True


def embedded_texts(document: dict[str, str], headers: bool) -> list[str]:
    """What the model reads for each chunk of a document."""
    text = document_text(document["title"], document["content"])
    prefix = ""
    if headers:
        header = chunk_header(document["source_type"], document["title"], document["content"])
        prefix = f"{header}\n\n"
    return [prefix + text[start:end] for start, end in chunk_spans(text)]


def _write_part(
    path: Path, documents: pa.Table, first_row: int, encode: Encoder, headers: bool
) -> int:
    rows: list[int] = []
    doc_ids: list[str] = []
    spans: list[tuple[int, int]] = []
    texts: list[str] = []
    for row, document in enumerate(documents.to_pylist(), start=first_row):
        text = document_text(document["title"], document["content"])
        for start, end in chunk_spans(text):
            rows.append(row)
            doc_ids.append(document["doc_id"])
            spans.append((start, end))
        texts += embedded_texts(document, headers)

    vectors = np.ascontiguousarray(encode(texts), dtype=np.float16)  # half the size on Drive
    if vectors.shape != (len(texts), DIMENSIONS):
        raise ValueError(f"encoder returned {vectors.shape} for {len(texts)} chunks")
    table = pa.table(
        {
            "row": pa.array(rows, pa.int32()),
            "doc_id": doc_ids,
            "start": pa.array([start for start, _ in spans], pa.int32()),
            "end": pa.array([end for _, end in spans], pa.int32()),
            "vector": pa.FixedSizeListArray.from_arrays(pa.array(vectors.ravel()), DIMENSIONS),
        }
    )
    # Build on local disk, copy next to the target, then rename: Drive never shows a half part.
    with tempfile.TemporaryDirectory() as scratch:
        local = Path(scratch) / path.name
        pq.write_table(table, local)
        partial = path.with_suffix(".tmp")
        shutil.copy(local, partial)
        os.replace(partial, path)
    return len(texts)
