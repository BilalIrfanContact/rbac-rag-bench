"""Download the benchmark dataset, pinned to one revision so numbers stay comparable."""

from pathlib import Path

from huggingface_hub import snapshot_download

REPO_ID = "onyx-dot-app/EnterpriseRAG-Bench"
REVISION = "69916e31c68aa5963c00248fd7f0bc12d04fd235"
DEST = Path(__file__).resolve().parent.parent / "data" / "enterprise-rag-bench"

snapshot_download(REPO_ID, repo_type="dataset", revision=REVISION, local_dir=DEST)
print(f"Downloaded {REPO_ID}@{REVISION[:8]} to {DEST}")
