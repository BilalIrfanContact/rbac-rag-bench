from pathlib import Path

import openai
import pytest

from ragbench.llm import LLMClient, NoProviderAvailable, Provider
from ragbench.stub import stub_provider


@pytest.fixture(autouse=True)
def api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STUB_API_KEY", "unused")


def provider(name: str, url: str) -> Provider:
    return Provider(name, url, "STUB_API_KEY", "model")


def ask(client: LLMClient):
    return client.chat([{"role": "user", "content": "question"}])


def test_falls_back_when_limited_and_does_not_ask_again(tmp_path: Path) -> None:
    with stub_provider(429) as (limited, limited_requests), stub_provider() as (ok, ok_requests):
        client = LLMClient([provider("first", limited), provider("second", ok)], tmp_path)
        first, again = ask(client), ask(client)

    assert (first.provider, first.cached) == ("second", False)
    assert (again.provider, again.cached) == ("second", True)
    assert len(limited_requests) == len(ok_requests) == 1


def test_other_errors_are_not_hidden_by_fallback(tmp_path: Path) -> None:
    with stub_provider(401) as (broken, _), stub_provider() as (ok, ok_requests):
        client = LLMClient([provider("first", broken), provider("second", ok)], tmp_path)
        with pytest.raises(openai.AuthenticationError):
            ask(client)

    assert ok_requests == []


def test_reports_when_every_provider_is_limited(tmp_path: Path) -> None:
    with stub_provider(429) as (url, _):
        with pytest.raises(NoProviderAvailable, match="HTTP 429"):
            ask(LLMClient([provider("only", url)], tmp_path))
