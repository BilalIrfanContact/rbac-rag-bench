"""Score shortlisted passages against their question with a re-ranking model.

Unlike an embedding, this model reads the question and a passage together, so nothing can be
prepared in advance. Colab runs it for every question; the laptop only times a few.
"""

import json
import time
from pathlib import Path

from sentence_transformers import CrossEncoder

MODEL = "BAAI/bge-reranker-base"
MODEL_REVISION = "2cfc18c9415c912f9d8155881c133215df768a70"
MAX_TOKENS = 512  # question and passage together; the end of a longer passage is not read


def load_model(device: str) -> CrossEncoder:
    return CrossEncoder(MODEL, revision=MODEL_REVISION, device=device, max_length=MAX_TOKENS)


def score(model: CrossEncoder, question: str, passages: list[str]) -> list[float]:
    """One score per passage, higher meaning a better answer to the question."""
    pairs = [(question, passage) for passage in passages]
    return model.predict(pairs, batch_size=16, show_progress_bar=False).tolist()


def score_shortlist(model: CrossEncoder, shortlist: Path, scores: Path) -> None:
    """Score every question of a shortlist file. The scores file appears only once complete."""
    questions = [json.loads(line) for line in shortlist.read_text().splitlines()]
    began = time.perf_counter()
    rows = []
    for number, row in enumerate(questions, start=1):
        rows.append(
            {
                "question_id": row["question_id"],
                "chunks": row["chunks"],
                "scores": score(model, row["question"], row["passages"]),
            }
        )
        if number % 50 == 0:
            print(f"{number}/{len(questions)}: {time.perf_counter() - began:.0f}s", flush=True)
    scores.write_text("".join(json.dumps(row) + "\n" for row in rows))
