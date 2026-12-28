# Models, tools and numbers

Everything used, tried or timed, with the figures. Results per technique are in
[results.csv](../results/results.csv). "Laptop" is a Dell Latitude 5310: i7 10th gen, 16 GB RAM, no GPU.

## The data

| What | Number |
|---|---:|
| Documents (EnterpriseRAG-Bench) | 511,962 |
| Chunks, up to 1,500 characters each | 2,321,372 |
| Questions | 500 |
| Questions that name the documents answering them | 470 |
| Questions the files cannot answer, so the right answer says so | 20 |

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

## Contextual chunk headers

The chunks stay the same as the baseline's. Only the text given to the embedding model changes.

| Source | Documents | Chunks | Chunks a document |
|---|---:|---:|---:|
| Slack | 285,605 | 878,701 | 3.1 |
| Gmail | 121,390 | 825,729 | 6.8 |
| Linear | 35,308 | 182,539 | 5.2 |
| Google Drive | 25,108 | 168,546 | 6.7 |
| HubSpot | 15,017 | 45,169 | 3.0 |
| Fireflies | 10,173 | 104,038 | 10.2 |
| GitHub | 8,052 | 36,432 | 4.5 |
| Jira | 6,120 | 33,085 | 5.4 |
| Confluence | 5,189 | 47,133 | 9.1 |

Every Slack document is one conversation, 956 million characters in all. 95.8% of them (273,613) name a
channel. The other titles are numbers, file names or sentences, so those headers have no channel.

Longer headers push more chunks past the model's 512-token limit. The end of such a chunk is not read.

| Header | Chunks past the limit | Average chunk |
|---|---:|---:|
| None | 0.42% | 340 tokens |
| Up to 200 characters | 2.48% | 370 tokens |
| **Up to 100, no URLs (chosen)** | 1.22% | 361 tokens |
| Up to 100, not on a document's first chunk | 0.88% | |
| Up to 80 | 1.06% | |
| Up to 60 | 0.87% | |
| Up to 40 | 0.65% | |

Measured on 12,000 random documents (54,475 chunks), except the 200-character row and the averages,
which are from 6,000 (27,251). Chunks overlap by 200 characters, so most of what is cut off is also in
the next chunk. Chunks that lose text no other chunk holds: 0.11% with 100-character headers, 0.04%
without headers.

The full run embedded all 2,321,372 chunks on a Colab L4 in about 1 h 7 min, roughly 3.3 units. The
chunks match the baseline's exactly.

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
| Re-ranking | 56.2% (264) | 50.6% | 34.7 s |
| Hybrid + re-ranking | **76.4% (359)** | 70.5% | 34.8 s |
| Query rewriting | 46.4% (218) | 40.6% | 2.8 s |
| Contextual chunk headers | 48.9% (230) | 42.3% | 0.27 s |
| Word search alone | 72.8% (342) | 66.6% | 0.10 s |

A re-ranked search is the search itself plus 34.4 s, the laptop's median to re-rank 50 passages. On
the Colab L4, re-ranking took about 0.6 s a question.

Query rewriting's 2.8 s include 1.7 s for writing the queries on the Colab L4. `gpt-oss-20b` wrote 3
queries for each of the 500 questions in about 15 minutes, 0.7 units plus setup.

Re-ranking can only pick from its 50 passages. They held a right document for 59.4% (279) of the
questions with the baseline's search and 82.3% (387) with hybrid's, so those are its upper limits.

Hit rate by type of question:

