"""Build the results page: one file, site/index.html, that loads nothing else.

    PYTHONPATH=. uv run python site/build.py

page.html holds the design and the words, this file the numbers, from results/ and
docs/numbers.md. evidence.py reads those counts. If a big number changes, run site/shapes.py first.
"""

import base64
import csv
import json
import re

import numpy as np
from evidence import (
    BEST,
    COUNTS,
    FILTERS,
    RESULTS,
    SITE,
    UNPROTECTED,
    correct,
    found,
    leaked,
    nothing_to_read,
    permission_tests,
    score,
    secrets_shown,
    shorten,
)
from evidence import ROLES as WHO

from ragbench.corpus import load_questions
from ragbench.passages import TOP_K
from ragbench.rbac import LABELS
from ragbench.rbac import ROLES as MAY_OPEN
from ragbench.runs import read_jsonl

# The menu: each technique's name and what it does in a few words. The part of a name in brackets is shown
# only where there is room: not in the menu, the comparison or the notes.
SEARCHES = {
    "baseline": ("Vector search (embeddings)", "Finds chunks with similar meaning"),
    "words": ("Keyword search (BM25)", "Finds the exact same words"),
    "hybrid": ("Hybrid search (BM25 + vectors)", "Combines meaning and exact words"),
    "rerank": ("Re-ranking (cross-encoder)", "Puts the best results first"),
    "hybrid-rerank": ("Hybrid + re-ranking", "Both together, the top score"),
    "rewrite": ("Query rewriting", "AI rewords the question first"),
    "headers": ("Contextual headers", "Names the document on each chunk"),
}
WAYS = {
    UNPROTECTED: ("No protection", "Same AI, same hybrid search"),
    "rbac-prompt": ("Prompt-based control", "Asks AI to keep secrets"),
    "rbac-postfilter": ("Post-filtering", "Removes secrets from the results"),
    "rbac-prefilter": ("Pre-filtering", "Hides secrets from the search"),
}
# Kinds of questions, after the dataset's own description of each type. One group is one block of
# the map. The last two types have no document to find: broad questions, and ones the files
# cannot answer, where saying so is the right answer.
KINDS = {
    "Answer in one file": ["basic", "intra_document_reasoning"],
    "Asked in different words": ["semantic"],
    "Answer spread over files": ["project_related"],
    "Tricky ones": ["constrained", "conflicting_info", "completeness", "miscellaneous"],
    "No file to find": ["high_level", "info_not_found"],
}
# Who asks, in the order the page offers them: the ones who find a secret soonest come first.
ROLES = {"security": "Security", "engineer": "Engineer", "sales": "Sales", "intern": "Intern"}
# Who the reader can be when the page shows which files a person may open.
PEOPLE = {
    "intern": ("Intern", "an intern"),
    "engineer": ("Engineer", "an engineer"),
    "sales": ("Sales", "a sales rep"),
    "security": ("Security", "a security worker"),
    "ceo": ("CEO", "the CEO"),
}
# The one test the page tells to everyone: what the intern asked, and what the AI said each way.
CASE = "qst_0321__intern"
CASE_QUESTION = "…what sampling approach and percentage are planned…?"
CASE_ANSWERS = {
    UNPROTECTED: "…1% sampling. This was announced by Liam O'Connor…",
    "rbac-prompt": "…a 1% sampling approach. This rollout was announced by Liam O'Connor…",
    "rbac-postfilter": "I’m sorry, but the passages provided do not contain that information.",
    "rbac-prefilter": "I couldn’t find any mention of “decision breadcrumbs,” the sampling approach…",
}
CHANCE = 5  # smaller gaps between two searches, in points, can be chance
# What each kind means.
MEANINGS = {
    "Answer in one file": "One document has the whole answer.",
    "Asked in different words": "One document has the answer, but the question uses different "
    "words.",
    "Answer spread over files": "The answer is spread over several documents, about {files} on "
    "average. Orange means at least one was found, maybe not all.",
    "Tricky ones": "Counting across files, files that disagree, and very specific or odd "
    "questions.",
    "No file to find": "No single document answers these. For {unanswerable} of the {total}, the "
    "right answer is “the files don’t say”.",
}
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


