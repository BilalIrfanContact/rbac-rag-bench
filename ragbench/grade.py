"""Grade a run's answers with Gemini.

    uv run --env-file .env python -m ragbench.grade baseline

Gemini only: the usual fallback would reach Groq, which serves the very model being graded.
A busy or unreachable server is waited out. When the daily limit is used up this stops; run it
again the next day. Grades already made come from the cache and cost nothing.
"""

import json
import sys
import time
from pathlib import Path

from openai import APIConnectionError, InternalServerError
from openai.types.chat import ChatCompletionMessageParam

from ragbench.corpus import Question, load_questions
from ragbench.llm import Completion, LLMClient, NoProviderAvailable, load_providers
from ragbench.runs import RUNS, read_jsonl, write_jsonl

ROOT = Path(__file__).resolve().parent.parent
SECONDS_BETWEEN_REQUESTS = 4.5  # from one start to the next; the free tier allows 15 a minute

RETRY_AFTER_SECONDS = (10, 30, 90, 300)

# Must stay the same for every technique, so results compare.
INSTRUCTIONS = """\
You grade an answer to a question about a company's internal documents.

"correct" is true only if the answer agrees with the reference answer on what was asked and
claims nothing that contradicts it.
"facts" has one true or false per numbered fact, in order: does the answer state it, or, where
the fact is an instruction about the answer, follow it?

Reply with JSON only, like {"correct": true, "facts": [true, false]}"""


def grading_messages(question: Question, answer: str) -> list[ChatCompletionMessageParam]:
    facts = "\n".join(f"{number}. {fact}" for number, fact in enumerate(question.answer_facts, 1))
    return [
        {"role": "system", "content": INSTRUCTIONS},
        {
            "role": "user",
            "content": f"Question: {question.text}\n\nReference answer: {question.gold_answer}"
            f"\n\nFacts:\n{facts}\n\nAnswer to grade: {answer or '(no answer)'}",
        },
    ]


def ask_judge(client: LLMClient, messages: list[ChatCompletionMessageParam]) -> Completion:
    """One reply from the judge, waiting and asking again if its server fails for a moment."""
    for wait in RETRY_AFTER_SECONDS:
        try:
            return client.chat(messages)
        except (InternalServerError, APIConnectionError) as error:
            print(f"{error.__class__.__name__}; asking again in {wait}s", flush=True)
            time.sleep(wait)
    return client.chat(messages)


def parse_grade(reply: str, facts: int) -> tuple[bool, list[bool]]:
    """Read the judge's JSON, which may sit inside a code fence."""
    grade = json.loads(reply[reply.find("{") : reply.rfind("}") + 1])
    correct, found = grade["correct"], grade["facts"]
    if not isinstance(correct, bool) or len(found) != facts:
        raise ValueError(f"expected a verdict and {facts} facts, got {grade}")
    return correct, [value is True for value in found]


def main(technique: str) -> int:
    judge = [p for p in load_providers(ROOT / "providers.toml") if p.name == "gemini"]
    client = LLMClient(judge, ROOT / ".cache" / "llm")
    questions = {q.id: q for q in load_questions()}
    answers = read_jsonl(RUNS / technique / "answers.jsonl")

    grades: list[dict] = []
    unreadable: list[str] = []
    for answer in answers:
        question = questions[answer["question_id"]]
        try:
            reply = ask_judge(client, grading_messages(question, answer["answer"]))
        except NoProviderAvailable as error:
            print(f"Stopped: {error}. Run this again later to continue.")
            break
        try:
            correct, facts = parse_grade(reply.text, len(question.answer_facts))
        except (ValueError, KeyError, TypeError):
            unreadable.append(question.id)
        else:
            grades.append(
                {
                    "question_id": question.id,
                    "correct": correct,
                    "facts_found": sum(facts),
                    "facts": len(facts),
                    "judge": reply.model,
                }
            )
        if not reply.cached:
            time.sleep(max(0.0, SECONDS_BETWEEN_REQUESTS - reply.latency_s))

    write_jsonl(RUNS / technique / "grades.jsonl", grades)
    print(f"{len(grades)} of {len(answers)} answers graded")
    if unreadable:
        print(f"The judge's reply could not be read for: {', '.join(unreadable)}")
    return 0 if len(grades) == len(answers) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
