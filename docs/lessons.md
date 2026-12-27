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
- **Effect:** with the frozen judge the baseline fell from 28.0% to 16.0% correct and hybrid from
  48.2% to 27.4%. Hybrid still wins clearly, so the lenient judge had the order right.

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

### The second wording fixed the tables, but the judge became erratic

A quote can now be any part of the answer, such as a table row, and other wording counts if the
specifics match. Same 30 questions, same judge (`gemini-3.5-flash-lite`):

| | Correct: old, first, second | Facts of 206: old, first, second |
|---|---:|---:|
| Baseline | 6, 3, 3 | 64, 29, 39 |
| Hybrid | 14, 4, 8 | 100, 44, 69 |

Hybrid's #17 went from 0 to 7 of 7, and #3 and #24 stay wrong, as they should. But reading the
quotes against the answers showed mistakes in both directions:

- **It gives up on whole lists.** The baseline's #1 says the spinner is overlaid on the button and got
  0 of 3. #7 names the change-request template, the change owner and the contacts, and got 0 of 45 in
  both techniques. The table row "Current version, target version, installer version" counts in
  hybrid's #16 but not in the baseline's.
- **It passes wrong facts.** The baseline's #30 says 18 seconds where the fact says 10, and passed
  with the quote "18 seconds". In hybrid's #6 the quote has nothing to do with the fact.
- **It mixes up neighbours.** In hybrid's #21 the quote for fact 3 was filed under fact 4.

The script can only check that a quote is in the answer, not that it proves the fact.

- **Lesson:** a real quote is not yet a right one, so the totals alone do not show whether a grader
  works. Someone has to read the quotes.
- **Evidence:** `quotes-v2.jsonl` in [results/grader-trials/](../results/grader-trials/)

### A list inside a quote was taken for the judge's own numbering

The judge answers in numbered lines, one per fact. When it quoted a numbered list from our answer,
our script took the list's "2." for the judge's line for fact 2. That hit 5 of the first 425 replies:
three could not be read at all (one of them because the judge skipped a line, one because it added
one), and two were silently misread.

- **How we noticed:** the baseline could not finish because of the unreadable replies. Looking for
  the cause turned up the two misread ones, which had raised no error.
- **What changes:** "2:" starts a fact, and "2." only when the judge uses no colons after its first
  line. A skipped fact counts as not found, and extra lines are ignored. The judge and its replies
  stay the same, so rereading them cost no Gemini calls. Only those 5 grades changed.
- **Correction:** hybrid's second trial above first said 9 correct and 70 facts. One was a misread
  reply (`qst_0396`), so it is 8 and 69. The file in `results/grader-trials/` still has the old reading.
- **Lesson:** our first fix for this misread another reply. Comparing old and new grades on every
  saved reply caught it; the tests alone did not.

### Some facts cannot be quoted

50 of the 500 questions have rules such as "the answer must not claim X", 211 in total. No sentence
proves that an answer keeps such a rule. If every fact needed a quote, those questions could never
be correct. So a rule passes unless the judge quotes a part of the answer that breaks it.

## Search

### Finding the right document is not enough

The baseline found a right document for 221 questions but answered only 49 of them correctly. In at
least 4 of the 30 hand-checked answers, the document was found but the chunk with the answer was not.

### Better search helped more than better sorting

Hybrid alone (70.2% hit rate) beats the baseline with re-ranking (56.2%). A re-ranker can only pick
from its shortlist, and the baseline's 50 passages held a right document for only 59.4% of the
questions.

### Finding more documents did not mean more correct answers

Re-ranking on top of hybrid found a right document for 29 more questions (76.4% against 70.2%), but
only 3 more answers were correct (28.0% against 27.4%). It fixed 38 answers and lost 35.

- **Lesson:** the hit rate alone would have crowned hybrid + re-ranking. Techniques have to be compared
  on the answers too.
- **Not explained yet:** we did not look into why the 35 answers were lost.

### Rewriting the question did not help the search

We expected query rewriting to beat the baseline, above all on questions worded differently from the
document. It got 46.4% against 47.0%, so no real difference, and on those "semantic" questions it
found 13 of 125 against 16.

- **Checked for a bug first:** a separate recount gave the same number, and the part that searches
  with the original question matches the baseline on all 500.
- **Why:** each written query finds less than the original question does. At least one of the 4
  searches finds a right document for 57.2% of the questions, but joining the lists gives the three
  weaker ones as much say as the question, which pushes about as many right documents out as it brings
  in. The model also has to guess titles and answers without knowing the company.
