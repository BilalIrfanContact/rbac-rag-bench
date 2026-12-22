# Hybrid: keyword search plus vector search

Finished 2026-12-22. Only the search changed; everything after it is the same as the
[baseline](baseline.md).

> **Being regraded (2026-12-23).** The accuracy and key-fact numbers here come from the first judge,
> which was too lenient. They will be replaced with the [frozen judge](judge.md)'s. The hit rate,
> speed and cost do not depend on the judge.

## What we did

Vector search finds passages that mean something similar. Keyword search (BM25) finds passages that
share the question's exact words, such as product names and error codes. Each gave its best 100
passages, and reciprocal rank fusion joined the two lists: a passage near the top of either list, or
on both, ends up high. The model got the best 10. No setting was tuned on the results.

## What we found

| Measure | Baseline | Hybrid |
|---|---:|---:|
| Right document found (hit rate, 470 questions that name one) | 47.0% | **70.2%** |
| Answers correct | 28.0% (140 of 500) | **48.2% (241 of 500)** |
| Key facts found (of 2,427) | 34.9% (847) | **55.3% (1,343)** |
| Leaks | not measured yet | not measured yet |
| Search, median | 0.30 s | 0.42 s |
| Answer, median | 3.6 s | 3.7 s |
| Colab units per 1,000 answers | 3.8 | 4.0 |

For about a tenth of a second more per search, 101 more questions were answered correctly. Hybrid
got 114 right that the baseline got wrong, and lost 13.

Better search did more than find documents. When a right document was found, 62% of the answers were
correct (206 of 330), against 49% for the baseline.

"Semantic" questions, worded differently from the document, are still the weak spot: 33 of 125
correct, up from 12.

## Can we trust the numbers?

The judge is the same model with the same instructions as for the baseline. I have not hand-checked
hybrid's grades yet. One answer (`qst_0046`) is empty and one (`qst_0443`) was cut off, both at the
answer length limit; they were graded as they are.

The answers, grades and retrieved document ids are in [results/hybrid/](../results/hybrid/), and the
full row is in [results/results.csv](../results/results.csv).
