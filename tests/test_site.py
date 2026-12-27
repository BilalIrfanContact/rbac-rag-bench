import csv
import json
import re
import runpy
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from ragbench.corpus import DATA

SITE = Path(__file__).resolve().parent.parent / "site"


@pytest.mark.skipif(not DATA.exists(), reason="needs the dataset")
@pytest.mark.parametrize(
    ("builder", "page"), [("build.py", "index.html"), ("build_next.py", "next.html")]
)
def test_committed_page_matches_the_results(builder, page, monkeypatch):
    monkeypatch.syspath_prepend(SITE)
    built = runpy.run_path(str(SITE / builder))["build"]()
    assert (SITE / page).read_text() == built, f"run site/{builder}"


def test_the_beads_about_secrets_match_the_published_counts():
    page = (SITE / "index.html").read_text()
    data = re.search(r"const D=(\{.*\}),Q=", page)
    assert data is not None
    tests = json.loads(data[1])["t"]
    with (SITE.parent / "results" / "rbac-answers.csv").open() as file:
        published = {row["method"]: row for row in csv.DictReader(file)}
    for column, method in ((2, "hybrid"), (3, "rbac-prompt")):
        assert len(tests) == int(published[method]["trap_tests"])
        leaked = sum(test[column] for test in tests)
        assert leaked == int(published[method]["traps_any_fact_leaked"])


def test_the_beads_of_the_next_page_match_the_published_counts():
    data = re.search(r"const D=(\{.*\}),N=", (SITE / "next.html").read_text())
    assert data is not None
    views = {view["name"]: view for view in json.loads(data[1])["views"]}
    with (SITE.parent / "results" / "rbac-answers.csv").open() as file:
        published = {row["method"]: row for row in csv.DictReader(file)}
    for name, method in (("No protection", "hybrid"), ("Prompt only", "rbac-prompt")):
        leaks = int(published[method]["traps_any_fact_leaked"])
        assert views[name]["states"].count("1") == views[name]["big"] == leaks
    # The filters' counted leaks are false alarms, so no bead may show one.
    for name in ("Filter after search", "Filter before search"):
        assert views[name]["states"] == "0" * int(published["hybrid"]["trap_tests"])


# Two trackpad flicks. Each rolls on for about a second after the fingers let go.
TWO_FLICKS = """<script>
const flick = push => {
  dispatchEvent(new WheelEvent("wheel", {deltaY: push, cancelable: true}));
  if (push > 1) setTimeout(flick, 16, push * 0.93);
};
setTimeout(flick, 500, 60);
setTimeout(flick, 3000, 60);
setTimeout(() => document.title = `step ${goal}, page at ${scrollY / length() * LAST}`, 6000);
</script>"""


@pytest.mark.skipif(not shutil.which("google-chrome"), reason="needs Google Chrome")
# In next.html the first flick goes from the opening to the first step of Finding answers.
@pytest.mark.parametrize(("built", "steps"), [("index.html", 2), ("next.html", 1)])
def test_each_flick_goes_one_whole_step(built, steps, tmp_path):
    page = tmp_path / "page.html"
    page.write_text((SITE / built).read_text() + TWO_FLICKS)
    command = ["google-chrome", "--headless=new", f"--user-data-dir={tmp_path}/profile"]
    command += ["--virtual-time-budget=7000", "--dump-dom", page.as_uri()]
    shown = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60).stdout
    chosen = re.search(r"<title>step (\d+), page at (.+?)</title>", shown)
    assert chosen is not None
    assert (int(chosen[1]), round(float(chosen[2]), 2)) == (steps, steps)


def test_the_files_each_person_may_open_match_the_label_counts():
    data = re.search(r"const D=(\{.*\}),N=", (SITE / "next.html").read_text())
    assert data is not None
    page = json.loads(data[1])
    assert sum(beads for _, beads in page["files"]) == 500
    assert {p["name"]: p["share"] for p in page["people"]} == {
        "Intern": 5, "Engineer": 53, "Sales": 38, "Security": 9, "CEO": 100,
    }


@pytest.mark.skipif(not DATA.exists(), reason="needs the dataset")
@pytest.mark.parametrize(
    ("right", "lesson"),
    [(110, "Mix meaning with exact words."), (130, "Exact words made the difference.")],
)
def test_the_next_page_builds_with_answers_for_keyword_search(right, lesson, monkeypatch):
    monkeypatch.syspath_prepend(SITE)
    import build_next

    real = build_next.correct
    flags = np.arange(500) < right
    monkeypatch.setattr(build_next, "correct", lambda t: flags if t == "words" else real(t))
    page = build_next.build()
    assert lesson in page
    assert "answers weren’t run" not in page
