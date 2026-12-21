"""Cut the 512k documents down to a sample a laptop can embed: data/corpus.parquet.

The sample holds every document that answers a question, plus random other documents
as distractors. The fixed seed makes it the same on every run.
"""

import random
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

SIZE = 10_000
SEED = 0
DATA = Path(__file__).resolve().parent.parent / "data"
SOURCE = DATA / "enterprise-rag-bench" / "data"

questions = pq.read_table(SOURCE / "questions" / "test.parquet", columns=["expected_doc_ids"])
answering = {doc for docs in questions["expected_doc_ids"].to_pylist() for doc in docs or []}

documents = pq.ParquetFile(SOURCE / "documents" / "test.parquet")
doc_ids = documents.read(columns=["doc_id"])["doc_id"].to_pylist()
# A few ids are shared by two documents. Both rows are kept: one question relies on that.
keep = [row for row, doc in enumerate(doc_ids) if doc in answering]
others = [row for row, doc in enumerate(doc_ids) if doc not in answering]
chosen = pa.array(sorted(keep + random.Random(SEED).sample(others, SIZE - len(keep))))

# Filter batch by batch so the full 512k documents are never in memory at once.
batches: list[pa.RecordBatch] = []
start = 0
for batch in documents.iter_batches(batch_size=5000):
    rows = pa.array(range(start, start + batch.num_rows))
    batches.append(batch.filter(pc.is_in(rows, value_set=chosen)))
    start += batch.num_rows

corpus = pa.Table.from_batches(batches)
pq.write_table(corpus, DATA / "corpus.parquet")
characters = pc.sum(pc.utf8_length(corpus["content"])).as_py()
print(f"{corpus.num_rows} documents ({len(keep)} answering), {characters / 1e6:.0f}M characters")
