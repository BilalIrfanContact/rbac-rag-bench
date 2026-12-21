"""The same embedding model Colab used, on the laptop's CPU."""

import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from ragbench.vectors import MODEL, MODEL_REVISION

# The model card's recommended prefix for search queries. Documents get no prefix.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Embedder:
    def __init__(self) -> None:
        self.model = SentenceTransformer(MODEL, revision=MODEL_REVISION, device="cpu")

    def documents(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def query(self, question: str) -> np.ndarray:
        return self.documents([QUERY_PREFIX + question])[0]


def query_vectors(texts: list[str], cache: Path) -> list[tuple[np.ndarray, float]]:
    """Return (vector, seconds it took to embed) per text, embedding only the new ones.

    The file is shared by every technique. The seconds are kept so that search speed can
    include embedding time even when the vector is reused.
    """
    setup = f"{MODEL}@{MODEL_REVISION}|{QUERY_PREFIX}"
    known: dict[str, tuple[np.ndarray, float]] = {}
    if cache.exists():
        with np.load(cache) as saved:
            if str(saved["setup"]) == setup:
                pairs = zip(saved["vectors"], saved["seconds"].tolist(), strict=True)
                known = dict(zip(saved["texts"].tolist(), pairs, strict=True))

    missing = [text for text in dict.fromkeys(texts) if text not in known]
    if missing:
        embedder = Embedder()
        embedder.query("warm up")  # the first call is much slower and would skew the timing
        for text in missing:
            began = time.perf_counter()
            vector = embedder.query(text)
            known[text] = (vector, time.perf_counter() - began)
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            cache,
            setup=setup,
            texts=np.array(list(known)),
            vectors=np.stack([vector for vector, _ in known.values()]),
            seconds=np.array([seconds for _, seconds in known.values()]),
        )
    return [known[text] for text in texts]
