# rbac-rag-bench

A RAG benchmark for a company knowledge base with role-based access control. Employees
ask questions over internal documents, and each employee may only get answers from
documents their role is allowed to see, even when the answer exists elsewhere in the corpus.

The product is the numbers, not the app. Retrieval techniques run on the same questions and
report retrieval hit rate, answer accuracy, permission leaks, latency and cost, so a finding
reads like "reranking added 12 points but doubled latency".

## Setup

```sh
uv sync
cp .env.example .env   # then add your own keys
```

`.env` and `.cache/` are never committed.

## Commands

```sh
uv run pytest
uv run python -m ragbench.dataset        # download the dataset, 1.4 GB
uv run python -m ragbench.baseline       # search; needs the vectors in data/vectors
uv run python -m ragbench.hybrid         # the same, plus keyword search
uv run python -m ragbench.words          # keyword search alone
uv run python -m ragbench.rerank         # prints the steps for re-ranking
uv run python -m ragbench.headers        # needs its own vectors in data/vectors-headers
# then answer data/runs/baseline/prompts.jsonl with notebooks/generate_answers.ipynb on Colab
uv run --env-file .env python -m ragbench.grade baseline
uv run python -m ragbench.results baseline   # adds the row to results/results.csv, evidence to results/baseline/
PYTHONPATH=. uv run python site/build.py   # rebuilds the results page, site/index.html, from results/
uv run --env-file .env python -m ragbench.smoke   # spends a few real requests
```

`providers.toml` sets the fallback order and models. Dataset notes are in
[docs/dataset.md](docs/dataset.md), decisions are logged in [docs/decisions.md](docs/decisions.md),
every model and timing is in [docs/numbers.md](docs/numbers.md), and what went wrong is in
[docs/lessons.md](docs/lessons.md). How answers are graded, and how far to trust it, is in
[docs/judge.md](docs/judge.md).
