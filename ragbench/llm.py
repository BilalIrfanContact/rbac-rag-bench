"""One chat client over several OpenAI-compatible providers, with fallback and a disk cache.

    client = LLMClient(load_providers(Path("providers.toml")), Path(".cache/llm"))
    answer = client.chat([{"role": "user", "content": "Hi"}])

Every answer says which provider and model produced it. Check that before comparing two
benchmark runs: a fallback means a different model answered.
"""

import hashlib
import json
import logging
import os
import time
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from openai import APIStatusError, OpenAI
from openai.types.chat import ChatCompletionMessageParam

log = logging.getLogger(__name__)

# Statuses that mean "out of allowance here, try the next provider": 402 credits used up,
# 413 request above a per-minute token limit (Groq), 429 rate or daily limit.
LIMIT_STATUSES = frozenset({402, 413, 429})


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    api_key_env: str
    model: str


@dataclass(frozen=True)
class Completion:
    text: str
    provider: str
    model: str
    latency_s: float  # of the original request, also when served from the cache
    prompt_tokens: int
    completion_tokens: int
    cached: bool = False


class NoProviderAvailable(RuntimeError):
    """Every provider was either out of allowance or had no API key."""


def load_providers(path: Path) -> list[Provider]:
    """Read the providers from the TOML config, in fallback order."""
    config = tomllib.loads(path.read_text())
    return [Provider(name=name, **config["providers"][name]) for name in config["order"]]


class LLMClient:
    def __init__(self, providers: Sequence[Provider], cache_dir: Path) -> None:
        self.providers = list(providers)
        self.cache_dir = cache_dir

    def chat(
        self,
        messages: Sequence[ChatCompletionMessageParam],
        *,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> Completion:
        """Return a cached answer from any provider, else ask them in order."""
        request = {"messages": list(messages), "temperature": temperature, "max_tokens": max_tokens}

        # Look through every provider's cache before spending a request anywhere.
        for provider in self.providers:
            path = self._cache_path(provider, request)
            if path.exists():
                return replace(Completion(**json.loads(path.read_text())), cached=True)

        failures: list[str] = []
        for provider in self.providers:
            api_key = os.environ.get(provider.api_key_env)
            if not api_key:
                failures.append(f"{provider.name}: {provider.api_key_env} is not set")
                log.warning(failures[-1])
                continue
            try:
                completion = self._ask(provider, api_key, messages, temperature, max_tokens)
            except APIStatusError as error:
                if error.status_code not in LIMIT_STATUSES:
                    raise
                failures.append(f"{provider.name}: HTTP {error.status_code}")
                log.warning("%s is out of allowance, trying the next provider", failures[-1])
                continue
            self._save(self._cache_path(provider, request), completion)
            return completion
        raise NoProviderAvailable("; ".join(failures))

    def _ask(
        self,
        provider: Provider,
        api_key: str,
        messages: Sequence[ChatCompletionMessageParam],
        temperature: float,
        max_tokens: int,
    ) -> Completion:
        # No built-in retries: they would wait out a rate limit instead of falling back,
        # and would hide the true latency of a request.
        with OpenAI(api_key=api_key, base_url=provider.base_url, max_retries=0, timeout=120) as api:
            started = time.perf_counter()
            response = api.chat.completions.create(
                model=provider.model,
                messages=list(messages),
                temperature=temperature,
                max_tokens=max_tokens,
            )
            latency = time.perf_counter() - started
        choice = response.choices[0]
        if not choice.message.content:
            # Reasoning models can spend all of max_tokens before writing anything.
            raise RuntimeError(f"{provider.name} returned no text ({choice.finish_reason=})")
        usage = response.usage
        return Completion(
            text=choice.message.content,
            provider=provider.name,
            model=provider.model,
            latency_s=latency,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
        )

    def _cache_path(self, provider: Provider, request: Mapping[str, object]) -> Path:
        key = json.dumps(
            {"provider": provider.name, "model": provider.model, **request}, sort_keys=True
        )
        return self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def _save(self, path: Path, completion: Completion) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".tmp")
        partial.write_text(json.dumps(asdict(completion)))
        partial.replace(path)  # never leave a half-written cache entry
