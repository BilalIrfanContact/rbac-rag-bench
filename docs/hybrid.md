# Hybrid: keyword search plus vector search

Finished 2026-12-22. Only the search changed; everything after it is the same as the
[baseline](baseline.md).

> Graded with the [frozen judge](judge.md) on 2026-12-23. The first judge was too lenient and had
> given 48.2% correct and 55.3% of key facts. A gap of less than about 5 points in accuracy between
> two techniques is noise. The hit rate, speed and cost do not depend on the judge.

## What we did

Vector search finds passages that mean something similar. Keyword search (BM25) finds passages that
share the question's exact words, such as product names and error codes. Each gave its best 100
passages, and reciprocal rank fusion joined the two lists: a passage near the top of either list, or
on both, ends up high. The model got the best 10. No setting was tuned on the results.

## What we found

| Measure | Baseline | Hybrid |
|---|---:|---:|
| Right document found (hit rate, 470 questions that name one) | 47.0% | **70.2%** |
| Answers correct | 16.0% (80 of 500) | **27.4% (137 of 500)** |
| Key facts found (of 2,427) | 25.4% (617) | **37.1% (901)** |
| Leaks | not part of this run | measured later, see [permissions.md](permissions.md) |
| Search, median | 0.30 s | 0.42 s |
| Answer, median | 3.6 s | 3.7 s |
| Colab units per 1,000 answers | 3.8 | 4.0 |

For about a tenth of a second more per search, 57 more questions were answered correctly. Hybrid
got 71 right that the baseline got wrong, and lost 14. The gap of 11.4 points is well above noise.

Better search did more than find documents. When a right document was found, 32% of the answers were
correct (107 of 330), against 22% for the baseline.

"Semantic" questions, worded differently from the document, are still the weak spot: 14 of 125
correct, up from 5.

## Can we trust the numbers?

The judge is the same model with the same instructions as for the baseline. How far it can be trusted
is in [judge.md](judge.md). One answer (`qst_0046`) is empty and one (`qst_0443`) was cut off, both at the
answer length limit; they were graded as they are.

The answers, grades and retrieved document ids are in [results/hybrid/](../results/hybrid/), and the
full row is in [results/results.csv](../results/results.csv).
