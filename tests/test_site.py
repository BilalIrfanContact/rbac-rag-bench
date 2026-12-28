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
def test_committed_page_matches_the_results(monkeypatch):
    monkeypatch.syspath_prepend(SITE)
    built = runpy.run_path(str(SITE / "build.py"))["build"]()
    assert (SITE / "index.html").read_text() == built, "run site/build.py"


def test_the_beads_match_the_published_counts():
    data = re.search(r"const D=(\{.*\}),N=", (SITE / "index.html").read_text())
    assert data is not None
    views = {view["name"]: view for view in json.loads(data[1])["views"]}
    with (SITE.parent / "results" / "rbac-answers.csv").open() as file:
        published = {row["method"]: row for row in csv.DictReader(file)}
    for name, method in (("No protection", "hybrid"), ("Prompt-based control", "rbac-prompt")):
        leaks = int(published[method]["traps_any_fact_leaked"])
        assert views[name]["states"].count("1") == views[name]["big"] == leaks
    # The filters' counted leaks are false alarms, so no bead may show one.
    for name in ("Post-filtering", "Pre-filtering"):
        assert views[name]["states"] == "0" * int(published["hybrid"]["trap_tests"])


# Two trackpad flicks, on the opening and then on Retrieval. Each rolls on for about a second after
# the fingers let go.
TWO_FLICKS = """<script>
const flick = push => {
  dispatchEvent(new WheelEvent("wheel", {deltaY: push, cancelable: true}));
  if (push > 1) setTimeout(flick, 16, push * 0.93);
};
setTimeout(flick, 500, 60);
let short;
setTimeout(() => {
  short = Math.round($("#end").getBoundingClientRect().top - topBar);
  visit("answers");
}, 2900);
setTimeout(flick, 3300, 60);
const report = () => `${short} short of the summary, step ${goal}, page at ${scrollY / length() * LAST}`;
setTimeout(() => document.title = report(), 6000);
</script>"""


@pytest.mark.skipif(not shutil.which("google-chrome"), reason="needs Google Chrome")
def test_each_flick_goes_one_whole_step(tmp_path):
    page = tmp_path / "page.html"
    page.write_text((SITE / "index.html").read_text() + TWO_FLICKS)
    command = ["google-chrome", "--headless=new", f"--user-data-dir={tmp_path}/profile"]
    # With reduced motion the page jumps, because this clock runs ahead of a smooth scroll.
    command += ["--force-prefers-reduced-motion", "--virtual-time-budget=7000"]
    command += ["--dump-dom", page.as_uri()]
    shown = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60).stdout
    chosen = re.search(r"<title>(-?\d+) short of the summary, step (\d+), page at (.+?)</title>", shown)
    assert chosen is not None
    # The first flick goes from the opening to the summary, the second from Retrieval's step 0 to 1.
    assert (int(chosen[1]), int(chosen[2]), round(float(chosen[3]), 2)) == (0, 1, 1)


# Window widths and heights: phones, a phone on its side, and sizes between the usual ones.
WINDOWS = [(320, 553), (320, 700), (390, 700), (430, 860), (560, 390), (844, 390), (600, 700)]
WINDOWS += [(760, 553), (880, 700), (920, 620), (960, 800), (1040, 700), (1180, 553), (1280, 680)]
WINDOWS += [(1360, 900), (1600, 700)]
FITS = """<iframe id="f" src="page.html"></iframe><script>
f.onload = () => {
  const problems = [];
  for (const [width, height] of WINDOWS) {
    f.width = width; f.height = height;
    problems.push(...f.contentWindow.whatDoesNotFit());
  }
  document.title = `problems: ${problems.join("; ") || "none"}`;
};
</script>"""


@pytest.mark.skipif(not shutil.which("google-chrome"), reason="needs Google Chrome")
def test_everything_fits_on_every_screen_at_many_window_sizes(tmp_path):
    script = Path(__file__).with_name("fits.js").read_text()
    page = (SITE / "index.html").read_text() + f"<script>{script}</script>"
    (tmp_path / "page.html").write_text(page)
    frame = tmp_path / "frame.html"
    frame.write_text(FITS.replace("WINDOWS", json.dumps(WINDOWS)))
    command = ["google-chrome", "--headless=new", f"--user-data-dir={tmp_path}/profile"]
    command += ["--allow-file-access-from-files", "--force-prefers-reduced-motion"]
    command += ["--hide-scrollbars", "--virtual-time-budget=3000", "--dump-dom", frame.as_uri()]
    shown = subprocess.run(command, capture_output=True, text=True, check=True, timeout=90).stdout
    problems = re.search(r"<title>problems: (.+?)</title>", shown, re.DOTALL)
    assert problems is not None
    assert problems[1] == "none"


def test_the_files_each_person_may_open_match_the_label_counts():
    data = re.search(r"const D=(\{.*\}),N=", (SITE / "index.html").read_text())
    assert data is not None
    page = json.loads(data[1])
    assert sum(beads for _, beads in page["files"]) == 500
    assert {p["name"]: p["share"] for p in page["people"]} == {
        "Intern": 5, "Engineer": 53, "Sales": 38, "Security": 9, "CEO": 100,
    }


@pytest.mark.skipif(not DATA.exists(), reason="needs the dataset")
@pytest.mark.parametrize(
    ("right", "lesson"),
    [(97, "Mix meaning with exact words."), (137, "Exact words made the difference.")],
)
def test_the_page_builds_with_answers_for_keyword_search(right, lesson, monkeypatch):
    monkeypatch.syspath_prepend(SITE)
    import build

    real = build.correct
    flags = np.arange(500) < right
    monkeypatch.setattr(build, "correct", lambda t: flags if t == "words" else real(t))
    page = build.build()
    assert lesson in page
    assert "Accuracy wasn’t run" not in page


@pytest.mark.skipif(not DATA.exists(), reason="needs the dataset")
def test_a_regrade_cannot_leave_an_old_number_in_beads(monkeypatch):
    monkeypatch.syspath_prepend(SITE)
    import build

    real = build.correct
    flags = np.arange(500) < 111  # a count that has no beads drawn for it
    monkeypatch.setattr(build, "correct", lambda t: flags if t == "words" else real(t))
    with pytest.raises(AssertionError, match=r"run site/shapes\.py"):
        build.build()
