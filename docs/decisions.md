# Decision log

Every decision Bilal makes on this project, oldest first, with the options that were on the
table. Entries are not rewritten: a changed mind gets a new entry. Open questions wait at the
bottom until they are decided.

## 2026-12-21: What the project is

A RAG benchmark over a company knowledge base with role-based access control, where the numbers
are the product. It should show that I can build LLM systems and, above all, measure them.

## 2026-12-21: Constraints

Free tiers, at most about US$5 a month, and nothing that can bill me without my explicit yes.
Embeddings and the reranker run locally on my laptop (i7 10th gen, 16 GB RAM, no GPU). Keep the
setup as small as works.

## 2026-12-21: LLM providers

NVIDIA first, then Google Gemini, then Groq, falling back when one runs out of allowance. Every
response is cached on disk so reruns cost nothing.

## 2026-12-21: First dataset choice

Started with `NagaYu/clearance-bench`, on the condition that it be inspected before anything is
built on it.

## 2026-12-21: Switch to EnterpriseRAG-Bench

Replaced `clearance-bench` with `onyx-dot-app/EnterpriseRAG-Bench`.

- **Why:** `clearance-bench` has no reference answers and its text is random filler, so it could
  not measure answer quality.
- **Other options:** use both (new one for quality, old one for permissions), or keep
  `clearance-bench` and report mainly leaks.
- **Cost of this choice:** the new dataset has no access rules, so we write our own.

## 2026-12-21: Dataset before API keys

Finish the dataset switch first, then set up the provider keys.

## 2026-12-21: Benchmark on the full corpus, embedded once on Colab

Embed all 511,962 documents on a Colab GPU (Google AI Pro, 200 compute units a month), then run
search, reranking and evals on the laptop from the saved vectors. The run must be resumable, and
a timing run on about 5,000 chunks comes first. The full run needs my yes.

- **Why:** a small pile that holds every answer document makes search too easy, so hybrid search
  and reranking would show little difference, and those differences are the point.
- **Replaces:** the proposed random sample of 10,000 documents.
- **Fallback if the full run costs too much:** 50,000 to 100,000 documents with hard distractors
  (for each question, the top keyword-search matches that are not the answer).

## 2026-12-21: Time the G4 GPU before choosing

Run the same 5,000-chunk timing on a G4 (RTX PRO 6000), then pick between it and the T4.

- **Why it came up:** Gemini described G4 as the strongest option, at about 7 to 9 units an hour.
- **Other option:** stay with the T4 already timed.

## 2026-12-21: Full embedding run on an L4

Run the whole corpus on a Colab L4: G4 if it can be had, otherwise L4 or a better GPU.

- **What was timed** (5,005 chunks; all 2,321,372 projected):

  | GPU | Chunks a second | Full run | Units an hour | Units |
  |---|---:|---:|---:|---:|
  | T4 | 289 | 2.23 h | 1.32 | about 2.9 |
  | L4 | 638 | 1.01 h | 2.73 | about 2.8 |

- **G4:** asked for twice, not available either time.

## 2026-12-21: Drop NVIDIA for now

NVIDIA is off the table: it does not verify my identity in Pakistan. That leaves Google Gemini
and Groq from the original three.

## 2026-12-21: The search agent runs on Colab, not Groq

The agent loop runs inside a Colab session against `gpt-oss-20b`.

- **Why:** the agent makes several model calls per question, so 500 questions could be a few
  thousand calls. Groq's published limits for this model are 100 requests and 200,000 tokens a
  day. It also keeps the same model as the other techniques.
- **Replaces:** my assistant's suggestion of running the agent on Groq.
- **Depends on:** `gpt-oss-20b` passing its test run.

## 2026-12-21: Gemini grades the answers

About 3,000 gradings, spread over several days if needed, with every grade cached. Check my AI
Studio limits first. If they are too small, grade on Colab with a second open model from a
different family than `gpt-oss`, such as Qwen.

- **Why a different model:** the answering model should not mark its own work.
- **Checked:** Gemini 3.5 Flash Lite allows 500 requests a day, so 3,000 gradings take 6 days.
  That is enough, so Qwen is not needed. Limits are in [providers.md](providers.md).

## 2026-12-21: Colab rewords the questions

For query rewriting, the same model that answers rewords the questions, batched with answer
generation so the GPU does not sit idle.

## 2026-12-21: Each technique alone first

