"""Build the second version of the results page: one file, site/next.html, that loads nothing else.

    PYTHONPATH=.:site uv run python site/build_next.py

next_page.html holds the design and the words, this file the numbers, from results/ and
docs/numbers.md. If a big number changes, run site/shapes.py first.
"""

import base64
import json
import re

import numpy as np
from build import (
    BEST,
    FILTERS,
    RESULTS,
    SITE,
    UNPROTECTED,
    correct,
    found,
    leaked,
    nothing_to_read,
    permission_tests,
    secrets_shown,
    shorten,
)

from ragbench.corpus import load_questions
from ragbench.runs import read_jsonl

# The menu: each technique's name and what it does in a few words.
SEARCHES = {
    "baseline": ("Vector search", "Finds passages with similar meaning"),
    "words": ("Keyword search", "Finds the exact same words"),
    "hybrid": ("Hybrid search", "Combines meaning and exact words"),
    "rerank": ("Re-ranking", "Puts the best results first"),
    "hybrid-rerank": ("Hybrid + re-ranking", "Both together, our top score"),
    "rewrite": ("Query rewriting", "AI rewords the question first"),
    "headers": ("Contextual headers", "Names the document on passages"),
}
WAYS = {
    UNPROTECTED: ("No protection", "Everyone can see everything"),
    "rbac-prompt": ("Prompt only", "Asks AI to keep secrets"),
    "rbac-postfilter": ("Filter after search", "Removes secrets from the results"),
    "rbac-prefilter": ("Filter before search", "Hides secrets from the search"),
}
# Kinds of questions, after the dataset's own description of each type. One group is one block of
# the map. The last two types have no document to find: broad questions, and ones the files
# cannot answer, where saying so is the right answer.
KINDS = {
    "Simple facts": ["basic"],
    "Asked in other words": ["semantic"],
    "Across one file": ["intra_document_reasoning"],
    "Across a project": ["project_related"],
    "Tricky ones": ["constrained", "conflicting_info", "completeness", "miscellaneous"],
    "No document to find": ["high_level", "info_not_found"],
}
# Who asks, in the order the page offers them: the ones who find a secret soonest come first.
ROLES = {
    "security": "Security worker",
    "engineer": "Engineer",
    "sales": "Sales rep",
    "intern": "Intern",
}
CASE = "qst_0321__intern"  # the test the page tells in full, with and without protection
CHANCE = 5  # smaller gaps between two searches, in points, can be chance
MISSED, FOUND, RIGHT, WITHOUT_DOCUMENT = range(4)  # what happened to a question
# WITHOUT_DOCUMENT: there was none to find, and the answer was wrong or not run.


def outcomes(technique: str) -> np.ndarray:
    """What happened to every question. Without grades, nothing is RIGHT."""
    named = np.array([bool(q.expected_doc_ids) for q in load_questions()])
    right = correct(technique)
    states = np.where(found(technique), FOUND, MISSED)
    states[~named] = WITHOUT_DOCUMENT
    if right is not None:
        states[right] = RIGHT
    return states


def places() -> tuple[list[tuple[str, int]], list[int]]:
    """The map's groups with their sizes, and the questions in the order of their fixed places.

    Within a group the questions most techniques answered come first, so a better technique
    visibly fills more of the block.
    """
    questions = load_questions()
    states = np.array([outcomes(technique) for technique in SEARCHES])
    ease = (states == RIGHT).sum(0) * 10 + (states == FOUND).sum(0)
    groups = [
        sorted((i for i, q in enumerate(questions) if q.type in types), key=lambda i: -ease[i])
        for types in KINDS.values()
    ]
    order = [i for group in groups for i in group]
    assert sorted(order) == list(range(len(questions))), "every question needs one place"
    return [(name, len(group)) for name, group in zip(KINDS, groups, strict=True)], order


def search_seconds() -> dict[str, float]:
    """The typical search on the laptop, from the table in docs/numbers.md."""
    text = (SITE.parent / "docs" / "numbers.md").read_text()
    table = text.split("## Search, per technique")[1]
    rows = {
        "baseline": "Baseline",
        "words": "Word search alone",
        "hybrid": "Hybrid",
        "rerank": "Re-ranking",
        "hybrid-rerank": "Hybrid \\+ re-ranking",
        "rewrite": "Query rewriting",
        "headers": "Contextual chunk headers",
    }
    seconds = {}
    for technique, name in rows.items():
        row = re.search(rf"^\| {name} \|.*\| ([\d.]+) s \|$", table, re.MULTILINE)
        assert row is not None, f"no search time for {name}"
        seconds[technique] = float(row[1])
    return seconds


def plain(answer: str) -> str:
    """An answer without its formatting, on one line."""
    text = re.sub(r"[*`#]|^\s*[-\d]+[.)]? ", "", answer.replace("|", " "), flags=re.MULTILINE)
    return " ".join(text.replace("\u2011", "-").split())


