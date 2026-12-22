# Lessons

What went wrong or surprised us, how we noticed, and what changed. Newest topics are added under
the heading they belong to.

## Grading

### The judge was too lenient

Gemini marked each fact and also gave its own CORRECT or WRONG verdict. In hybrid's 30 hand-checked
answers, #3 and #24 got full marks for facts the answer never states. The verdict also did not
follow the facts: hybrid's #10 was CORRECT with 3 of 5 facts, while the baseline's #21 was WRONG
with 11 of 13.

- **How we noticed:** by hand. The baseline's check had agreed with the judge on 27 of 30, but 24 of
  those were marked wrong, so there was little room for leniency to show.
- **What changes:** the judge must copy the sentence that states each fact, a script checks that the
  quote is really in the answer, and the script gives the verdict. Not final yet.
- **Until then:** the published accuracy of the baseline (28.0%) and hybrid (48.2%) comes from the
  lenient judge.

### The first fix was too strict

Asking for "one sentence that states the whole fact" overshot. On the same 30 questions:

| | Correct, old | Correct, new | Facts, old | Facts, new |
|---|---:|---:|---:|---:|
| Baseline | 6 | 3 | 64 of 206 | 29 of 206 |
| Hybrid | 14 | 4 | 100 of 206 | 44 of 206 |

Hybrid's #17 lists all 7 facts in a table and got 0. #24 says "Disable paging rules" and that fact
was still "not found". The judge rejected tables, lists and other wording. None of its quotes were
made up.

- **How we noticed:** by testing on 30 questions before regrading 1,000 answers.
- **Lesson:** the wording of the grading instructions moves accuracy more than some search
  techniques do, so it has to be tested like one.
- **Evidence:** [results/grader-trials/](../results/grader-trials/)

### Some facts cannot be quoted

50 of the 500 questions have rules such as "the answer must not claim X", 211 in total. No sentence
proves that an answer keeps such a rule. If every fact needed a quote, those questions could never
be correct. The trial looks for a sentence that breaks the rule instead. Whether to keep that is
still open.

## Search

### Finding the right document is not enough

The baseline found a right document for 221 questions but answered only 108 of them correctly. In at
least 4 of the 30 hand-checked answers, the document was found but the chunk with the answer was not.

### Better search helped more than better sorting

Hybrid alone (70.2% hit rate) beats the baseline with re-ranking (56.2%). A re-ranker can only pick
from its shortlist, and the baseline's 50 passages held a right document for only 59.4% of the
questions.

## Practical limits

- **The re-ranker was too slow for the laptop:** 34 seconds a question, against about 0.6 on a Colab
  L4. Timing 20 questions first showed this before a 5-hour run.
- **Colab gave us one GPU at a time.** A second notebook was refused with "too many sessions", so
  runs go one after another.
- **Stopping a Colab cell also stopped the answer model's server.** Queueing a second technique
  behind a running one cost about 10 minutes and a restart. No answers were lost.
- **Gemini's free limit of 500 a day sets the pace.** One technique uses a full day of it, and so
  does every regrade.
- **Moving files by hand caused mistakes:** a folder called `re-rank` instead of `rerank`, and one
  score file taken for the other. Checks on names and contents caught both before they could affect a
  result. Files now move with `rclone`.
