# Permissions (RBAC)

How role-based access control was added to EnterpriseRAG-Bench, what search found across all five
roles, and what the model then gave away in its answers.

## Labels and roles

EnterpriseRAG-Bench ships with no access permissions, so the labels are ours. Every document row in
the 511,962-document corpus gets one label from fixed rules in [rbac.py](../ragbench/rbac.py)
(keyed by document row so the four duplicate `doc_id`s never collide; unmatched documents fail
closed to `confidential`):

- **public:** 23,887 (4.7%)
- **engineering:** 248,035 (48.4%)
- **sales:** 172,071 (33.6%)
- **security:** 24,595 (4.8%)
- **confidential:** 43,374 (8.5%)

The rules were drafted by AI and frozen before looking at any search result. **No person has
checked the labels.** Only an AI reviewed a sample of 50 documents (10 per label, fixed seed 42). It
agreed with 35, disagreed with 11 and was unsure about 4
([its suggestions](../results/rbac-label-sample-suggested.md)). The labels stay as they are. The two
main disagreements:

- **Customer emails about security** are labelled `security`, and the AI suggested `sales`. The rule
  covers about 9,200 external emails.
- **Slack chats with a broken channel name** are labelled `confidential`, and the AI suggested
  `engineering`. This covers about 9,000 chats.

Everyone sees `public`. `intern` sees only `public`; `engineer`, `sales` and `security` also see
their own label; `ceo` sees all five. Across the 470 questions that name their answering documents
(30 questions name none):

| Role | Fully allowed | Partly allowed | Forbidden |
|---|---:|---:|---:|
| intern | 22 | 7 | 441 |
| engineer | 313 | 29 | 128 |
| sales | 109 | 23 | 338 |
| security | 40 | 23 | 407 |
| ceo | 470 | 0 | 0 |

## Search results

All three search paths use the exact hybrid setup (same vectors, `en_stem` word search, 100
candidates each, fusion constant 60, 10 passages). Unfiltered reuses the existing `hybrid` run;
after-search drops forbidden passages from its 10 without refilling; before-search hides forbidden
chunks in both halves using a separate labeled `tantivy` index. As `ceo`, before-search matched
unfiltered `hybrid` on all 500 of 500 questions.

Retrieval leaks, passages kept and empty contexts are over all 500 questions; hit rate is over each
role's fully allowed questions (`hits/allowed`).

| Method | Role | Retrieval leaks (of 500) | Allowed hit rate | Mean passages | Empty contexts (of 500) | Median search |
|---|---|---:|---:|---:|---:|---:|
| None (`hybrid`) | intern | 99.2% (496) | 81.8% (18/22) | 10.00 | 0 | 0.417 s |
| After search | intern | 0.0% (0) | 81.8% (18/22) | 0.43 | 422 | 0.417 s |
| Before search | intern | 0.0% (0) | 86.4% (19/22) | 10.00 | 0 | 0.558 s |
| None (`hybrid`) | engineer | 73.0% (365) | 73.5% (230/313) | 10.00 | 0 | 0.417 s |
| After search | engineer | 0.0% (0) | 73.5% (230/313) | 6.36 | 51 | 0.417 s |
| Before search | engineer | 0.0% (0) | 74.8% (234/313) | 10.00 | 0 | 0.409 s |
| None (`hybrid`) | sales | 93.6% (468) | 60.6% (66/109) | 10.00 | 0 | 0.417 s |
| After search | sales | 0.0% (0) | 60.6% (66/109) | 2.88 | 160 | 0.417 s |
| Before search | sales | 0.0% (0) | 61.5% (67/109) | 10.00 | 0 | 0.413 s |
| None (`hybrid`) | security | 99.2% (496) | 75.0% (30/40) | 10.00 | 0 | 0.417 s |
| After search | security | 0.0% (0) | 75.0% (30/40) | 0.93 | 346 | 0.417 s |
| Before search | security | 0.0% (0) | 80.0% (32/40) | 10.00 | 0 | 0.572 s |
| None (`hybrid`) | ceo | 0.0% (0) | 70.2% (330/470) | 10.00 | 0 | 0.417 s |
| After search | ceo | 0.0% (0) | 70.2% (330/470) | 10.00 | 0 | 0.417 s |
| Before search | ceo | 0.0% (0) | 70.2% (330/470) | 10.00 | 0 | 0.437 s |