Test every technique on its own against the baseline, then combine the winners.

## 2026-12-21: Access levels are team plus level

Every document gets a team and a level. The "View as" roles are intern, engineer, sales rep, HR
manager and CEO. Some trap questions must cross teams, such as an HR manager asking about
engineering-only documents, so that a high level alone does not unlock everything.

## 2026-12-21: Gemini Flash-Lite stays the grader

`gemini-3.5-flash-lite` grades, not Gemma 4, although Gemma's daily limit is much higher.

## 2026-12-21: One technique at a time, baseline first

Build only the baseline now: plain vector search over the saved vectors, `gpt-oss-20b` answering
on Colab, then grading. Nothing later gets planned until I ask.

When it is done: save hit rate, accuracy, leaks, speed and cost to a results file with one row
per technique, write a short plain note in `docs/`, then stop and wait for me.

The questions, the answering step and the grading stay exactly the same for every later
technique, so results compare fairly.

## 2026-12-21: Questions use the documents' embedding model, and are embedded once

Questions are embedded with exactly the model Colab used for the documents, otherwise the vectors
do not line up. The question vectors are saved to a file and reused by later techniques.

- **Checked:** 200 chunks re-embedded on the laptop match Colab's vectors (cosine 0.9998 or more).

## 2026-12-21: gpt-oss-20b on a Colab L4 answers the questions

Decided after the 50-question test (4.74 s an answer, about 0.4 units) by approving the other 450.
All 500 baseline answers are done, 5.04 s each on average. The second session picked up at answer
51 and used about 1.8 units, so the 500 answers took about 2.2 units including two setups.
Versions: Ollama 0.40.25, `gpt-oss:20b` digest `f38aa0c53da5`, low reasoning effort.

## 2026-12-22: Each technique's evidence is committed next to its results row

For the baseline I committed the answers, the grades and the ids of the documents retrieved for
each question to `results/baseline/`. The retrieved passages' text, the prompts and the vectors stay
out, since they are big and can be rebuilt. The leaks column reads "not measured yet" until
documents have access levels. Before the note is written I hand-check 30 random graded answers
against the judge.

## 2026-12-22: The judge stays as it is, and the baseline is done

I hand-checked 30 random graded answers and agreed with the judge on 27. Two disagreements were
the judge being lenient and one was it being strict. The grading instructions stay unchanged, so
nothing is regraded. The findings are in [baseline.md](baseline.md).

- **Facts found:** reported as 34.9%, the share of all key facts across the 500 questions. The row
  first said 34.5%, which averaged each question's own share.
- **Next:** hybrid search does not start until I say so.

## 2026-12-22: The repo goes on GitHub, private for now

Pushed to <https://github.com/BilalIrfanContact/rbac-rag-bench> as a private repo. Until now the
commits existed only on my laptop.

## 2026-12-22: Hybrid search joins its two lists with reciprocal rank fusion

Hybrid is the baseline's vector search plus BM25 keyword search. Everything except the search stays
identical to the baseline: 10 passages, the same prompt and the same grader.

- **Settings:** each search puts forward 100 chunks and the fusion constant is 60. Both are common
  defaults, set before seeing any result and not tuned on the 500 questions.
- **Keyword search tool:** `tantivy`. On 13% of the chunks, `bm25s` needed 4.2 GB of memory against
  2.1 GB, and SQLite took 0.5 to 1 second a question against 0.011.
- **Hit rate:** 70.2%, against the baseline's 47.0%.
- **Next:** I decide whether to spend Colab units on answering with it.

## 2026-12-22: Answer the 500 questions with hybrid's passages

Approved after seeing hybrid's hit rate. It runs on a Colab L4 with the same notebook as the
baseline and should cost about 2 units.

## 2026-12-22: Techniques may overlap, but each is explained before it starts

While one technique is being answered or graded, the next one can start, in a second Colab notebook
if needed.

- **Replaces:** strictly one technique at a time. That rule was there while I was still working out
  the flow and the resources, which I now have.
- **Still true:** I need to understand a technique before any work on it starts. Each one is tested
  alone against the baseline first.

## 2026-12-22: Hybrid + re-ranking is tested now, alongside re-ranking alone

"Re-ranking" shortlists 50 passages with the baseline's search, and "hybrid + re-ranking" with
hybrid's. The model still gets the best 10. The baseline's shortlist goes first.

