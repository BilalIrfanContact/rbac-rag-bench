from scripts.build_notebook import NOTEBOOK, build


def test_committed_notebook_matches_the_modules():
    assert NOTEBOOK.read_text() == build(), "run scripts/build_notebook.py"
