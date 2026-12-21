"""The answering prompt. It must stay the same for every technique, so results compare."""

from ragbench.corpus import Question
from ragbench.runs import RUNS, Retrieval, write_jsonl

SYSTEM = (
    "You answer questions from a company's internal documents. Use only the passages given. "
    "If they do not contain the answer, say so. Be concise and include the specific names and "
    "numbers asked for."
)


def messages(question: str, retrieval: Retrieval) -> list[dict[str, str]]:
    passages = "\n\n".join(
        f"[{number}] ({p.source_type}) {p.title}\n{p.text}"
        for number, p in enumerate(retrieval.passages, start=1)
    )
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Passages:\n\n{passages}\n\nQuestion: {question}"},
    ]


def write_prompts(technique: str, questions: list[Question], retrievals: list[Retrieval]) -> None:
    by_id = {r.question_id: r for r in retrievals}
    write_jsonl(
        RUNS / technique / "prompts.jsonl",
        ({"question_id": q.id, "messages": messages(q.text, by_id[q.id])} for q in questions),
    )
