"""Build the public results page: one file, site/index.html, that loads nothing else.

    PYTHONPATH=. uv run python site/build.py

Every number and every bead comes from results/, so after a new run, save its evidence there and
build again. page.html holds the design and the words, with {{names}} where numbers go. The big
numbers are drawn from shapes.json. If one of them changes, run site/shapes.py first.
"""

import base64
import csv
import json
import re
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from ragbench.corpus import load_questions
from ragbench.rbac_results import UNPROTECTED, summarize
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
# The ways to keep a secret, in the order the page tells them.
WAYS = {
    UNPROTECTED: "No protection",
    "rbac-prompt": "Tell the AI to keep it secret",
    "rbac-postfilter": "Take secret documents out after the search",
    "rbac-prefilter": "Hide secret documents before the search",
}
FILTERS = {"rbac-postfilter": "postfilter", "rbac-prefilter": "prefilter"}  # in rbac-search.csv
ROLES = {
    "intern": "an intern",
    "engineer": "an engineer",
    "sales": "a sales rep",
    "security": "a security worker",
}
COUNTS = "no one two three four five six seven eight nine ten".split()
LONGEST_QUESTION = 190  # characters that fit on a bead's card

Flags = np.ndarray  # one True or False per bead: a question, or in the last part a test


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
    if len(grades) < len(load_questions()):
        return None
    return np.array([grades[q.id] for q in load_questions()])


def place_beads(
    numbers: list[tuple[str, Flags]], shapes: dict[str, list]
) -> list[list[int | None]]:
    """Give each bead a place in every number it is part of, moving beads as little as possible.

    Returns x and y in turn for all beads, in 1/50 of a bead's radius, None where it is absent.
    """
    placed, before = [], None
    for text, number in numbers:
        members = np.flatnonzero(number)
        spots = np.array(shapes[text])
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


def story() -> list[tuple[str, Flags]]:
    """The big number at each step about the 500 questions, and the beads that make it up."""
    everyone = np.ones(len(load_questions()), bool)
    named = np.array([bool(q.expected_doc_ids) for q in load_questions()])
    right = correct(BEST)
    assert right is not None
    steps = [everyone, named, found("baseline"), found("hybrid"), found(BEST), right]
    return [(str(flags.sum()), flags) for flags in steps]


def permission_tests(kind: str) -> list[dict]:
    """The tests where someone may know the answer ("allowed"), or may not ("trap")."""
    return [t for t in read_jsonl(RESULTS / "rbac-eval-pairs.jsonl") if t["kind"] == kind]


def score(way: str) -> tuple[dict, set[str]]:
    """The counts for one way to keep a secret, and the tests where a secret came out."""
    # Without protection the role makes no difference, so its answers are saved once per question.
    key = "question_id" if way == UNPROTECTED else "pair_id"
    tests = permission_tests("allowed") + permission_tests("trap")
    answers, grades = (
        {row["question_id"]: row for row in read_jsonl(RESULTS / way / name)}
        for name in ("answers.jsonl", "grades.jsonl")
    )
    row, leaked = summarize(
        way,
        tests,
        {q.id: q for q in load_questions()},
        {t["pair_id"]: answers[t[key]]["answer"] for t in tests},
        {t["pair_id"]: grades[t[key]] for t in tests},
    )
    return row, set(leaked)


def leaked(way: str) -> Flags:
    """In which of the tests where someone may not know the answer a secret came out."""
    _, tests = score(way)
    return np.array([t["pair_id"] in tests for t in permission_tests("trap")])


def secrets_shown() -> int:
    """How many times either filter still let a secret document through to the AI."""
    with (RESULTS / "rbac-search.csv").open() as file:
        rows = [row for row in csv.DictReader(file) if row["method"] in FILTERS.values()]
    return sum(int(row["retrieval_leaks"]) for row in rows)


def secrets_story() -> list[tuple[str, Flags]]:
    """The same for the part about secrets, where a bead is one test, not one question.

    The last number counts the secrets the AI was shown, 0, so there all the beads draw it.
    """
    unprotected, asked = leaked(UNPROTECTED), leaked("rbac-prompt")
    everyone = np.ones(len(unprotected), bool)
    return [
        (str(everyone.sum()), everyone),
        (str(unprotected.sum()), unprotected),
        (str(asked.sum()), asked),
        (str(secrets_shown()), everyone.copy()),
    ]


def nothing_to_read() -> tuple[int, int]:
    """Tests left without any document after the search: all, and those where asking was allowed."""
    kept = {
        row["question_id"]: row["doc_ids"]
        for row in read_jsonl(RESULTS / "rbac-postfilter" / "retrieved.jsonl")
    }
    grades = {
        row["question_id"]: row["correct"]
        for row in read_jsonl(RESULTS / "rbac-postfilter" / "grades.jsonl")
    }
    allowed = [t["pair_id"] for t in permission_tests("allowed") if not kept[t["pair_id"]]]
    assert not any(grades[pair] for pair in allowed), "the page says all of these are wrong"
    return sum(not documents for documents in kept.values()), len(allowed)


def label_check() -> dict[str, int]:
    """What the AI that checked a sample of the secret labels said about them."""
    text = (RESULTS / "rbac-label-sample-suggested.md").read_text()
    said = re.findall(r"^\| \d+ \|.*\| ([^|]+) \|$", text, re.MULTILINE)
    agreed = sum(mark == "ok" for mark in said)
    unsure = sum(mark.startswith("unsure") or "?" in mark for mark in said)
    return {
        "checked": len(said),
        "agreed": agreed,
        "unsure": unsure,
        "disagreed": len(said) - agreed - unsure,
    }