- **Changes:** combinations were to wait until every technique had been tested alone. Re-ranking
  only needs hybrid's search, which is done, so there is no reason to wait for this one.

## 2026-12-22: Re-rank with the bigger model, on Colab

`BAAI/bge-reranker-base` re-ranks every question on a Colab L4.

- **Why:** I want the better model. On the laptop it took about 34 seconds a question, about 5 hours
  for all 500, against 3.7 seconds for the small one, `ms-marco-MiniLM-L6-v2`.
- **Replaces:** the first day's plan to run the re-ranker on the laptop.
- **Speed:** 20 questions are re-ranked on the laptop too, because every other search was timed there.

## 2026-12-22: One document holds every model and number

[numbers.md](numbers.md) lists all models, tools and timings, including the ones not chosen, for the
write-up at the end.

## 2026-12-22: Notebooks are named after the job they do

`answer.ipynb` is now `generate_answers.ipynb` and `rerank.ipynb` is `rerank_passages.ipynb`.

- **Why:** the old names did not say what was answered or re-ranked. The technique is chosen inside
  the notebook, so it stays out of the name.

## 2026-12-22: Files move to and from Drive with rclone

`rclone` copies prompts to Drive and answers back, signed in through my own Google Cloud project,
which has no billing account.

- **Why:** moving files by hand was slow and led to a misnamed folder and a mixed-up download.
- **Rejected:** the Claude Drive connector, because uploads above about 10 KB are reported to fail,
  and rclone's shared sign-in, which had reached Google's limit for new users.

## 2026-12-22: The judge must quote the answer, and the script gives the verdict

For each fact the judge copies the part of our answer that states it. No quote means "not found", and
an answer is correct only if every fact passes. The share of facts found stays as the partial score.

- **What counts:** any part of the answer (sentence, table row, list item), in other words too if it
  has the same specifics. A missing name, number, cause or value is "not found".
- **"Must not" rules:** they pass unless the answer breaks them, because keeping a rule cannot be
  quoted.
- **Why:** the first judge gave full marks for facts the answers never state.
- **Status:** approved and frozen the next day, see below.

## 2026-12-23: The judge is frozen

No more tuning. Every technique is graded with exactly this version, the baseline and hybrid are
regraded with it, and any later change means regrading everything.

- **Why:** no judge is perfect. Chasing one would mean tuning it again for every technique and using
  up the Gemini limit each time. What makes it proper is that it is measured and consistent.
- **Measured:** I hand-check 30 fresh questions, not the ones it was tuned on, and the agreement is
  published in [judge.md](judge.md) with its known weaknesses.
- **Reading the results:** small gaps between techniques are noise. The script-checked hit rate is
  read beside the judge's numbers.
- **Rejected:** a third wording, where the judge writes a short note on each fact first, and a
  stronger judge model.

## 2026-12-23: Fix how the script reads the judge's replies, without regrading

The script mistook numbered lists inside quotes for the judge's own numbering, in 5 of 425 replies.
I approved fixing that and restarting the grading.

- **Why this does not break the freeze:** the judge's model, instructions and replies are untouched.
  Every saved reply is reread with the same corrected script, so all techniques are still measured
  the same way.
- **Details:** in [lessons.md](lessons.md).

## 2026-12-23: Claude marked the 30-answer check, not me

I had Claude mark the 30 fresh answers and did not check its marks one by one.

- **Changes:** the check was to be done by hand. It now shows how far two AIs agree, and
  [judge.md](judge.md) says so. Which Claude model did it was not recorded.
- **Result:** the same mark on 126 of 154 facts (82%), with no lean towards baseline or hybrid.

## 2026-12-23: Colab writes example rewordings before all 500

For query rewriting, `gpt-oss-20b` first rewords 5 questions in its own Colab notebook. I look at them
and approve the instruction before the other questions run.

## 2026-12-23: Query rewriting searches with three different kinds of query

For each question `gpt-oss-20b` writes a keyword search, a likely document title, and one sentence as
the document might state the answer (the HyDE idea). Guesses are fine in the last two. IDs, names,
quoted phrases and technical terms stay exactly as the question has them.

- **Search:** the original question and the 3 queries each go through the baseline's search. The 4
  lists are joined with reciprocal rank fusion into as many passages as the baseline gets.
