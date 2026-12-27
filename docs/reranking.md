# Re-ranking: a careful second look at the shortlist

Finished 2026-12-24. Only the search changed; everything after it is the same as the
[baseline](baseline.md).

## What we did

The search first makes a shortlist of 50 passages instead of 10. A slower, more careful model
(`BAAI/bge-reranker-base`) then reads each one next to the question, and the best 10 go to the
answering model. We tried this on top of the baseline's search and on top of [hybrid](hybrid.md).

## What we found

| Measure | Baseline | Re-ranking | Hybrid | Hybrid + re-ranking |
|---|---:|---:|---:|---:|
| Right document found (of 470) | 47.0% (221) | 56.2% (264) | 70.2% (330) | **76.4% (359)** |
| Answers correct (of 500) | 16.0% (80) | 19.4% (97) | 27.4% (137) | 28.0% (140) |
| Key facts found (of 2,427) | 25.4% (617) | 30.9% (749) | 37.1% (901) | 39.3% (954) |
| Leaks | not part of this run | not part of this run | not part of this run | not part of this run |
| Search, median on the laptop | 0.30 s | 34.6 s | 0.42 s | 34.8 s |

**On top of hybrid, re-ranking finds more right documents but does not give clearly better answers.**
It found a right document for 29 more questions, yet only 3 more answers were correct: it got 38
right that hybrid got wrong and lost 35. The 0.6-point gap (95% range -2.8 to 4.0) is noise.

On its own it is 3.4 points above the baseline, which is also within our noise rule of about 5 points,
and 8.0 points below hybrid.

So hybrid alone is the better deal: about the same answers, without the re-ranker, which takes about
34 seconds a question on the laptop and 0.6 on a Colab L4.

## Can we trust the numbers?

The judge is the same for all four, and [judge.md](judge.md) says how far to trust it. It was checked by
an AI, not by a person. A real gain of a few points on top of hybrid could be too small for 500
questions to show. The right-document numbers do not depend on the judge.

The evidence is in [results/rerank/](../results/rerank/) and
[results/hybrid-rerank/](../results/hybrid-rerank/).
