"""Word search alone: the keyword half of hybrid, without the search by meaning.

    uv run python -m ragbench.words    # needs the index that ragbench.hybrid builds
"""

import time

from ragbench.baseline import DATA
from ragbench.corpus import load_questions
from ragbench.keyword import KeywordIndex
from ragbench.passages import TOP_K, save_search
from ragbench.vectors import load_chunks


def main() -> None:
    questions = load_questions()
    index = KeywordIndex.open(DATA / "keyword-index")
    found = []
    for question in questions:
        began = time.perf_counter()
        best = index.top_chunks(question.text, TOP_K)
        found.append((time.perf_counter() - began, best))
    save_search("words", questions, found, load_chunks(DATA / "vectors"))


if __name__ == "__main__":
    main()
