"""Download the benchmark dataset, pinned to one revision so numbers stay comparable."""

from pathlib import Path

from huggingface_hub import snapshot_download

REPO_ID = "NagaYu/clearance-bench"
REVISION = "0ff4169c80850ccce5fe7eb95efd24aa9516e8a2"
DEST = Path(__file__).resolve().parent.parent / "data" / "clearance-bench"

snapshot_download(REPO_ID, repo_type="dataset", revision=REVISION, local_dir=DEST)
print(f"Downloaded {REPO_ID}@{REVISION[:8]} to {DEST}")