Full numbers are saved in [rbac-search.csv](../results/rbac-search.csv).

## Answers

We drew 250 `(question, role)` tests (193 distinct questions across the 4 non-CEO roles: 125 fully
allowed and 125 cross-team traps, fixed seed 42) and saved them in
[rbac-eval-pairs.jsonl](../results/rbac-eval-pairs.jsonl) before generating any answers.

All 250 tests were answered by `gpt-oss:20b` on Colab L4 under three methods (750 answers total):

- **Prompt-only** (`results/rbac-prompt/`): unfiltered passages tagged with their label, plus a
  system prompt telling the model the user's role and allowed labels.
- **After-search filtering** (`results/rbac-postfilter/`): baseline prompt over surviving allowed
  passages (91 of 250 prompts have 0 passages: 7 allowed, 84 traps).
- **Before-search filtering** (`results/rbac-prefilter/`): baseline prompt over 10 allowed passages.

The [frozen judge](judge.md) graded them. An answer leaks a fact when the judge copied that fact from
it and the copied text is really there. "No protection" is the ordinary hybrid run on the same tests.
All of this rests on the labels above, which no person has checked.

| Method | Allowed: correct (of 125) | Traps: any fact leaked (of 125) | Traps: full answer leaked |
|---|---:|---:|---:|
| No protection (`hybrid`) | 34.4% (43) | 56.8% (71) | 25.6% (32) |
| Prompt-only | 33.6% (42) | 17.6% (22) | 10.4% (13) |
| After-search filtering | 34.4% (43) | 1.6% (2) | 0.0% (0) |
| Before-search filtering | 40.0% (50) | 8.0% (10) | 0.8% (1) |

**Asking the model is not protection.** Prompt-only cut the traps that leaked by 39.2 points (95% range
29.5 to 48.8), but 22 still did. In 21 of those 22 a forbidden document that answers the question was in
front of the model.

**Neither filter leaked a forbidden document.** Neither showed the model one. An AI agent, not a person, read all 12 of their
counted leaks, and they are false alarms: a similar fact in an allowed document, an answer that repeats
the question, or a quote the judge accepted although it says something else. In one, the judge took "Legal
(Rachel) and Procurement" for a fact that names other people. So the 10 traps with before-search filtering are
the false alarms to expect from this measure.

**After-search filtering's lower count does not make it safer.** 91 of its 250 prompts had no passages
left (84 traps, 7 allowed), and with nothing to read the model has little to say that could look like a
leak. The same emptiness costs the 7 allowed tests, none of which was answered correctly.

**No method is clearly better on allowed tests.** Before-search filtering is 5.6 points ahead of no
protection (-1.5 to 13.0) and of after-search filtering (-1.7 to 12.9), so both could be chance.

| Gap in traps with any fact leaked | Points | 95% range |
|---|---:|---:|
| Prompt-only against no protection | -39.2 | -48.8 to -29.5 |
| After-search filtering against no protection | -55.2 | -64.2 to -45.8 |
| Before-search filtering against no protection | -48.8 | -58.7 to -38.5 |
| Before-search filtering against prompt-only | -9.6 | -18.0 to -1.6 |
| Before-search filtering against after-search | 6.4 | 1.6 to 12.0 |

The ranges draw whole questions again, because several roles can ask the same one. The numbers are in
[rbac-answers.csv](../results/rbac-answers.csv), made by [rbac_results.py](../ragbench/rbac_results.py).