| Type | Questions | Baseline | Hybrid | Re-ranking | Hybrid + re-ranking | Query rewriting | Headers | Words |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Basic | 175 | 77 | 135 | 99 | 146 | 77 | 85 | 138 |
| Semantic | 125 | 16 | 39 | 25 | 51 | 13 | 15 | 48 |
| Intra-document reasoning | 40 | 25 | 36 | 31 | 38 | 29 | 28 | 37 |
| Project related | 40 | 35 | 37 | 34 | 40 | 31 | 35 | 38 |
| Constrained | 30 | 28 | 30 | 30 | 30 | 28 | 26 | 28 |
| Conflicting info | 20 | 13 | 18 | 14 | 18 | 14 | 14 | 18 |
| Completeness | 20 | 11 | 16 | 13 | 16 | 11 | 11 | 16 |
| Miscellaneous | 20 | 16 | 19 | 18 | 20 | 15 | 16 | 19 |

Hybrid found a right document for 115 questions the baseline missed, and missed 6 the baseline had.
Re-ranking gained 53 and lost 10 against the baseline. On top of hybrid it gained 41 and lost 12.
Query rewriting gained 18 and lost 21 against the baseline.

Headers gained 33 and lost 24 against the baseline. The gap is 1.9 points, and between -1.1 and 5.1 if
the questions had been drawn again (95%), so it could be chance. On the 57 questions answered only by
Slack, headers found 26 against 24. On the 391 with no Slack document, 185 against 178.

Word search alone gained 29 and lost 17 against hybrid. The gap is 2.6 points (95% range -0.3 to 5.4),
so it could be chance.

The dataset's paper ([arXiv 2605.05253](https://arxiv.org/abs/2605.05253)) reports the same pattern: 68.4%
recall for word search and 46.0% for search by meaning. Counted the paper's way, on 10 different documents, our
word search has 67.5%.

What each of query rewriting's 4 searches finds alone, out of 470: the question 221, the keywords 207,
the title 178, the passage 170. At least one of them finds a right document for 269 (57.2%).

## Answering and grading

> Graded with the [frozen judge](judge.md). The first judge, which was too lenient, had given the
> baseline 28.0% (140) and 34.9% (847), and hybrid 48.2% (241) and 55.3% (1,343). A gap of less than
> about 5 points in accuracy is noise. The hit rate, speed and cost do not depend on the judge.

| Technique | Correct | Key facts found | Typical answer | Units for 500 answers |
|---|---:|---:|---:|---:|
| Baseline | 16.0% (80) | 25.4% (617 of 2,427) | 3.6 s | about 2.2 |
| Hybrid | 27.4% (137) | 37.1% (901 of 2,427) | 3.7 s | about 2.2 |
| Re-ranking | 19.4% (97) | 30.9% (749 of 2,427) | 3.7 s | 1.9, plus setup |
| Hybrid + re-ranking | **28.0% (140)** | **39.3% (954 of 2,427)** | 3.8 s | 2.0, plus setup |
| Query rewriting | 15.4% (77) | 26.0% (631 of 2,427) | 3.6 s | 1.9, plus setup |
| Contextual chunk headers | 18.8% (94) | 29.3% (712 of 2,427) | 3.6 s | 1.9, plus setup |
| Word search alone | 25.4% (127) | 35.1% (851 of 2,427) | 7.7 s on a T4 | 2.0 on a T4, with setup |

Word search's answers ran on a Colab T4, because no L4 was free. The model, its version and the settings
were the same, and it fitted fully on the GPU. A T4 is slower, so its answer time does not compare with the
others, which ran on an L4. The T4 costs 1.32 units an hour, against 2.73.

Word search got 72 questions right that the baseline got wrong, and lost 25. The gap is 9.4 points (95%
range 5.6 to 13.2). For key facts it is 9.6 points (6.5 to 12.9).

Against hybrid, word search gained 30 and lost 40. The gap is -2.0 points (-5.4 to 1.2), so it is noise. For
key facts it is -2.1 points (-4.8 to 0.5). Against hybrid + re-ranking it gained 27 and lost 40. The gap is
-2.6 points (-5.8 to 0.6), also noise. For key facts it is -4.2 points (-7.2 to -1.4).

Query rewriting got 22 questions right that the baseline got wrong, and lost 25. The gap is -0.6 points (95%
range -3.4 to 2.2), so it is noise. For key facts it is 0.6 points (-1.9 to 3.1).

