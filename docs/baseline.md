# Baseline: plain vector search

Finished 2026-12-22. Every later technique is compared with this one.

> **Being regraded (2026-12-23).** The accuracy and key-fact numbers here come from the first judge,
> which was too lenient. They will be replaced with the [frozen judge](judge.md)'s. The hit rate,
> speed and cost do not depend on the judge.

## What we did

The laptop turned each of the 500 questions into a vector and took the 10 most similar chunks out
of 2,321,372. `gpt-oss-20b`, on a Colab L4, answered from those 10 chunks alone. Gemini 3.5
Flash-Lite then compared each answer with the dataset's reference answer and its key facts.

## What we found

| Measure | Result |
|---|---|
| Right document found (hit rate, 470 questions that name one) | 47.0% |
| Answers correct | 28.0% (140 of 500) |
| Key facts found | 34.9% (847 of 2,427) |
| Leaks | not measured yet |
| Speed, median | 0.3 s to search, 3.6 s to answer |
| Cost | 3.8 Colab units per 1,000 answers, plus a few minutes of setup per session |

Search is the biggest problem. When it found a right document, 49% of the answers were correct.
When it missed, 3% were. It does worst when a question is worded differently from the document: on
those "semantic" questions it found a right document for only 16 of 125.

Finding the document is not enough either, since half of those answers still failed.

Leaks are not measured because documents have no access levels yet. The retrieved document ids are
saved, so leaks can be worked out later without searching again.

## Can we trust the judge?

I hand-checked 30 random answers and agreed with the judge's verdict on 27. It was too lenient on
two (#1 and #6) and too strict on one (#9). The mistakes go both ways and nearly cancel out, so the
judge stays as it is. Thirty answers is a small sample, so this is a sanity check, not proof.

## Why answers failed in that sample

The judge marked 24 of the 30 wrong:

- **11 had the wrong documents.** Search never found a right one.
- **13 had a right document, but the answer still failed.** It said "not found", gave different
  details or numbers, or left parts out. One of these is #9, which I would have marked correct.

Those 13 are not all the answering model's fault. "Right document" means at least one chunk of it
was retrieved, not necessarily the chunk with the answer. In at least four of the 13 (#2, #8, #13
and #30), key details of the answer were in the document but not in the chunks the model was given.

## The 30 checked questions

In order, #1 to #30: 0061, 0164, 0258, 0488, 0263, 0332, 0441, 0053, 0453, 0115, 0459, 0308, 0319,
0285, 0216, 0402, 0294, 0281, 0432, 0375, 0398, 0394, 0252, 0385, 0396, 0301, 0226, 0123, 0002,
0315 (each is `qst_` plus the number).

The answers, grades and retrieved document ids for all 500 are in
[results/baseline/](../results/baseline/), and the full row is in
[results/results.csv](../results/results.csv).
