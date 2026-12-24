import runpy
from pathlib import Path

import pytest

from ragbench.corpus import DATA

SITE = Path(__file__).resolve().parent.parent / "site"


@pytest.mark.skipif(not DATA.exists(), reason="needs the dataset")
def test_committed_page_matches_the_results():
    page = runpy.run_path(str(SITE / "build.py"))["build"]()
    assert (SITE / "index.html").read_text() == page, "run site/build.py"
