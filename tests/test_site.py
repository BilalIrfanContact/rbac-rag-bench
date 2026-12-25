import csv
import json
import re
import runpy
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