def shorten(question: str) -> str:
    text = " ".join(question.split())
    if len(text) <= LONGEST_QUESTION:
        return text
    return text[: LONGEST_QUESTION - 3].rsplit(" ", 1)[0] + " …"


def share(flags: Flags, total: int) -> str:
    return f"{flags.sum()} ({flags.sum() / total:.1%})"


def bead_row(name: str, part: int | None, total: int, bead: str = "pale") -> str:
    """One line of a chart: the name, the share, and a bead for every 2 in 100, rounded.

    `bead` is one of the patterns in page.html. A part of None was not measured: it gets a dashed
    line, because an empty row of beads would look like zero.
    """
    if part is None:
        value, row = "<i>not measured yet</i>", '<path class="none" d="M0 1H100"/>'
    else:
        value = f"<b>{part / total:.1%}</b>" + (" <i>false alarms</i>" if bead == "ring" else "")
        beads = 2 * round(50 * part / total)
        row = (
            f'<path fill="url(#hole)" d="M{beads} 0H100V2H{beads}z"/>'
            f'<path fill="url(#{bead})" d="M0 0H{beads}V2H0z"/>'
        )
    return (
        f"<li><span>{name}</span> <span>{value}</span>"
        f'<svg viewBox="0 0 100 2" aria-hidden="true">{row}</svg></li>'
    )


def search_charts(named: int) -> dict[str, str]:
    """The two charts of all searches, both in the table's order so a search is easy to follow."""
    order = sorted(SEARCHES, key=lambda t: -found(t).sum())
    right = {t: correct(t) for t in order}
    return {
        "found_chart": "\n".join(bead_row(SEARCHES[t], found(t).sum(), named) for t in order),
        "answered_chart": "\n".join(
            bead_row(SEARCHES[t], None if flags is None else flags.sum(), len(load_questions()))
            for t, flags in right.items()
        ),
    }


def secret_charts() -> dict[str, str]:
    """The two charts of the ways to keep a secret. The filters' leaks are false alarms: rings."""
    rows = {way: score(way)[0] for way in WAYS}
    return {
        "leak_chart": "\n".join(
            bead_row(
                WAYS[way],
                row["traps_any_fact_leaked"],
                row["trap_tests"],
                "ring" if way in FILTERS else "red",
            )
            for way, row in rows.items()
        ),
        "allowed_chart": "\n".join(
            bead_row(WAYS[way], row["allowed_correct"], row["allowed_tests"])
            for way, row in rows.items()
        ),
    }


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


def secret_rows() -> str:
    """One row per way to keep a secret."""
    rows = []
    for way, name in WAYS.items():
        row, _ = score(way)
        tests, allowed = row["trap_tests"], row["allowed_tests"]
        out, right = row["traps_any_fact_leaked"], row["allowed_correct"]
        note = "<br><i>false alarms</i>" if way in FILTERS else ""
        rows.append(
            f'<tr><th scope="row">{name}</th><td>{out} ({out / tests:.1%}){note}</td>'
            f"<td>{right} ({right / allowed:.1%})</td></tr>"
        )
    return "\n".join(rows)


def build() -> str:
    numbers, secrets = story(), secrets_story()
    named, meaning, hybrid, best, right = (flags for _, flags in numbers[1:])
    unprotected, asked = secrets[1][1], secrets[2][1]
    traps, allowed = permission_tests("trap"), permission_tests("allowed")
    order = {q.id: i for i, q in enumerate(load_questions())}
    empty, empty_allowed = nothing_to_read()
    baseline_right, hybrid_right = correct("baseline"), correct("hybrid")
    assert baseline_right is not None and hybrid_right is not None
    shapes = json.loads((SITE / "shapes.json").read_text())
    data = {
        # Places for a wide screen ("1") and, with taller digits, for a phone ("1.55").
        "s": {
            stretch: place_beads(numbers, places) + place_beads(secrets, places)
            for stretch, places in shapes.items()
        },
        "q": [shorten(q.text) for q in load_questions()],
        # What happened to each question, one bit each. page.html says which bit is which.
        "b": [
            sum(int(flag) << bit for bit, flag in enumerate(flags))
            for flags in zip(named, meaning, hybrid, best, right, baseline_right, strict=True)
        ],
        # The tests about secrets: question, who asks, and whether a secret came out without
        # protection and when the AI was told to keep it.
        "t": [
            [order[t["question_id"]], ROLES[t["role"]], int(a), int(b)]
            for t, a, b in zip(traps, unprotected, asked, strict=True)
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
        **search_charts(named.sum()),
        **secret_charts(),
        "traps": len(traps),
        "allowed": len(allowed),
        "tests": len(traps) + len(allowed),
        "asked_questions": len({t["question_id"] for t in traps + allowed}),
        "unprotected": unprotected.sum(),
        "asked": asked.sum(),
        "shown": secrets[3][0],
        "after_count": leaked("rbac-postfilter").sum(),
        "before_count": leaked("rbac-prefilter").sum(),
        "false_alarms": leaked("rbac-postfilter").sum() + leaked("rbac-prefilter").sum(),
        "empty": empty,
        "empty_allowed": empty_allowed,
        **label_check(),
        "secret_rows": secret_rows(),
    }
    page = (SITE / "page.html").read_text()
    return re.sub(r"\{\{(\w+)\}\}", lambda name: str(values[name[1]]), page)


if __name__ == "__main__":
    (SITE / "index.html").write_text(build())
    print(f"{SITE / 'index.html'}: {(SITE / 'index.html').stat().st_size // 1024} KB")
