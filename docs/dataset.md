# Dataset: onyx-dot-app/EnterpriseRAG-Bench

MIT licence, synthetic data for one company ("Redwood Inference"). Checked 2026-12-21 at
revision `69916e31`.

## What is in it

511,962 documents from Slack, Gmail, Linear, Google Drive, HubSpot, Fireflies, GitHub, Jira and
Confluence, each with `doc_id`, `source_type`, `title` and `content`.

500 questions, each with a reference answer, a list of answer facts and the ids of the answering
documents. Categories: basic 175, semantic 125, intra-document 40, project 40, constrained 30,
conflicting info 20, completeness 20, miscellaneous 20, info not found 20, high level 10. The
info-not-found and high-level questions name no documents.

All 722 referenced documents exist. Text is varied prose (about 40,000 distinct words in a 2%
sample), and the answers we read by hand were in their documents.

## Our sample

`data/corpus.parquet` holds 10,000 documents (50M characters): every answering document plus
random distractors, fixed seed. A laptop embeds about 4.7 chunks of 1,600 characters a second
with `bge-small-en-v1.5`, so the sample takes about two hours once and the full set would take
days.

A smaller corpus makes retrieval easier, so **our numbers are not comparable with the public
leaderboard**. They compare techniques with each other.

## Things to watch

- **No access rules.** We have to write our own.
- **Four ids are shared by two documents each.** One matters: both versions of a Jira ticket are
  the conflicting evidence for `qst_0413`, so keep both rows.
- **Slack titles are channel names** (`incidents`, `people-ops`, ...), not unique titles. This
  is useful for access rules, but it makes a weak contextual chunk header.

## Rejected: NagaYu/clearance-bench

It has ready-made access rules but no reference answers, random filler text built from 177
words, and 240 questions that are one sentence with four words swapped. It could measure
permission leaks but not answer quality.
