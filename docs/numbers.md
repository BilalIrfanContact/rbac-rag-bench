# Models, tools and numbers

Everything we used, tried or timed, with the figures, kept for the write-up. Results per technique
are in [results.csv](../results/results.csv), and the reasons behind choices are in
[decisions.md](decisions.md). "Laptop" is a Dell Latitude 5310: i7 10th gen, 16 GB RAM, no GPU.

## The data

| What | Number |
|---|---:|
| Documents (EnterpriseRAG-Bench) | 511,962 |
| Chunks, up to 1,500 characters each | 2,321,372 |
| Questions | 500 |
| Questions that name the documents answering them | 470 |

## Models in use

| Job | Model | Runs on |
|---|---|---|
| Embedding documents | `BAAI/bge-small-en-v1.5` (384 numbers per chunk) | Colab, once |
| Embedding questions | the same model | Laptop, once |
| Re-ranking | `BAAI/bge-reranker-base` | Colab L4 |
| Answering | `gpt-oss-20b`, Ollama 0.40.25, digest `f38aa0c53da5`, low reasoning effort | Colab L4 |
| Grading | `gemini-3.5-flash-lite` | Google's free tier |

## Embedding the documents

Timed on 5,005 chunks, then projected to all of them.

| Machine | Chunks a second | Full run | Units an hour | Units |
|---|---:|---:|---:|---:|
| Laptop | about 5 | about 6 days | | |
| Colab T4 | 289 | 2.23 h | 1.32 | about 2.9 |
| **Colab L4 (used)** | 638 | 1.01 h | 2.73 | about 2.8 |

The real run, with the timing tests, took 2.95 units. A G4 was asked for twice and not available.

## Keyword search tool

Speed test on the first 40,000 documents (301,194 chunks, 13% of the corpus). Nothing here measures
how good the results are.

| Tool | Time to build | Peak memory | Typical search | Slowest search |
|---|---:|---:|---:|---:|
| SQLite FTS5, all words | 17 s | | 1.03 s | 1.66 s |
| SQLite FTS5, filler words dropped | 17 s | | 0.54 s | 0.79 s |
| `bm25s` 0.3.17 | 60 s | 4.2 GB | 0.004 s | 0.425 s |
| **`tantivy` 0.27.0 (used)** | 12 s | 2.1 GB | 0.011 s | 0.024 s |

SQLite was timed on 20 questions, the other two on 42. SQLite was too slow, and `bm25s` would have
needed more memory than the laptop has. On the full corpus the `tantivy` index takes 830 MB of disk.

## Re-ranking model

Time to re-rank 50 passages for one question on the laptop.

| Model | Median | Range | Questions timed | All 500, projected |
|---|---:|---:|---:|---:|
| `cross-encoder/ms-marco-MiniLM-L6-v2` | 3.7 s | 3.0 to 4.2 s | 5 | about 0.5 h |
| `BAAI/bge-reranker-base` | 34.4 s | 24.0 to 53.1 s | 20 | about 5.0 h |

The laptop was doing other light work during part of the second model's timing, so its figure may be
a little high.
I wanted the bigger model and it is too slow on the laptop, so re-ranking runs on Colab. The two
models' ranking quality was not compared.

## Search, per technique

Hit rate is the share of the 470 questions with a right document in the 10 passages. Recall is the
average share of each question's right documents that were found. Times are on the laptop.

| Technique | Hit rate | Recall | Typical search |
|---|---:|---:|---:|
| Baseline | 47.0% (221) | 40.3% | 0.30 s |
| Hybrid | 70.2% (330) | 63.9% | 0.42 s |

Hit rate by type of question:

| Type | Questions | Baseline | Hybrid |
|---|---:|---:|---:|
| Basic | 175 | 77 | 135 |
| Semantic | 125 | 16 | 39 |
| Intra-document reasoning | 40 | 25 | 36 |
| Project related | 40 | 35 | 37 |
| Constrained | 30 | 28 | 30 |
| Conflicting info | 20 | 13 | 18 |
| Completeness | 20 | 11 | 16 |
| Miscellaneous | 20 | 16 | 19 |

Hybrid found a right document for 115 questions the baseline missed, and missed 6 the baseline had.

## Answering and grading

| Technique | Correct | Key facts found | Typical answer | Units for 500 answers |
|---|---:|---:|---:|---:|
| Baseline | 28.0% (140) | 34.9% (847 of 2,427) | 3.6 s | about 2.2 |

Gemini's free tier allows 500 gradings a day, 15 a minute. I checked 30 of the baseline's grades by
hand and agreed with 27.