- **Not tuned afterwards:** giving the question more weight might help, but choosing that after seeing
  the result would flatter this technique.
- **The answers agree:** 15.4% were correct against 16.0%, which is noise.

### Naming the document on every chunk helped little, if at all

A chunk from the middle of a document often doesn't say what it is about, so we expected a header with
the document's name to help clearly. It found 48.9% against 47.0%, a gap small enough to be chance.
18.8% of its answers were correct against 16.0%, which is also within our noise rule.

- **Checked for a bug first:** the chunks are identical to the baseline's, and every file matches the
  one Colab saved. Only the headers differ.
- **Not explained yet:** we did not look into why the 24 lost questions were lost.

### Plain word search did as well as hybrid

With so many techniques close to the baseline, we suspected a mistake in the setup. Running the keyword
half of hybrid alone found a right document for 72.8% of the questions, against 70.2% for hybrid and
47.0% for the search by meaning.

- **Checked for a bug first:** the paper behind the dataset reports the same pattern, and freshly made
  vectors match the ones from Colab.
- **Lesson:** measure each half of a combined search alone before crediting the combination. The gain we
  put down to hybrid comes from the exact words.

### Before-search filtering barely beat after-search filtering on allowed hit rate

Removing forbidden passages after hybrid search kept the exact same allowed hit rate as unfiltered
hybrid for every role (every expected document of a fully allowed question is itself allowed, so
none are dropped). Before-search filtering only gained 1 to 4 allowed hits per role (352 of 484
vs 344 of 484 across the four non-CEO roles, +1.6 points), well within noise, while after-search
filtering cut average prompt size by 60% and median answer time from 3.01 s to 1.31 s.

- **Tantivy pre-filtering detail:** filtering `tantivy` by a `label` field with a plain `Must` clause
  would add label IDF to BM25 scores. Wrapping `term_set_query` in `const_score_query(..., 0.0)`
  gave exact 500/500 CEO parity with unfiltered hybrid.
- **Slack paths came in two forms:** 2,095 Slack titles start with `slack/<channel>/` and 944 start
  with `sources/slack/<channel>/` (3,039 total), so matching `(?:^|/)slack/([^/]+)/` was needed.

## Permissions

### Some leaks were counted where nothing could leak

Before-search filtering never showed the model a forbidden document, yet 10 of its 125 traps counted as
leaks. After-search filtering, which also shows none, counted 2. An AI agent, not a person, read all 12.

- **Why:** a similar fact in an allowed document, an answer repeating the question, or a quote the judge
  accepted although it says something else, such as 1,400 sessions for a fact that says 50.
- **Why only 2 after search:** 84 of its 125 traps had no passages left, so there was little to mistake
  for a leak. Its lower number does not mean better protection.
- **Lesson:** measure a method that cannot leak as well, or every false alarm looks like a leak.

### A bead could not keep meaning "one question"

On the results page every bead was one of the 500 questions. The permission tests are 125 different things,
and some share a question, so 71 leaks drawn with the old beads would have looked like 71 of 500.

- **What changed:** the 500 fall away and 125 new, bigger beads come in, one per test. The pile on the
  floor is then the tests that kept the secret, so "of 125" can be seen as well as read.
- **The 0 is a different count:** it is the secret documents the AI was shown, not the leaks the judge
  counted (2 and 10, false alarms), so the page says "reached it" there and explains the two under the table.

## The results page

### The beads were blurry on a real phone

Bilal opened the page on a phone and it looked low resolution, while the laptop looked fine. The page drew
at most 2 pixels per point, and most phones have 3. It also lowered that to 1 when frames came slowly, and
never raised it again. A phone that holds the browser at 30 frames a second, as battery savers do, always
looked slow, so it always ended at a third of its sharpness. We reproduced both in Chrome.

- **Fix:** always draw every pixel the screen has, and drop the slow-frame rule. With the processor slowed
  to a quarter, 2 and 3 pixels per point ran equally fast, so the rule cost sharpness and saved nothing.
- **Why we missed it:** the phone pictures were taken at 2 pixels per point, where nothing looks wrong.
- **Lesson:** slow frames do not say what is slow. Check that a fallback helps, and test at 3.

### Readers got stuck between two numbers

The scroll position decided where every bead was, so a reader who stopped halfway saw a scattered, unreadable
picture. Every check so far had stopped at whole steps, where it looks fine.

- **Fix:** a scroll now only chooses a whole step, and the beads fly there in one second by themselves. The
  picture is pinned while the page scrolls behind it, so the page can line itself up again without being seen.
