# rbac-rag-bench

**Can AI search 500K company documents, and keep the secret ones secret?**

I tested seven retrieval techniques and four ways to enforce role-based access control (RBAC) on the same
511,962 documents, and measured what each one gets right, what it leaks and how long it takes.

[![The opening of the results page: "Can AI search 500K documents?"](docs/images/opening.png)](https://bilalirfancontact.github.io/rbac-rag-bench/)

**[Play with the results](https://bilalirfancontact.github.io/rbac-rag-bench/)**: an interactive page where every bead is one question.

## What I found

**1. Matching exact words made the big difference.** Vector search got 16.0% right, keyword search 25.4%, and
hybrid search, which uses both, 27.4%. The gap between the last two can be chance, and all three take under half
a second on a laptop. Adding a re-ranker to hybrid search found more of the right documents but gave no clear
gain in accuracy, and made a search about 80 times slower without a GPU.

| Technique | Retrieval hit (top 10), of 470 | Accuracy, of 500 | Typical search on a laptop |
|---|---:|---:|---:|
| Vector search (embeddings) | 47.0% | 16.0% | 0.30 s |
| Keyword search (BM25) | 72.8% | 25.4% | 0.10 s |
| **Hybrid search (BM25 + vectors)** | **70.2%** | **27.4%** | **0.42 s** |
| Re-ranking (cross-encoder) | 56.2% | 19.4% | 34.7 s |
| Hybrid + re-ranking | 76.4% | 28.0% | 34.8 s |
| Query rewriting | 46.4% | 15.4% | 2.8 s |
| Contextual headers | 48.9% | 18.8% | 0.27 s |
| Agentic RAG | coming soon | | |

Accuracy gaps under about 5 points can be chance. Re-ranking takes about 0.6 s on an L4 GPU, and query
rewriting's time includes 1.7 s on one.

![Hybrid search: each bead is one question, pale when the AI answered it right](docs/images/hybrid-search.png)

**2. Finding the document is not the same as answering.** Even the best search found a right document for
76.4% of the questions that have one, but only 28.0% of all answers were right.

**3. Telling the AI to keep a secret is not access control.** I ran 250 tests. In 125 of
them the person was allowed to know the answer, and in the other 125 they weren't. Without protection, 71 of
those 125 forbidden answers gave something away. With instructions in the prompt, 22 still did. Filtering by
role in code kept every forbidden document away from the AI.

| Protection | Data leaks, of 125 | Forbidden documents shown to the AI | Accuracy when allowed, of 125 |
|---|---:|---:|---:|
| None | 71 (56.8%) | yes | 34.4% |
| Prompt-based control | 22 (17.6%) | yes | 33.6% |
| Post-filtering (after the search) | 0* | none | 34.4% |
| Pre-filtering (before the search) | 0* | none | 40.0% |

*The judge flagged 2 and 10 answers here. A review of all 12 by an LLM found only false alarms, such as a
similar fact in a document the person may open. The first
two counts may hold a few false alarms too. The gaps in accuracy can be chance.

**I would use pre-filtering.** It always left ten chunks to read, while post-filtering left none in 91 of the
250 tests.

![Data leaks for each way to enforce access control](docs/images/access-control.png)

## How I tested it

1. **Data:** [EnterpriseRAG-Bench](https://huggingface.co/datasets/onyx-dot-app/EnterpriseRAG-Bench), a made-up
   company's documents with 500 questions, cut into 2,321,372 chunks.
2. **Embed**, on a Colab L4: `bge-small-en-v1.5`, about one hour.
3. **Search and filter**, on a laptop without a GPU: exact vector search, BM25 with `tantivy`, merged with
   reciprocal rank fusion.
4. **Answer**, on a Colab L4, or a T4 for keyword search: `gpt-oss-20b` reads the 10 best chunks. The same
   model and settings every time.
5. **Grade:** Gemini 3.5 Flash-Lite has to quote the words that prove each key fact, and a script checks that
   the quote is really in the answer. An answer is right only if every fact passes.

For access control, every document got one of five labels, and five roles may open different ones. The 250
tests, 125 allowed and 125 not, were fixed before the protected answers were written.

## Design choices and limits

- **An LLM judge that has to show its evidence.** I replaced my first judge after finding it too lenient, then
  froze the new one so that every technique is marked the same way. It matches a second LLM on 82% of 154
  facts. It is strict on long lists, so read accuracy as a comparison between techniques, not an exact share.
- **Synthetic access labels.** The dataset has no permissions, so I added them with fixed rules, frozen before
  any search. A document that fits no rule is confidential.
- **One dataset, one company.** The order of the techniques may differ on other documents.

## Coming next

Neither of these is built yet.

- **"View as" live demo:** ask your own question on the results page, then switch who is asking, from intern to
  CEO, and see how the answer changes with what that person may open.
- **Agentic RAG:** the AI gets search as a tool, decides what to look for and can search again before it answers.
  I'll test it on the same questions, with the access filter inside the search tool, so it can't see a forbidden
  document.

## Read more

- [docs/numbers.md](docs/numbers.md): every model, setting, time and result, with the ranges
- [docs/permissions.md](docs/permissions.md): the labels, the roles and the access-control results
- [docs/judge.md](docs/judge.md): how answers are graded, and how far to trust it
- [docs/lessons.md](docs/lessons.md): what went wrong, and what I changed