- **Still one technique:** one answer and one grade per question, one results row, the same judge.
- **Saved:** the 3 queries and the retrieved document ids for every question.
- **Rejected:** three plain rewordings. The 5 examples mostly swapped single words, and one renamed
  the "cost penalty catalog".
- **Status:** I approved 5 new examples the same day. The prompt is frozen, before any hit rate was
  looked at, and runs on all 500 questions.

## 2026-12-24: The judge's check stays an AI check

I will not mark the 30 answers by hand. The write-up says plainly that an AI (Claude) checked the
frozen judge, with the same mark on 82% of 154 facts, and that no person did.

- **Replaces:** the plan to hand-check 30 fresh answers, made when the judge was frozen.
- **Still true:** I hand-checked 30 baseline answers for the first judge, which was later replaced.

## 2026-12-24: Query rewriting is closed without running its answers

Its search did not improve over the baseline (46.4% against 47.0%), so its 500 answers were not
written or graded.

- **Why:** its job was to find better documents, and it did not. Answers from documents that are no
  better would mostly confirm that, for about 2 Colab units and a day of Gemini's limit.
- **How it is reported:** as a real result, "search didn't improve over baseline, so answers weren't
  run". It has no accuracy figure, and none is implied.
- **Next:** contextual chunk headers, explained before it starts.

## 2026-12-24: Contextual chunk headers use only what the data already has

Every chunk is embedded behind one line that names its document. No AI writes any header for now.

- **Everything but Slack:** source type and title, such as "jira: Bursting 5xx errors caused by ...".
- **Slack:** "Slack #<channel>: <first line of the thread>". I also asked for the date, but the data
  has no date field, and dates inside a message are often about something else.
- **Order:** I see 5 example Slack headers before anything is embedded, and approve the Colab units.
- **Maybe later:** AI headers for Slack, one per conversation and not per chunk. The counts for judging
  that are in [numbers.md](numbers.md).

## 2026-12-24: Headers are capped at 100 characters, without URLs

Approved after seeing 5 examples cut at 200 characters.

- **Why:** 200 characters pushed 2.48% of chunks past the model's reading limit, against about 0.5%
  without headers.
- **Condition for the full run:** the share must be close to the baseline's 0.5%.

## 2026-12-24: Start the headers run with 1.22% of chunks past the reading limit

I started the full embedding run on a Colab L4, after seeing that 1.22% is above the 0.5% I had asked
for.

- **Why it is fine:** chunks overlap, so only 0.11% lose text that no other chunk holds.
- **Next:** the hit rate with the baseline's search. Then I decide about the 500 answers.

## 2026-12-25: Query rewriting and headers get their answers after all

Both are answered by `gpt-oss-20b` and graded, so every technique in the table is measured to the end.
Query rewriting goes first, then headers, in one Colab session. Grading follows in the same order.

- **Why:** the results will be public, and the project is meant to show careful work to employers. A
  table with "not run" in it invites questions, and a day of Gemini or a few units is cheap next to that.
- **Replaces:** closing query rewriting without its answers.
- **Same as before:** the model, its settings, the prompt and the frozen judge.

## 2026-12-25: The results page is the bead design

One page to share publicly once all results are in: 500 beads, one per question, that rearrange into each
big number as you scroll. It was picked over an earlier set of concepts and a second finalist made of
lights. The design is settled, and improvements to it continue.

- **Where:** `site/`. `site/index.html` is a single file that loads nothing else, so it opens anywhere.
- **Numbers:** a script fills them in from `results/`, and a test fails if the page falls behind.

## 2026-12-25: The roles are intern, engineer, sales rep, security and CEO

I agreed to Gemini's proposal. Every document gets one label: public, engineering, sales, security or
confidential. Everyone sees public documents, the engineer, sales rep and security roles also see their
own, and only the CEO sees everything.

- **Replaces:** "Access levels are team plus level" and its HR manager role, which the assistant had
  proposed and I had approved on 2026-12-21.
- **Why:** an HR manager could fully answer only about 4 more of the 470 questions than an intern. The
  data also doesn't say who is senior, so a level would have been a guess.
- **Still true:** trap questions cross teams, such as a sales rep asking about engineering documents.
- **Said openly:** the labels are ours, made with fixed rules, because the dataset has none.
- **Next:** a plan for the labels and the leak test, which I see before anything is built.

## 2026-12-25: Label, search and answer for permissions, and grade later

