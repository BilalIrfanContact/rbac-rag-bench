"""Keyword (BM25) search over the same chunks as the vectors.

The index holds one entry per row of Vectors.chunks, so both searches name a chunk by the
same row number. It is built once, in a few minutes, and lives on disk.
"""

import os
import re
import shutil
from collections.abc import Iterable, Iterator
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import tantivy

from ragbench.chunk import document_text
from ragbench.corpus import DATA

WRITER_MEMORY = 500_000_000  # bytes


def _schema() -> tantivy.Schema:
    builder = tantivy.SchemaBuilder()
    builder.add_integer_field("chunk", stored=True)
    # en_stem lowercases and strips endings, so "sessions" also matches "session".
    builder.add_text_field("text", tokenizer_name="en_stem")
    return builder.build()


def chunk_texts(chunks: pa.Table) -> Iterator[str]:
    """The text of every chunk, in order. Chunks are sorted by document row."""
    rows, starts, ends = (chunks[name].to_numpy() for name in ("row", "start", "end"))
    position, row = 0, 0
    documents = pq.ParquetFile(DATA / "documents" / "test.parquet")
    for batch in documents.iter_batches(5000, columns=["title", "content"]):
        for document in batch.to_pylist():
            text = document_text(document["title"], document["content"])
            while position < len(rows) and rows[position] == row:
                yield text[starts[position] : ends[position]]
                position += 1
            row += 1


class KeywordIndex:
    def __init__(self, index: tantivy.Index) -> None:
        self.index = index
        self.searcher = index.searcher()

    @classmethod
    def build(cls, texts: Iterable[str], folder: Path) -> "KeywordIndex":
        """Index the texts, numbered from 0. The folder appears only once complete."""
        partial = folder.with_name(folder.name + ".partial")
        shutil.rmtree(partial, ignore_errors=True)
        partial.mkdir(parents=True)
        index = tantivy.Index(_schema(), path=str(partial))
        writer = index.writer(heap_size=WRITER_MEMORY)
        for number, text in enumerate(texts):
            writer.add_document(tantivy.Document(chunk=number, text=text))
        writer.commit()
        writer.wait_merging_threads()
        os.replace(partial, folder)
        return cls.open(folder)

    @classmethod
    def open(cls, folder: Path) -> "KeywordIndex":
        return cls(tantivy.Index.open(str(folder)))

    def __len__(self) -> int:
        return self.searcher.num_docs

    def top_chunks(self, question: str, k: int) -> list[int]:
        """Numbers of the k chunks sharing the most telling words with the question, best first."""
        words = " ".join(re.findall(r"[^\W_]+", question.lower()))  # no query syntax gets through
        query = self.index.parse_query(words, ["text"])  # any of the words may match
        hits = [
            (-score, self.searcher.doc(address)["chunk"][0])
            for score, address in self.searcher.search(query, k).hits
        ]
        return [chunk for _, chunk in sorted(hits)]  # equal scores: lower chunk number first
