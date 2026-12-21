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

## Open

### How many documents to benchmark on

The full set has 511,962 documents, too many to embed on the laptop. A sample of 10,000 is built
now as a proposal, not yet a decision. Times are estimates for one embedding pass, from a
measured 4.7 chunks a second.

| Sample | Time | Trade-off |
|---:|---|---|
| 5,000 | about 1 hour | quicker reruns, but search is easier and techniques may look alike |
| 10,000 | about 2 hours | proposed |
| 20,000 | about 4 hours | harder search, slower to repeat |

Contextual chunk headers change the text, so that experiment pays the time again.

### Access rules

Which roles exist and who may read what. A proposal comes after the API keys.
