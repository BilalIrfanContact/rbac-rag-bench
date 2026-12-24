"""Contextual chunk headers: the baseline's search, over chunks embedded with their document's name.

    # embed with notebooks/embed_corpus.ipynb on Colab, HEADERS = True, then
    rclone copy bench:headers/vectors data/vectors-headers
    uv run python -m ragbench.headers

Only the vectors differ. The model still gets the same chunk text as with the baseline.
"""

import json

from ragbench.baseline import DATA, search
from ragbench.corpus import load_questions
from ragbench.passages import TOP_K, save_search

VECTORS = DATA / "vectors-headers"


def main() -> None:
    if not json.loads((VECTORS / "manifest.json").read_text()).get("headers"):
        raise ValueError(f"{VECTORS} was embedded without headers")
    questions = load_questions()
    save_search("headers", questions, *search(questions, TOP_K, VECTORS))


if __name__ == "__main__":
    main()
