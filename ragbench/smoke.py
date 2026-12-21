"""Smoke test against the real providers: one question each, then one forced fallback.

    uv run --env-file .env python -m ragbench.smoke
"""

import os
import sys
import tempfile
from pathlib import Path

from openai.types.chat import ChatCompletionMessageParam

from ragbench.llm import Completion, LLMClient, Provider, load_providers
from ragbench.stub import stub_provider

ROOT = Path(__file__).resolve().parent.parent
QUESTION: list[ChatCompletionMessageParam] = [
    {"role": "user", "content": "In one short sentence, what is role-based access control?"}
]


def describe(answer: Completion) -> str:
    source = "cache" if answer.cached else "live"
    return (
        f"OK [{source}] {answer.provider} {answer.model} {answer.latency_s:.1f}s "
        f"{answer.prompt_tokens}+{answer.completion_tokens} tokens: {answer.text.strip()}"
    )


def main() -> int:
    providers = load_providers(ROOT / "providers.toml")
    ready = [p for p in providers if os.environ.get(p.api_key_env)]
    failed = False

    for provider in providers:
        if provider not in ready:
            print(f"{provider.name}: skipped, {provider.api_key_env} is not set")
            continue
        try:
            print(describe(LLMClient([provider], ROOT / ".cache" / "llm").chat(QUESTION)))
        except Exception as error:  # report every provider, not just the first broken one
            print(f"{provider.name}: FAILED {type(error).__name__}: {error}")
            failed = True

    if not ready:
        print("forced fallback: skipped, no keys yet")
        return 1

    # A fresh cache, so the request really goes out: a stub that always says 429, then real ones.
    os.environ["STUB_API_KEY"] = "unused"
    with stub_provider(status=429) as (url, requests), tempfile.TemporaryDirectory() as cache:
        limited = Provider("stub-limited", url, "STUB_API_KEY", "none")
        try:
            answer = LLMClient([limited, *ready], Path(cache)).chat(QUESTION)
            print(f"forced fallback ({len(requests)} request hit the 429): {describe(answer)}")
        except Exception as error:
            print(f"forced fallback: FAILED {type(error).__name__}: {error}")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
