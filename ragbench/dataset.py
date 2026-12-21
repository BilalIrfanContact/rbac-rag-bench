"""The benchmark dataset, pinned to one revision so numbers stay comparable.

    uv run python -m ragbench.dataset    # download into data/, 1.4 GB
"""

from pathlib import Path

from huggingface_hub import snapshot_download

REPO_ID = "onyx-dot-app/EnterpriseRAG-Bench"
REVISION = "69916e31c68aa5963c00248fd7f0bc12d04fd235"


def download(dest: Path) -> Path:
    """Fetch the dataset and return the path of the documents table."""
    snapshot_download(REPO_ID, repo_type="dataset", revision=REVISION, local_dir=dest)
    return dest / "data" / "documents" / "test.parquet"


if __name__ == "__main__":
    print(download(Path(__file__).resolve().parent.parent / "data" / "enterprise-rag-bench"))
