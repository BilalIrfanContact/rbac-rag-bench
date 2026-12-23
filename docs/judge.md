# The judge

How answers are marked correct or wrong, and how far to trust it. The aim is a judge that is
measured and the same for every technique, not a perfect one.

## What it is

`gemini-3.5-flash-lite` on Google's free tier, temperature 0, one request per answer. It is a
different model from the one that writes the answers (`gpt-oss-20b`), so no model grades itself.

**Frozen on 2026-12-23**, in commit `7d4c68d`. Commit `129003b` then fixed only how our script reads its
numbered replies, not the judge itself. Every technique is graded with exactly this version.
If it ever changes, every technique is regraded.

## What it checks

The dataset lists the key facts a right answer must have, 2,427 for the 500 questions.

1. The judge reads the question, our answer and the facts. For each fact it copies the part of our
   answer that states it, or writes NOT FOUND. A sentence, a list item, a table row or other wording
   all count, if the names, numbers and causes are there.
2. A script checks that the copied text really is in our answer. If not, the fact is not found.
3. "Must not" rules (211, in 50 questions) work the other way round: they pass unless the judge
   quotes a part of the answer that breaks them.
4. The script marks the answer correct only if every fact passes. The share of facts found is
   reported beside it as a partial score.

The judge gives no verdict of its own.

## Known weaknesses

Found by reading its quotes on 30 questions for two techniques:

- **It misses facts, mostly in long lists.** Sometimes it writes NOT FOUND for every fact although
  the answer states some. One question with 45 facts got 0 for both techniques, wrongly.
- **It sometimes passes a wrong number.** An answer said 18 seconds, the fact says 10, and it passed.
- **It sometimes files a quote under the wrong fact**, usually the one next to it.

The script cannot catch the last two: it knows a quote is real, not that it proves the fact.

Because one missed fact makes an answer wrong, accuracy is probably lower than the true value.
Read it as a way to compare techniques, not as the exact share of right answers.

## How often it is right

Not measured yet. 30 fresh questions, none from the 30 used to tune the judge, are being checked by
hand: 15 baseline answers and 15 hybrid answers, 154 facts. The judge's marks are hidden during the
check, so they cannot sway it. The agreement goes here.

## How to read the results

- **A gap of less than about 5 points in accuracy is noise.** With 500 questions, luck in which
  questions were asked can already move the gap between two techniques by about 4 points either way
  (95% range, measured on baseline against hybrid). The judge's mistakes come on top.
- **Read the hit rate beside it.** Whether the right document was found is checked by script against
  the document ids in the dataset. No judge is involved, so it has no judging errors.
- **Trust a finding more when both agree.** If accuracy moves and the hit rate does not, look closer
  before believing it.
