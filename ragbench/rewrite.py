"""Prepare the prompts that make the answering model write search queries for each question.

    uv run python -m ragbench.rewrite

Three queries of different kinds, because plain rewordings came out nearly the same as the
question. Only the search uses them. The answering prompt keeps the original question.
Colab runs these prompts (notebooks/rewrite_questions.ipynb).
"""

from ragbench.corpus import load_questions
from ragbench.runs import RUNS, write_jsonl

# Frozen on 2026-12-23, after 5 examples were approved and before any hit rate was looked at.
INSTRUCTIONS = """\
You help search a company's internal documents: chats, emails, tickets, wiki pages, meeting notes \
and code. They often use other words than the question does. Write 3 search queries for the \
question, each of a different kind:
- KEYWORDS: a short keyword search. A few words, not a full sentence.
- TITLE: the title of a document that would answer the question. A guess is fine.
- PASSAGE: one sentence as that document might state the answer. A guess is fine.

Copy IDs, names, quoted phrases and technical terms exactly as the question writes them. Change \
only the wording around them.
Reply with these 3 lines and nothing else:
KEYWORDS: <keyword search>
TITLE: <document title>
PASSAGE: <sentence>"""


def main() -> None:
    path = RUNS / "rewrite" / "rewrite_prompts.jsonl"
    write_jsonl(
        path,
        (
            {
                "question_id": question.id,
                "messages": [
                    {"role": "system", "content": INSTRUCTIONS},
                    {"role": "user", "content": question.text},
                ],
            }
            for question in load_questions()
        ),
    )
    print(path)


if __name__ == "__main__":
    main()
