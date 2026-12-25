import csv
import json
import re
import runpy
import shutil
import subprocess
from pathlib import Path

import pytest

from ragbench.corpus import DATA

SITE = Path(__file__).resolve().parent.parent / "site"


@pytest.mark.skipif(not DATA.exists(), reason="needs the dataset")
def test_committed_page_matches_the_results():
    page = runpy.run_path(str(SITE / "build.py"))["build"]()
    assert (SITE / "index.html").read_text() == page, "run site/build.py"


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
def test_each_flick_goes_one_whole_step(tmp_path):
    page = tmp_path / "page.html"
    page.write_text((SITE / "index.html").read_text() + TWO_FLICKS)
    command = ["google-chrome", "--headless=new", f"--user-data-dir={tmp_path}/profile"]
    command += ["--virtual-time-budget=7000", "--dump-dom", page.as_uri()]
    shown = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60).stdout
    chosen = re.search(r"<title>step (\d+), page at (.+?)</title>", shown)
    assert chosen is not None
    assert (int(chosen[1]), round(float(chosen[2]), 2)) == (2, 2)
