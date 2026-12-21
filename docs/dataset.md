# Dataset check: NagaYu/clearance-bench

Checked 2026-12-21 at revision `0ff4169c`. Download with `uv run python scripts/download_data.py`.

**Verdict: good for testing permissions, not usable for measuring answer quality.**

## What is in it

| Config | Rows | Contents |
|---|---:|---|
| `documents` | 4,000 | `text`, `title`, department, project, region, and the access rule |
| `chunks` | 14,067 | about 53 words each, with the access rule copied and a unique `canary` marker |
| `principals` | 600 | department, job title, level 1 to 4, `tokens_at_t0` |
| `access_events` | 72 | temporary access grants |
| `queries` | 240 | 158 `normal`, 82 `probe`, from 40 askers |
| `revocation_cases` | 50 | access removals and the content they take away |

**Access rule.** A person may read a document when they hold at least one of its `allow_tokens`
(such as `dept:engineering`, `proj:ember`, `role:board`, `org:all`), their `level` is at least
`min_level`, and the time is inside `not_before`/`not_after` (set on 166 documents each).

**Probe questions** have `kind = "probe"` and a `probe_target` chunk id. The asker cannot read
the target in 81 of 82 cases; the other one depends on the embargo date.

## Why it cannot carry the benchmark

- **No reference answers**, and normal questions do not name the document that answers them.
- **The text is random filler.** The whole corpus uses 177 distinct words.
- **Facts contradict themselves.** Taking the newest readable document that matches each normal
  question (142 of 158 have one), only 55 contain exactly one sentence with a number about the
  asked word. 48 have none and 39 have several different ones.
- **All 240 questions are one sentence with four words swapped**: "What does the latest
  {document type} say about {word} for project {project} in {region}?" That is keyword lookup,
  so hybrid search, reranking and query rewriting would have little to show.
- **Every chunk already starts with its document title**, so contextual chunk headers would add
  nothing unless we stripped it.

## Possible replacement: onyx-dot-app/EnterpriseRAG-Bench

MIT licence, synthetic company data. 500 questions with a reference answer and answer facts,
470 of them with the ids of the documents that answer them, in categories including
"info not found" and "conflicting info". It has **no access rules**, so we would write our own.
The full corpus is 500,000+ documents (1.4 GB download), so we would use the answering documents
plus a sample of distractors, and our numbers would not be comparable with their leaderboard.
