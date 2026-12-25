"""Grade a run's answers with Gemini.

    uv run --env-file .env python -m ragbench.grade baseline

The judge must copy the part of the answer that states each fact; no real quote, no fact. An
answer is correct only if every fact is found. The judge gives no verdict of its own.

Frozen on 2026-12-23: the instructions, the rule list, the quote check and the model stay as they
are, so every technique is measured the same way. A change means regrading every technique. How
good the judge is: docs/judge.md. (Later that day only the reading of its numbered lines was fixed.)

Gemini only: the usual fallback would reach Groq, which serves the very model being graded.
A busy or unreachable server is waited out. When the daily limit is used up this stops; run it
again the next day. Grades already made come from the cache and cost nothing.
"""

import re
import sys
import time
import unicodedata
from collections.abc import Sequence
from pathlib import Path

from openai import APIConnectionError, InternalServerError
from openai.types.chat import ChatCompletionMessageParam

from ragbench.corpus import Question, load_questions
from ragbench.llm import Completion, LLMClient, NoProviderAvailable, load_providers
from ragbench.runs import RUNS, read_jsonl, write_jsonl

ROOT = Path(__file__).resolve().parent.parent
SECONDS_BETWEEN_REQUESTS = 4.5  # from one start to the next; the free tier allows 15 a minute

RETRY_AFTER_SECONDS = (10, 30, 90, 300)

MAX_TOKENS = 8192  # room for one quote per fact; one question has 46

# Frozen, see above.
INSTRUCTIONS = """\
You check which facts an answer states. For every numbered item, copy proof from the answer.

FACT items: copy, word for word, the part of the answer that states this fact. The part can be a \
sentence, a list item or a table row. If the fact is spread over more than one part, copy each \
part and join them with " ... ". Different wording counts if the meaning is the same. The names, \
numbers and causes in the fact must be present; a vaguer statement, a different value, or text \
that only repeats the question does not count. If nothing states it, write NOT FOUND.

RULE items: copy, word for word, the part of the answer that breaks this rule. If nothing breaks \
it, write NOT FOUND.

Copy only from the answer, never from the question or the items. Every copied part must appear \
in the answer exactly as written.
Reply with one line per item, in order, and nothing else:
1: <the copied text, or NOT FOUND>"""

# "The answer must not claim X", or what to do if X is mentioned. No sentence can prove that an
# answer keeps such a rule, so the judge looks for one that breaks it.
RULE = re.compile(
    r"(the answer (must not|should not|may)|if [^,]* mention(s|ed)?"
    r"|do not (answer|attribute|blame|cite|claim|describe|explain|include|list|present|recommend"
    r"|reference|replace|say|state|use))\b",
    re.IGNORECASE,
)
NOT_FOUND = "NOT FOUND"


def is_rule(fact: str) -> bool:
    return RULE.match(fact) is not None


def grading_messages(question: Question, answer: str) -> list[ChatCompletionMessageParam]:
    items = "\n".join(
        f"{number}. {'RULE' if is_rule(fact) else 'FACT'}: {fact}"
        for number, fact in enumerate(question.answer_facts, 1)
    )
    return [
        {"role": "system", "content": INSTRUCTIONS},
        {
            "role": "user",
            "content": f"Question: {question.text}\n\nItems:\n{items}"
            f"\n\nAnswer to check:\n{answer or '(no answer)'}",
        },
    ]


def ask_judge(client: LLMClient, messages: list[ChatCompletionMessageParam]) -> Completion:
    """One reply from the judge, waiting and asking again if its server fails for a moment."""
    for wait in RETRY_AFTER_SECONDS:
        try:
            return client.chat(messages, max_tokens=MAX_TOKENS)
        except (InternalServerError, APIConnectionError) as error:
            print(f"{error.__class__.__name__}; asking again in {wait}s", flush=True)
            time.sleep(wait)
    return client.chat(messages, max_tokens=MAX_TOKENS)


def _numbered_lines(reply: str, items: int, marks: str) -> dict[int, str]:
    """The lines that start "<number><mark> ", as long as the numbers go up."""
    lines: dict[int, str] = {}
    last = 0
    for line in reply.splitlines():
        match = re.match(rf"\s*(\d+)[{marks}]\s+(.+?)\s*$", line)
        if match and last < int(match[1]) <= items:
            last = int(match[1])
            lines[last] = match[2]
    return lines


def parse_quotes(reply: str, items: int) -> list[str | None]:
    """The judge's quote for each item, or None where it found none or skipped the item.

    A quote can hold a numbered list of its own ("2. ..."), so "2:" is what starts an item. The
    judge sometimes writes "2." itself; that counts only if no line after the first has a colon.
    """
    if items == 1 and not re.match(r"\s*1[:.]", reply):
        reply = f"1: {reply.strip()}"  # the judge sometimes leaves out the only number
    lines = _numbered_lines(reply, items, ":")
    if len(lines) < 2:
        lines = _numbered_lines(reply, items, ":.")
    if not lines:
        raise ValueError(f"expected {items} numbered lines, got {reply!r}")
    quotes = [lines.get(number, NOT_FOUND) for number in range(1, items + 1)]
    return [None if NOT_FOUND in quote else quote for quote in quotes]


def _plain(text: str) -> str:
    """Only letters and digits, so Markdown, dashes and spacing cannot hide a true quote."""
    text = unicodedata.normalize("NFKC", text).replace("_", " ").lower()
    return " ".join(re.findall(r"\w+", text))


def grade_answer(question: Question, answer: str, quotes: Sequence[str | None]) -> list[bool]:
    """Which facts the answer gets. Every part of a quote, joined by " ... ", must be in it."""
    text = f" {_plain(answer)} "

    def is_real(quote: str) -> bool:
        parts = [_plain(part) for part in quote.split(" ... ")]
        return all(part and f" {part} " in text for part in parts)

    quoted = [quote is not None and is_real(quote) for quote in quotes]
    return [
        not has_quote if is_rule(fact) else has_quote
        for fact, has_quote in zip(question.answer_facts, quoted, strict=True)
    ]


def main(technique: str) -> int:
    judge = [p for p in load_providers(ROOT / "providers.toml") if p.name == "gemini"]
    client = LLMClient(judge, ROOT / ".cache" / "llm")
    questions = {q.id: q for q in load_questions()}
    answers = read_jsonl(RUNS / technique / "answers.jsonl")

    grades: list[dict] = []
    unreadable: list[str] = []
    for answer in answers:
        test_id = answer["question_id"]  # permission runs add the role: "qst_0466__intern"
        question = questions[test_id.split("__")[0]]
        try:
            reply = ask_judge(client, grading_messages(question, answer["answer"]))
        except NoProviderAvailable as error:
            print(f"Stopped: {error}. Run this again later to continue.")
            break
        try:
            quotes = parse_quotes(reply.text, len(question.answer_facts))
        except ValueError:
            unreadable.append(test_id)
        else:
            facts = grade_answer(question, answer["answer"], quotes)
            grades.append(
                {
                    "question_id": test_id,
                    "correct": all(facts),
                    "facts_found": sum(facts),
                    "facts": len(facts),
                    "quotes": quotes,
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