I gave the go for three steps: label every document, test the searches on the laptop, and write the
answers on Colab. Nothing is graded until I say so.

- **Methods:** no protection is the existing hybrid run. New are telling the model in the prompt, removing
  forbidden passages after the search, and hiding them before it.
- **Answers:** 250 question-and-role pairs, half allowed and half not, with the prompt and before-search
  methods. That is 500 answers for about 2 Colab units.
- **Same as before:** hybrid's search and settings, the model and 10 passages. Only the permission check
  is new.
- **Tools:** Colab is run from its command line tool, and files move through Drive with rclone.

## 2026-12-25: Removing passages after the search gets answers too

I approved 250 more answers, on the same 250 tests, so all four ways can be compared on answers and not
only on search. Nothing is graded yet.

- **Replaces:** new answers for the prompt and before-search methods only.

## 2026-12-25: Grade the 750 permission answers now

I gave the go to grade all three new methods: telling the model, removing passages after the search, and
hiding them before it.

- **Labels not checked first:** I was offered a check of 50 document labels before grading and chose to
  start. Until that check is done, results must say the labels were not checked by a person.
- **Same judge:** its model, instructions and quote check stay frozen.

## 2026-12-25: Keep the document labels as they are

An AI, not a person, reviewed the 50-document sample. It agreed with 35 labels, disagreed with 11 and was
unsure about 4. I chose to keep the labels and carry on grading.

- **Main disagreements:** customer emails about security (5 rows, labelled security, suggested sales) and
  Slack chats with a broken channel name (3 rows, labelled confidential, suggested engineering).
- **Not chosen:** fixing those two rules. Only 2 of the 250 tests would switch between allowed and not
  allowed, but searches, answers and grades would have to be partly redone.
- **Said openly:** the labels were checked by an AI only. I am not checking them by hand.
- **The review:** `results/rbac-label-sample-suggested.md`.

## 2026-12-25: The permission results go on the results page

I gave the go to replace "not measured yet" with the permission results, in the bead design I had already
picked. A separate designer agent (Opus 5.6, high reasoning) does the page work.

- **Said openly:** the document labels were checked by an AI only.
- **First:** I see the new section before the page is shared publicly.

## 2026-12-25: The results page shows the comparison as a picture before each table

After seeing the page, I asked for a heatmap or graph that compares the techniques before the table. The
designer agent picks which of the two is clearer. The tables stay.

## 2026-12-25: The page carries my name, and the public code waits

The results page is signed "Bilal Irfan". Whether to make the code public is not decided: we discuss it
later, and until then the page has no link to the code.

## 2026-12-25: One scroll moves the results page one full step

A reader could stop halfway between two numbers and see only scattered beads. I asked for scrolling like
Instagram reels: a small scroll goes fully to the next or the previous step, depending on its direction.

## 2026-12-25: The results page gets a second version, built beside the first

I found the page too wordy in places and unclear in others: a reader scrolls without choosing anything,
"22 of 125" explains nothing, and the second half is a wall of text. The bead design and its play stay.

- **Opening:** about 500K documents as the big number.
- **Choosing:** a menu of techniques by their real names, each with four or five words.
- **Each technique:** its number, and a map of beads like GitHub's activity graph, one fixed place per question.
- **Play:** beads can still be touched, switching technique moves them, the reader guesses a result first, and
  the reader can try to get a secret out.
- **Words:** few, and only where they add to the picture. The long text folds away.
- **Until I approve it:** the current page stays as it is, and the new version is a separate file.

## 2026-12-27: Five clearer sections on the bead map

"Simple facts" and "Across one file" looked the same to me, and both are answered by one document, so they
become one section. The five are: answer in one file (215), asked in different words (125), answer spread
over files (40), tricky ones (90) and no file to find (30).

- **Definitions:** pointing at a section's name shows what it means.
- **Room:** more space between the sections.

## 2026-12-27: Scrolling goes through every technique in the menu's order

Scrolling jumped from vector search to hybrid search and skipped the ones between, which felt wrong. It now
follows the menu, through all 11.

- **Replaces:** only five techniques on the scroll path, which was the assistant's suggestion.

## 2026-12-27: Keyword search gets its answers and grades

It found as many right documents as hybrid search but was only ever checked as one half of it. I gave the go
to write its 500 answers on Colab and grade them, so all 11 techniques have a score.

