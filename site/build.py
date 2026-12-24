"""Build the public results page: one file, site/index.html, that loads nothing else.

    PYTHONPATH=. uv run python site/build.py

Every number and every bead comes from results/, so after a new run, save its evidence there and
build again. page.html holds the design and the words, with {{names}} where numbers go. The big
numbers are drawn from shapes.json. If one of them changes, run site/shapes.py first.
"""

import base64
import json
import re
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from ragbench.corpus import load_questions
from ragbench.runs import read_jsonl

SITE = Path(__file__).resolve().parent
RESULTS = SITE.parent / "results"

# The table's names. The story uses three of these: meaning, then exact words too, then re-ranked.
SEARCHES = {
    "baseline": "Meaning",
    "rewrite": "Meaning, question reworded by AI",
    "headers": "Meaning, document named on each passage",
    "rerank": "Meaning, best first",
    "hybrid": "Meaning + exact words",
    "words": "Exact words",
    "hybrid-rerank": "Meaning + exact words, best first",
}
BEST = "hybrid-rerank"
COUNTS = "no one two three four five six seven eight nine ten".split()
LONGEST_QUESTION = 190  # characters that fit on a bead's card

Flags = np.ndarray  # one True or False per question


def found(technique: str) -> Flags:
    """Which questions got at least one right document."""
    documents = {
        row["question_id"]: set(row["doc_ids"])
        for row in read_jsonl(RESULTS / technique / "retrieved.jsonl")
    }
    return np.array([bool(documents[q.id] & set(q.expected_doc_ids)) for q in load_questions()])


def correct(technique: str) -> Flags | None:
    """Which questions were answered correctly, or None while that is not fully graded."""
    path = RESULTS / technique / "grades.jsonl"
    if not path.exists():
        return None
    grades = {row["question_id"]: row["correct"] for row in read_jsonl(path)}
    return np.array([grades[q.id] for q in load_questions()])


def place_beads(numbers: list[Flags], shapes: dict[str, list]) -> list[list[int | None]]:
    """Give each question a place in every number it is part of, moving beads as little as possible.

    Returns x and y in turn for all questions, in 1/50 of a bead's radius, None where it is absent.
    """
    placed, before = [], None
    for number in numbers:
        members = np.flatnonzero(number)
        spots = np.array(shapes[shape_name(numbers, number)])
        now = np.full((len(number), 2), np.nan)
        if before is None:
            now[np.random.default_rng(5).permutation(len(number))] = spots
        else:
            scale = np.abs(spots).max(0) / np.nanmax(np.abs(before), 0)
            travel = ((spots[None] - (before[members] * scale)[:, None]) ** 2).sum(2)
            travel[np.isnan(before[members, 0])] = 0  # coming from the floor, any spot will do
            bead, spot = linear_sum_assignment(travel)
            now[members[bead]] = spots[spot]
        placed.append([None if np.isnan(v) else round(v * 50) for v in now.ravel()])
        before = now
    return placed


def shape_name(numbers: list[Flags], number: Flags) -> str:
    """The last number is still unknown, so all its beads form question marks."""
    return "???" if number is numbers[-1] else str(number.sum())


def story() -> list[Flags]:
    """The beads that make up the big number at each step of the page."""
    everyone = np.ones(len(load_questions()), bool)
    named = np.array([bool(q.expected_doc_ids) for q in load_questions()])
    right = correct(BEST)
    assert right is not None
    return [everyone, named, found("baseline"), found("hybrid"), found(BEST), right, everyone.copy()]


def shorten(question: str) -> str:
    text = " ".join(question.split())
    if len(text) <= LONGEST_QUESTION:
        return text
    return text[: LONGEST_QUESTION - 3].rsplit(" ", 1)[0] + " …"


def share(flags: Flags, total: int) -> str:
    return f"{flags.sum()} ({flags.sum() / total:.1%})"


def table_rows(named: int) -> str:
    """One row per search, best first."""
    rows = []
    for technique in sorted(SEARCHES, key=lambda t: -found(t).sum()):
        right = correct(technique)
        answered = "<i>not measured yet</i>" if right is None else share(right, len(right))
        rows.append(
            f"<tr{' class="pick"' if technique == BEST else ''}>"
            f'<th scope="row">{SEARCHES[technique]}</th>'
            f"<td>{share(found(technique), named)}</td><td>{answered}</td></tr>"
        )
    return "\n".join(rows)


def build() -> str:
    numbers = story()
    _, named, meaning, hybrid, best, right, _ = numbers
    baseline_right, hybrid_right = correct("baseline"), correct("hybrid")
    assert baseline_right is not None and hybrid_right is not None
    shapes = json.loads((SITE / "shapes.json").read_text())
    data = {
        # Places for a wide screen ("1") and, with taller digits, for a phone ("1.55").
        "s": {stretch: place_beads(numbers, shapes[stretch]) for stretch in shapes},
        "q": [shorten(q.text) for q in load_questions()],
        # What happened to each question, one bit each. page.html says which bit is which.
        "b": [
            sum(int(flag) << bit for bit, flag in enumerate(flags))
            for flags in zip(named, meaning, hybrid, best, right, baseline_right, strict=True)
        ],
    }
    values = {
        "font": base64.b64encode((SITE / "font" / "figtree.woff2").read_bytes()).decode(),
        "data": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "named": named.sum(),
        "unnamed": (~named).sum(),
        "meaning": meaning.sum(),
        "meaning_missed": (named & ~meaning).sum(),
        "hybrid": hybrid.sum(),
        "hybrid_gained": (hybrid & ~meaning).sum(),
        "hybrid_lost": (meaning & ~hybrid).sum(),
        "best": best.sum(),
        "best_gained": (best & ~hybrid).sum(),
        "best_lost": (hybrid & ~best).sum(),
        "correct": right.sum(),
        "found_wrong": (best & ~right).sum(),
        "lucky": (right & ~best).sum(),
        "best_accuracy": f"{right.mean():.1%}",
        "hybrid_accuracy": f"{hybrid_right.mean():.1%}",
        "count": COUNTS[len(SEARCHES)],
        "rows": table_rows(named.sum()),
    }
    page = (SITE / "page.html").read_text()
    return re.sub(r"\{\{(\w+)\}\}", lambda name: str(values[name[1]]), page)


if __name__ == "__main__":
    (SITE / "index.html").write_text(build())
    print(f"{SITE / 'index.html'}: {(SITE / 'index.html').stat().st_size // 1024} KB")