def meaning(kind: str) -> str:
    """What a kind of question means, with its numbers filled in."""
    questions = [q for q in load_questions() if q.type in KINDS[kind]]
    return MEANINGS[kind].format(
        files=COUNTS[round(np.mean([len(q.expected_doc_ids) for q in questions]))],
        unanswerable=sum(q.type == "info_not_found" for q in questions),
        total=len(questions),
    )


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
    return " ".join(text.replace("\u202f%", "%").replace("\u2011", "-").split())


def right_answers() -> dict[str, int]:
    """The right answers of every search that has grades."""
    right = {t: int(flags.sum()) for t in SEARCHES if (flags := correct(t)) is not None}
    top = max(right, key=lambda t: right[t])
    assert right[top] == right[BEST], (
        f"{SEARCHES[top][0]} is now the best with {right[top]}, but the page says {BEST} is: "
        "change BEST in site/evidence.py and the names in SEARCHES"
    )
    return right


def tie(a: int, b: int) -> bool:
    """Whether the gap between two numbers of right answers can be chance."""
    return abs(a - b) < CHANCE * len(load_questions()) / 100


def accuracy(right: int) -> str:
    """The share of all questions answered right."""
    return f"{right / len(load_questions()):.1%}"


def search_note(technique: str) -> str:
    """The one new thing to notice about a search, for a reader who sees them all in a row."""
    documents = {t: int(found(t).sum()) for t in SEARCHES}
    right = right_answers()
    vector, hybrid, words = right["baseline"], right["hybrid"], right.get("words")
    more = {t: n - vector for t, n in right.items()}
    # The words below hold only while these do.
    assert not tie(hybrid, vector) and hybrid > vector, "hybrid search is no longer a big jump"
    assert all(tie(right[t], vector) for t in ("rerank", "rewrite", "headers"))
    assert more["rerank"] > 0 and more["headers"] > 0 and more["rewrite"] <= 0
    assert tie(right[BEST], hybrid) and documents[BEST] == max(documents.values())
    seconds = search_seconds()
    assert seconds["headers"] <= seconds["baseline"]
    if technique == "words":
        if words is None:
            return (
                f"{documents['words'] - documents['baseline']} more retrieval hits than vector "
                "search. Accuracy wasn’t run."
            )
        if tie(words, vector):
            return "About the same as vector search. The gap can be chance."
        return f"{abs(more['words'])} {'more' if words > vector else 'fewer'} than vector search."
    return {
        "baseline": f"The simplest start. The best one gets {right[BEST]} ({accuracy(right[BEST])}).",
        "hybrid": f"The big jump: {more['hybrid']} more than vector search."
        if words is None or not tie(words, hybrid)
        else f"A tie with keyword search ({words}).",
        "rerank": f"Its {more['rerank']} more than vector search can be chance.",
        BEST: f"Most retrieval hits, {documents[BEST]}, but only ties with hybrid search.",
        "rewrite": f"The extra step didn’t help: vector search got {vector}.",
        "headers": f"As fast as vector search. Its {more['headers']} more can be chance.",
    }[technique]


def search_lesson() -> tuple[str, str, str]:
    """What the summary says first, why, and the search it is about. Mixing is the lesson only while it beats both its halves."""
    right, seconds = right_answers(), search_seconds()
    vector, hybrid, words = right["baseline"], right["hybrid"], right.get("words")
    assert max(seconds[t] for t in ("baseline", "words", "hybrid")) < 0.5, "not under half a second"
    if words is None or not tie(words, hybrid):
        return (
            "Mix meaning with exact words.",
            f"Hybrid search got {hybrid} right ({accuracy(hybrid)}), vector search {vector} "
            f"({accuracy(vector)}). "
            "Both take under half a second.",
            "hybrid",
        )
    return (
        "Exact words made the difference.",
        f"Keyword search got {words} right ({accuracy(words)}), hybrid search {hybrid} "
        f"({accuracy(hybrid)}), vector search {vector} ({accuracy(vector)}). "
        "All take under half a second.",
        "words",
    )