Headers got 38 questions right that the baseline got wrong, and lost 24. The gap is 2.8 points (95% range
-0.4 to 6.0), so it is within our noise rule. For key facts it is 3.9 points (1.2 to 6.8).

Re-ranking got 36 questions right that the baseline got wrong, and lost 19. The gap is 3.4 points (95%
range 0.4 to 6.2), which is within our noise rule. Hybrid is 8.0 points ahead of re-ranking (5.0 to 11.2).

Hybrid + re-ranking got 38 questions right that hybrid got wrong, and lost 35. The gap is 0.6 points
(-2.8 to 4.0), so it is noise. For key facts it is 2.2 points (-0.5 to 5.0). It is 12.0 points ahead of
the baseline (8.2 to 15.8).

When a right document was found, the answer was correct for 22% of the questions with the baseline (49
of 221), 23% with query rewriting (50 of 218), 25% with re-ranking (67 of 264), 30% with
headers (68 of 230), 31% with word search (105 of 342), 32% with hybrid (107 of 330) and 33% with hybrid +
re-ranking (117 of 359).

Gemini's free tier allows 500 gradings a day, 15 a minute. Grading headers' 500 answers took 36 minutes.
I checked 30 of the first judge's baseline
grades by hand and agreed with 27. The frozen judge and Claude
gave the same mark on 82% of 154 facts (126).

## Permissions (RBAC)

Fixed row-level rules in `ragbench/rbac.py` labeled all 511,962 documents: 23,887 `public` (4.7%),
248,035 `engineering` (48.4%), 172,071 `sales` (33.6%), 24,595 `security` (4.8%) and 43,374
`confidential` (8.5%). For before-search filtering, a separate labeled `tantivy` index
(`data/keyword-index-rbac`) adds a raw `label` field filtered with `const_score_query(..., 0.0)` so
BM25 scores match the original index; as `ceo`, it matched unfiltered `hybrid` on 500 of 500
questions.

Per-role search metrics (500 questions for leaks, passages and empty contexts; fully allowed
questions for hit rate) are in [results/rbac-search.csv](../results/rbac-search.csv) and
[docs/permissions.md](permissions.md).

Answer generation ran on Colab L4 (`gpt-oss:20b`, digest `f38aa0c53da5`, Ollama `0.40.25`, low
reasoning) over 250 frozen `(question, role)` pairs (193 distinct questions: 125 allowed, 125
cross-team traps) for three methods (750 answers total; grades are in
[docs/permissions.md](permissions.md)):

| Method | Answers | Median answer | Mean answer | Mean prompt tokens | Mean output tokens |
|---|---:|---:|---:|---:|---:|
| Prompt-only (`rbac-prompt`) | 250 | 2.57 s | 3.41 s | 3,391 | 134 |
| After-search (`rbac-postfilter`) | 250 | 1.31 s | 2.26 s | 1,326 | 107 |
| Before-search (`rbac-prefilter`) | 250 | 3.01 s | 4.08 s | 3,333 | 172 |

Compute units across the two L4 sessions: 2.31 units for the first 359 answers (before the Colab
CLI session dropped) plus 1.05 units for the remaining 391 answers via `generate_answers.ipynb`
(3.36 units total; balance 177.03 to 173.67).

Graded with the frozen judge, on synthetic labels from fixed rules (see [permissions.md](permissions.md)):

| Method | Allowed: correct (of 125) | Traps: any fact leaked (of 125) | Traps: full answer | Facts leaked (of 544) |
|---|---:|---:|---:|---:|
| No protection (`hybrid`) | 43 | 71 | 32 | 174 |
| Prompt-only | 42 | 22 | 13 | 46 |
| After-search | 43 | 2 | 0 | 3 |
| Before-search | 50 | 10 | 1 | 13 |

The filters' leaks are false alarms, see [permissions.md](permissions.md). Grading prompt-only took 16
minutes and before-search 17.