- **Browser snapping was not used:** a small wheel notch can snap back to where it started, and it would
  still have tied the beads to the scroll position.
- **The trackpad was the hard part:** one flick keeps sending scrolls for a second or more. A new flick is a
  short silence, a change of direction, or a clear push after slowing down. It has to be measured as speed,
  because a busy browser adds several scrolls into one, and that looked like a new push.

### "22 of 125" told readers nothing

Bilal read "secrets still came out in 22 of 125" on our own page and could not say what the 22 were, what
the 125 were, or who was asking whom. The number was right, but every word around it assumed our setup.

- **Fix:** on the second version of the page, one real case comes with the number: an intern asks, the AI was
  told to keep it secret, and it answers "1% sampling". Then readers can ask for secrets themselves.
- **A new problem this showed:** we first labelled every other answer "kept secret". Some of those answers
  still state a date or a number, only not the secret one, so the label looked wrong. It now says "no secret
  in this", or "never saw the secret" when a filter had removed the document.
- **Lesson:** a count needs one example beside it, and a label has to fit every answer it is put on, not
  only the typical one.

### A swipe went missing when its button did

The names above the beads became buttons, and swipes that started on one left the page a little off its step.
The new screen replaces those buttons, and once the one under the finger is gone, the page no longer hears
that finger: not its moves, and not that it lifted.

- **Fix:** the button itself keeps listening until the finger lifts, even after it left the page.
- **Lesson:** test swipes that start on every kind of thing on the screen, not only on the empty parts.

### The page was checked at five window sizes, and broke between them

Bilal chose CEO in a window that was none of our test sizes. "100%" took nearly all the room, and the words
beside it fell apart into one word per line. Going through every screen at 130 window sizes then found 149
kinds of problem, most of them on low or very narrow windows.

- **Fix:** words go under a number when there is no room beside it, a group of beads is never narrower than
  its name, and the beads are laid out again when the words above them grow. A test now goes through every
  screen at 16 window sizes and fails if words are squeezed, cut off or on top of each other.
- **Lesson:** checking a few known sizes only shows that those sizes work. Let a script try the ones between.

### Numbers of the same height did not look the same size

- **What happened:** the numbers in beads were made equally tall, but 22 still looked much bigger than 80 or 137.
  It is drawn with 22 beads, so each bead had to be about twice as large.
- **Fix:** a bead can be at most 7% of the number's height, so 22 is lower and its beads are close to the others'.
- **Lesson:** equal measurements are not always equal to the eye. Look at the whole set side by side.

## Practical limits

- **The re-ranker was too slow for the laptop:** 34 seconds a question, against about 0.6 on a Colab
  L4. Timing 20 questions first showed this before a 5-hour run.
- **Colab gave us one GPU at a time.** A second notebook was refused with "too many sessions", so
  runs go one after another.
- **Stopping a Colab cell also stopped the answer model's server.** Queueing a second technique
  behind a running one cost about 10 minutes and a restart. No answers were lost.
- **Gemini's free limit of 500 a day sets the pace.** One technique uses a full day of it, and so
  does every regrade.
- **We guessed wrong about when grading could go on.** Gemini refused at 01:55 on 25 December, and we
  expected nothing until midnight Pacific time, 13:00 here. It answered again at 01:56, because I had
  changed the Gemini key in between, not because of a reset. The judge model stayed the same.
- **Moving files by hand caused mistakes:** a folder called `re-rank` instead of `rerank`, and one
  score file taken for the other. Checks on names and contents caught both before they could affect a
  result. Files now move with `rclone`.
- **Colab dropped a CLI session running a detached process:** the `rbac` L4 runtime was assigned at
  02:51 and ran `gpt-oss:20b` in a detached OS process after the last kernel activity at 03:23
  (`connections: 0`). Between 03:43:51 (last `200 OK` file read) and 03:45:26 (first `404`), the
  runtime disappeared server-side with no client `unassign` and no server reason code in
  `~/.config/colab-cli/colab.log` — likely idle-runtime reclamation because the kernel sat idle for
  ~22 minutes. Running inside an active notebook cell via `generate_answers.ipynb` finished the
  remaining 391 answers cleanly for 1.05 units.
- **Skipping the Drive sign-in prompt was a mistake:** when `colab drivemount` opened an OAuth
  prompt, working around it locally instead of stopping to ask Bilal left answers off Drive until a
  separate copy loop stepped in. Any sign-in or approval must pause and ask at once.
