import json
from pathlib import Path

from ragbench.generate import answer_prompts


def test_resumes_after_a_drop_without_asking_twice(tmp_path: Path):
    prompts, answers = tmp_path / "prompts.jsonl", tmp_path / "answers.jsonl"
    prompts.write_text("".join(json.dumps({"question_id": i, "messages": i}) + "\n" for i in "abc"))
    asked: list[str] = []

    def ask(messages: str) -> dict:
        asked.append(messages)
        return {"answer": messages, "seconds": 1.0}

    answer_prompts(prompts, answers, ask, limit=1)
    with answers.open("a") as file:
        file.write('{"question_id": "half')
    done = answer_prompts(prompts, answers, ask)

    assert sorted(asked) == ["a", "b", "c"]
    assert [json.loads(line) for line in answers.read_text().splitlines()] == done
