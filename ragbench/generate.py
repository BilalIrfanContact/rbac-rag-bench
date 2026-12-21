"""Answer prepared prompts with a model served by Ollama on the Colab GPU.

One question at a time, so each answer has a real response time. Answers are saved as they
arrive, so rerunning continues where a dropped session stopped. Standard library only.
"""

import json
import random
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

MODEL = "gpt-oss:20b"
URL = "http://localhost:11434/api/"
# Fixed for every technique, so answers compare.
THINK = "low"
OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 16384, "num_predict": 2048}

Ask = Callable[[list[dict]], dict]


def answer_prompts(prompts: Path, answers: Path, ask: Ask, limit: int | None = None) -> list[dict]:
    """Answer the prompts not answered yet, up to `limit` answers in total. Returns all.

    The order is shuffled with a fixed seed, so a partial run covers every kind of question.
    """
    queue = [json.loads(line) for line in prompts.read_text().splitlines() if line]
    random.Random(0).shuffle(queue)
    done = _read_complete_lines(answers)
    answered = {row["question_id"] for row in done}
    answers.parent.mkdir(parents=True, exist_ok=True)
    # Rewrite first: a dropped session can leave half a line that would spoil the next one.
    answers.write_text("".join(json.dumps(row) + "\n" for row in done))

    for prompt in queue[:limit]:
        if prompt["question_id"] in answered:
            continue
        row = {"question_id": prompt["question_id"], **ask(prompt["messages"])}
        with answers.open("a") as file:
            file.write(json.dumps(row) + "\n")
        done.append(row)
        print(f"{len(done)}/{len(queue[:limit])}: {row['seconds']:.1f}s", flush=True)
    return done


def ask_ollama(messages: list[dict]) -> dict:
    began = time.perf_counter()
    reply = _call("chat", model=MODEL, messages=messages, stream=False, think=THINK, options=OPTIONS)
    return {
        "answer": reply["message"]["content"],
        "seconds": time.perf_counter() - began,
        "prompt_tokens": reply.get("prompt_eval_count", 0),
        "output_tokens": reply.get("eval_count", 0),
        "model": MODEL,
    }


def _call(path: str, **body: object) -> dict:
    request = urllib.request.Request(URL + path, json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


def _read_complete_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return rows
