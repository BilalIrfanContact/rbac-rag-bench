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

## How we use it

The whole corpus. A sample that keeps every answer document would make search too easy to tell
techniques apart. It chunks into 2,321,372 pieces of up to 1,500 characters (0.5% run past the
512 tokens `bge-small-en-v1.5` reads), too many for the laptop to embed, so that happens once on
a Colab GPU with [notebooks/embed_corpus.ipynb](../notebooks/embed_corpus.ipynb).

Embedded on 2026-12-21: all 52 parts, saved to `rbac-rag-bench/vectors` in Google Drive. The
Colab balance went from 200 to 197.05 compute units, timing runs included. Since
downloaded to `data/vectors` on the laptop and checked: all 2,321,372 chunks are there.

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