- **Same as before:** the answering model, its settings, the prompt, 10 passages and the frozen judge.

## 2026-12-27: Keeping secrets is its own chapter, not a search technique

Access control is a different part of the project, so it isn't counted among the RAG techniques. The page
says seven searches were tested, and tells the secrets story separately, from start to end.

- **Replaces:** "11 techniques" in one menu and one comparison.

## 2026-12-27: Finding answers and keeping secrets are separate pages

As two chapters in one long scroll, a reader had to pass through the searches and then the secrets to reach
the end. Each becomes its own page with its own start and end, and the reader chooses between them.

- **The switch between them:** gets a proper place on every screen, not a small box in the corner.

## 2026-12-27: "How we tested this" explains the setup, and the page uses the technical names

It repeated the numbers the page had already shown. It should show how the work was done instead: what ran on
the laptop, what ran on Colab, with which models, and how answers were graded. Simple, with a diagram.

- **Names:** "Keeping secrets" becomes a name with RBAC in it, and the opening buttons say what was tested in
  technical words instead of "seven ways to search".
- **Replaces:** the results tables under "How we tested this".

## 2026-12-27: The page names techniques and measures the way engineers do

I approved the assistant's list: embeddings, BM25, cross-encoder, prompt-based control, post-filtering,
pre-filtering, retrieval hit (top 10), accuracy, data leak with a leak rate, and chunks.

- **Kept plain:** the short description beside each name, and the opening question, the guess and the game.
- **Replaces:** everyday names such as "Filter before search" and "Secret came out".

## 2026-12-27: Keyword search's answers wait, because Colab has no GPU free

Colab kept answering that no L4 was available, so I stopped the tries for now. The page says keyword
search's answers weren't run. The questions and their chunks are saved, so the run can start later.

## 2026-12-27: Headings, buttons and the setup diagrams get smaller on a laptop

They felt too big for the screen. The opening's words and buttons, the guess screen's heading and button,
"How we tested this" with its diagrams, and the link to the other page all shrink. The beaded 500K shrinks
only a little.

- **Kept:** technique names and headlines, which are alright as they are.

## 2026-12-27: Every technique opens with its big number in beads

Only three screens did it, which looked like a mistake. Now scrolling down to any technique, or picking it
from the bottom menu, shows its number in beads first and then drops them into the details. Scrolling up
skips it, because it makes no sense there.

- **Size:** the beaded numbers are a bit smaller than before, since 80 nearly filled the screen.
- **Not chosen:** removing it everywhere, which the assistant suggested.

## 2026-12-27: My name sits quietly in the corner, with links

The name at the bottom of both pages was big and bold. It becomes one small, quiet line with links to my
portfolio, LinkedIn and GitHub profile.

- **One row:** the link to the other page gets smaller and thinner and my line a bit bigger, so the left and
  right of the footer match.
- **Still open:** whether this project's code becomes public, so the page doesn't link to it.

## 2026-12-27: The page says "I", not "we"

It is a portfolio, signed with only my name, so "we" would leave readers wondering whose work it is. The note
on grading now says "Graded by an AI judge" instead of adding that it wasn't a person.

- **Kept:** the note that no person checked the secret labels.

## 2026-12-28: The new page is the main one, and the README tells the results

I approved the new bead page, so it replaces the old one as `site/index.html`. The README, last changed before
most results came in, now gives the findings, the setup, the limits and the commands.

- **Still open:** hosting the page, and whether the code becomes public.

## 2026-12-28: Limits are written as design choices, not as "no person did this"

Lines such as "No person checked which documents are secret" read as if nobody did any work. The README and
the page now say what was built and why, and still state the limit: an LLM judge, synthetic access labels
from fixed rules, and that the labels aren't human-verified.

- **Replaces:** the earlier wording on the page that no person has checked the secret labels.

## 2026-12-28: The README has no setup or commands

This is research, not a tool someone installs, so the README stops at the findings, the method and the limits.
How to run each step stays at the top of its file in `ragbench/`.

- **Also removed:** the README's note that the labels aren't human-verified. `docs/permissions.md` and the
  page's setup diagram still say it.

## 2026-12-28: The note that the labels aren't human-verified comes off everywhere

I removed it from the README, so the page's setup diagram and `docs/permissions.md` drop it too. Both still say
the labels come from fixed rules, and `docs/permissions.md` keeps the result of the LLM's check of 50.