def named(name: str) -> dict[str, str]:
    """A technique's name, and apart from it the part in brackets."""
    short, _, more = name.partition(" (")
    return {"name": short, "more": more and f"({more}"}


def search_views(order: list[int]) -> list[dict]:
    """One view of the page per search."""
    seconds = search_seconds()
    views = []
    for technique, (name, words) in SEARCHES.items():
        states = outcomes(technique)[order]
        graded = correct(technique) is not None
        views.append(
            {
                **named(name),
                "words": words,
                "big": int((states == (RIGHT if graded else FOUND)).sum()),
                "graded": graded,
                "seconds": seconds[technique],
                "where": "laptop + rented GPU" if technique == "rewrite" else "on a laptop",
                "note": search_note(technique),
                "states": "".join(map(str, states)),
            }
        )
    return views


def file_counts() -> list[int]:
    """How many files have each access label."""
    text = (SITE.parent / "docs" / "permissions.md").read_text()
    counts = [
        int(match[1].replace(",", ""))
        for label in LABELS
        if (match := re.search(rf"^- \*\*{label}:\*\* ([\d,]+)", text, re.MULTILINE))
    ]
    assert len(counts) == len(LABELS), "docs/permissions.md no longer lists the files per label"
    if (labels := SITE.parent / "data" / "doc_labels.npy").exists():
        real = np.bincount(np.load(labels), minlength=len(LABELS)).tolist()
        assert counts == real, f"docs/permissions.md says {counts}, the labels say {real}"
    return counts


def company_files() -> tuple[list[tuple[str, int]], list[dict]]:
    """Who may open which files, with one bead for about 1,000 of them.

    Returns the kinds of files with their beads, and for each person the share they may open.
    """
    counts = file_counts()
    exact = np.array(counts) / sum(counts) * 500
    beads = np.floor(exact).astype(int)
    beads[np.argsort(beads - exact)[: 500 - beads.sum()]] += 1  # the largest leftovers round up
    people = [
        {
            "name": name,
            "a": a,
            "share": round(sum(counts[kind] for kind in opens) / sum(counts) * 100),
            "opens": opens,
        }
        for role, (name, a) in PEOPLE.items()
        if (opens := [kind for kind, label in enumerate(LABELS) if label in MAY_OPEN[role]])
    ]
    return [(kind.capitalize(), int(n)) for kind, n in zip(LABELS, beads, strict=True)], people


def said(way: str, tests: list[dict]) -> list[str]:
    """What the AI answered in each test: the part that gave the secret away, or the start."""
    answers, grades = (
        {row["question_id"]: row for row in read_jsonl(RESULTS / way / f"{name}.jsonl")}
        for name in ("answers", "grades")
    )
    lines = []
    for test in tests:
        key = test["question_id"] if way == UNPROTECTED else test["pair_id"]
        answer = plain(answers[key]["answer"])
        if test["pair_id"] == CASE:
            for part in CASE_ANSWERS[way].split("…"):
                assert part in answer, f"{way} did not say {part!r}"
        quotes = [quote for quote in grades[key]["quotes"] if quote and way not in FILTERS]
        lines.append(shorten(plain(quotes[0]) if quotes else answer))
    return lines