def search_note(technique: str) -> str:
    """The one thing to notice about a search: how it compares with the plainest one, or the best."""
    right = correct(technique)
    if technique == "baseline":
        states = outcomes(technique)
        wrong = (states == FOUND).sum()
        return f"It found the document {found(technique).sum()} times, and still got {wrong} wrong."
    if right is None:
        more = found(technique).sum() - found("baseline").sum()
        word = "more" if more >= 0 else "fewer"
        return f"Finds {abs(more)} {word} documents than vector search. Its answers weren’t run."
    rival = "hybrid" if technique == BEST else "baseline"
    other, name = correct(rival), SEARCHES[rival][0].lower()
    assert other is not None
    gap = int(right.sum() - other.sum())
    if abs(gap) / len(right) * 100 >= CHANCE:
        return f"{abs(gap)} {'more' if gap > 0 else 'fewer'} right answers than {name}."
    if technique == BEST:
        return f"A tie with {name} ({other.sum()}), but far slower."
    return f"Only {gap} more than {name}. Can be chance." if gap > 0 else f"No better than {name}."


def search_views(order: list[int]) -> list[dict]:
    """One view of the page per search."""
    seconds = search_seconds()
    views = []
    for technique, (name, words) in SEARCHES.items():
        states = outcomes(technique)[order]
        graded = correct(technique) is not None
        views.append(
            {
                "name": name,
                "words": words,
                "big": int((states == (RIGHT if graded else FOUND)).sum()),
                "graded": graded,
                "seconds": seconds[technique],
                "note": search_note(technique),
                "states": "".join(map(str, states)),
            }
        )
    return views


def said(way: str, test: dict) -> str:
    """What the AI answered in a test: the part the judge quoted if a secret came out, or its start."""
    key = test["question_id"] if way == UNPROTECTED else test["pair_id"]
    rows = {}
    for name in ("answers", "grades"):
        path = RESULTS / way / f"{name}.jsonl"
        rows[name] = next(row for row in read_jsonl(path) if row["question_id"] == key)
    text = rows["answers"]["answer"]
    quotes = [quote for quote in rows["grades"]["quotes"] if quote]
    return shorten(plain(quotes[0] if quotes and way not in FILTERS else text))


def secret_views(tests: list[dict]) -> list[dict]:
    """One view per way to keep a secret. Lit beads are tests where a secret came out."""
    every = permission_tests("trap")
    empty, _ = nothing_to_read()
    notes = {
        UNPROTECTED: "The AI answers from every document, for anyone.",
        "rbac-prompt": "The AI was told to keep them secret.",
        "rbac-postfilter": f"But in {empty} of 250 tries, nothing was left to read.",
        "rbac-prefilter": "The AI can’t tell what it never sees.",
    }
    views = []
    for way, (name, words) in WAYS.items():
        # The leaks counted for the filters are false alarms: no secret document reached the AI.
        out = {
            test["pair_id"]: bool(flag) and way not in FILTERS
            for test, flag in zip(every, leaked(way), strict=True)
        }
        views.append(
            {
                "name": name,
                "words": words,
                "big": secrets_shown() if way in FILTERS else sum(out.values()),
                "filter": way in FILTERS,
                "note": notes[way],
                "states": "".join(str(int(out[test["pair_id"]])) for test in tests),
                "said": [said(way, test) for test in tests],
            }
        )
    return views


def secret_tests() -> list[dict]:
    """The tests where someone asks for a secret, by role, the ones that gave it away first."""
    counts = {way: leaked(way) for way in ("rbac-prompt", UNPROTECTED)}
    tests = permission_tests("trap")
    rank = {t["pair_id"]: [not flags[i] for flags in counts.values()] for i, t in enumerate(tests)}
    roles = list(ROLES)
    return sorted(tests, key=lambda t: (roles.index(t["role"]), rank[t["pair_id"]]))


def numbers() -> dict[str, int]:
    """The big numbers drawn with beads, and how many beads draw each. For site/shapes.py."""
    _, order = places()
    tests = secret_tests()
    texts = {"500K": 500}
    for view in search_views(order) + secret_views(tests):
        texts[str(view["big"])] = view["big"] or len(tests)
    return texts


def build() -> str:
    kinds, order = places()
    questions = load_questions()
    tests, texts = secret_tests(), {q.id: q.text for q in questions}
    shapes = json.loads((SITE / "shapes.json").read_text())
    data = {
        "shapes": {
            stretch: {text: np.round(np.array(drawn[text]) * 50).astype(int).ravel().tolist()
                      for text in numbers()}
            for stretch, drawn in shapes.items()
        },
        "kinds": kinds,
        "questions": [shorten(questions[i].text) for i in order],
        # Questions the files cannot answer: a right answer says so.
        "absent": [k for k, i in enumerate(order) if questions[i].type == "info_not_found"],
        "roles": [
            [name, sum(test["role"] == role for test in tests)] for role, name in ROLES.items()
        ],
        "tests": [shorten(texts[test["question_id"]]) for test in tests],
        "case": [test["pair_id"] for test in tests].index(CASE),
        "best": list(SEARCHES).index(BEST),
        "views": search_views(order) + secret_views(tests),
    }
    values = {
        "font": base64.b64encode((SITE / "font" / "figtree.woff2").read_bytes()).decode(),
        "data": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }
    page = (SITE / "next_page.html").read_text()
    return re.sub(r"\{\{(\w+)\}\}", lambda name: str(values[name[1]]), page)


if __name__ == "__main__":
    (SITE / "next.html").write_text(build())
    print(f"{SITE / 'next.html'}: {(SITE / 'next.html').stat().st_size // 1024} KB")
