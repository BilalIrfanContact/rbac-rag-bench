"""Prepare the prompts that make the answering model reword each question for the search.

    uv run python -m ragbench.rewrite

Only the search uses the rewordings. The answering prompt keeps the original question.
Colab runs these prompts (notebooks/rewrite_questions.ipynb).
"""

from ragbench.corpus import load_questions
from ragbench.runs import RUNS, write_jsonl

# A draft until the sample is approved; then frozen before any hit rate is looked at.
INSTRUCTIONS = """\
You help search a company's internal documents: chats, emails, tickets, wiki pages, meeting notes \
and code. Rewrite the question in 3 different ways, so that the search also finds documents that \
use other words than the question does.
- Use the words such a document would probably use, and vary them between the 3 rewrites.
- Keep the meaning. Keep every name, date, number and product term exactly as written.
- Do not answer the question. Do not add facts, names or numbers that are not in it.
Reply with the 3 rewrites, one per line, and nothing else."""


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