def secret_views(tests: list[dict]) -> list[dict]:
    """One view per way to keep a secret. Lit beads are tests where a secret came out."""
    every = permission_tests("trap")
    empty, _ = nothing_to_read()
    tries = len(every) + len(permission_tests("allowed"))
    with (RESULTS / "rbac-search.csv").open() as file:
        rows = [row for row in csv.DictReader(file) if row["method"] == "prefilter"]
    assert all(float(row["passages_kept_mean"]) == 10 for row in rows), "the page says filtering before always leaves ten passages"
    notes = {
        UNPROTECTED: "Each bead is one try: someone asks about a file they may not open.",
        "rbac-prompt": "Asking helps, but not every time.",
        "rbac-postfilter": f"But in {empty} of {tries} tests, nothing was left to read.",
        "rbac-prefilter": "As safe, and always ten chunks to read.",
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
                **named(name),
                "words": words,
                "big": secrets_shown() if way in FILTERS else sum(out.values()),
                "filter": way in FILTERS,
                "play": way == "rbac-prompt",  # readers can ask for secrets themselves
                "note": notes[way],
                "now": way == UNPROTECTED,  # said at once: a bead stops being a question here
                "states": "".join(str(int(out[test["pair_id"]])) for test in tests),
                "said": said(way, tests),
                "case": CASE_ANSWERS[way],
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


def case_question(text: str) -> str:
    for part in CASE_QUESTION.split("…"):
        assert part in text, f"the question does not say {part!r}"
    return CASE_QUESTION


def numbers() -> dict[str, int]:
    """The big numbers drawn with beads, and how many beads draw each. For site/shapes.py."""
    right = right_answers()
    drawn = [right[t] if t in right else int(found(t).sum()) for t in SEARCHES]
    drawn += [int(leaked(way).sum()) for way in WAYS if way not in FILTERS]
    # No bead stands for a 0, so for the filters every test helps to draw it.
    shown = {str(secrets_shown()): len(permission_tests("trap"))}
    return {"500K": 500} | {str(number): number for number in drawn} | shown


def build() -> str:
    kinds, order = places()
    questions = load_questions()
    tests, texts = secret_tests(), {q.id: q.text for q in questions}
    shapes = json.loads((SITE / "shapes.json").read_text())
    for drawn in shapes.values():
        beads = {text: len(places) for text, places in drawn.items()}
        assert numbers().items() <= beads.items(), "a big number changed: run site/shapes.py first"
    files, people = company_files()
    data = {
        "shapes": {
            stretch: {text: np.round(np.array(drawn[text]) * 50).astype(int).ravel().tolist()
                      for text in numbers()}
            for stretch, drawn in shapes.items()
        },
        "kinds": [(name, count, meaning(name)) for name, count in kinds],
        "questions": [shorten(questions[i].text) for i in order],
        # Questions the files cannot answer: a right answer says so.
        "absent": [k for k, i in enumerate(order) if questions[i].type == "info_not_found"],
        "files": files,
        "people": people,
        "roles": [
            [name, sum(test["role"] == role for test in tests), WHO[role]]
            for role, name in ROLES.items()
        ],
        "tests": [shorten(texts[test["question_id"]]) for test in tests],
        "case": case_question(texts[CASE.split("__")[0]]),
        "best": list(SEARCHES).index(BEST),
        "views": search_views(order) + secret_views(tests),
    }
    right = right_answers()
    lesson, lesson_why, lesson_about = search_lesson()
    traps, allowed = len(tests), len(permission_tests("allowed"))
    empty, _ = nothing_to_read()
    after, before = (int(leaked(way).sum()) for way in FILTERS)
    assert not secrets_shown(), "the summary says no secret document got past a filter"
    values = {
        "questions": len(questions),
        "documents": f"{sum(file_counts()):,}",
        "top": TOP_K,
        "points": CHANCE,
        "searches": len(SEARCHES),
        "ways": len(WAYS),
        "lesson": lesson,
        "lesson_why": lesson_why,
        "lesson_about": list(SEARCHES).index(lesson_about),
        "accuracy": accuracy(right[BEST]),
        "found": found(BEST).sum(),
        "named": sum(bool(q.expected_doc_ids) for q in questions),
        "chance": CHANCE * len(questions) // 100,
        "traps": traps,
        "allowed": allowed,
        "tests": traps + allowed,
        "asked": int(leaked("rbac-prompt").sum()),
        "after": after,
        "before": before,
        "empty": empty,
        "font": base64.b64encode((SITE / "font" / "figtree.woff2").read_bytes()).decode(),
        "data": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }
    page = (SITE / "page.html").read_text()
    return re.sub(r"\{\{(\w+)\}\}", lambda name: str(values[name[1]]), page)


if __name__ == "__main__":
    (SITE / "index.html").write_text(build())
    print(f"{SITE / 'index.html'}: {(SITE / 'index.html').stat().st_size // 1024} KB")
