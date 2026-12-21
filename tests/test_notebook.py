from scripts.build_notebook import NOTEBOOKS, build


def test_committed_notebooks_match_the_modules():
    for name, content in build().items():
        assert (NOTEBOOKS / name).read_text() == content, "run scripts/build_notebook.py"
