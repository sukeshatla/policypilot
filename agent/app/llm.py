"""LLM gateway: one interface, several providers. `mock` needs no key and no network.

Only the gateway talks to a model vendor, so retries, timeouts, model choice and (later) logging,
caching or cost limits live in one place.
"""
from __future__ import annotations

import time

import httpx

from .config import Settings


class ProviderError(RuntimeError):
    pass


class MockProvider:
    name = "mock"
    model = "rules-template-v1"
    is_mock = True

    def chat(self, system: str, user: str) -> str:  # pragma: no cover - never called for mock
        raise ProviderError("mock provider does not generate free text")


class AnthropicProvider:
    name = "anthropic"
    is_mock = False

    def __init__(self, api_key: str, model: str, client: httpx.Client | None = None):
        self.model, self._key = model, api_key
        self._client = client or httpx.Client(timeout=30)

    def chat(self, system: str, user: str) -> str:
        r = self._client.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self._key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": self.model, "max_tokens": 1200, "system": system,
                  "messages": [{"role": "user", "content": user}]},
        )
        r.raise_for_status()
        return r.json()["content"][0]["text"]


class OpenAICompatibleProvider:
    name = "openai"
    is_mock = False

    def __init__(self, api_key: str, base_url: str, model: str, client: httpx.Client | None = None):
        self.model, self._key, self._base = model, api_key, base_url.rstrip("/")
        self._client = client or httpx.Client(timeout=30)

    def chat(self, system: str, user: str) -> str:
        r = self._client.post(
            f"{self._base}/chat/completions",
            headers={"Authorization": f"Bearer {self._key}"},
            json={"model": self.model, "temperature": 0,
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


class AzureOpenAIProvider:
    name = "azure-openai"
    is_mock = False

    def __init__(self, endpoint: str, deployment: str, api_key: str, api_version: str, client: httpx.Client | None = None):
        self.model, self._key = deployment, api_key
        self._url = f"{endpoint.rstrip('/')}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
        self._client = client or httpx.Client(timeout=30)

    def chat(self, system: str, user: str) -> str:
        r = self._client.post(
            self._url, headers={"api-key": self._key},
            json={"temperature": 0, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


class LLMGateway:
    def __init__(self, provider, max_attempts: int = 2, backoff_s: float = 0.5):
        self.provider, self.max_attempts, self.backoff_s = provider, max_attempts, backoff_s

    @property
    def is_mock(self) -> bool:
        return bool(getattr(self.provider, "is_mock", False))

    @property
    def info(self) -> dict:
        return {"provider": self.provider.name, "name": self.provider.model}

    def chat(self, system: str, user: str) -> str:
        last: Exception | None = None
        for attempt in range(self.max_attempts):
            try:
                return self.provider.chat(system, user)
            except Exception as exc:  # network errors, 429, 5xx, bad JSON shape
                last = exc
                time.sleep(self.backoff_s * (attempt + 1))
        raise ProviderError(f"LLM call failed: {type(last).__name__}")


def build_gateway(s: Settings) -> LLMGateway:
    if s.llm_provider == "anthropic" and s.anthropic_api_key:
        return LLMGateway(AnthropicProvider(s.anthropic_api_key, s.anthropic_model))
    if s.llm_provider == "openai" and s.openai_api_key:
        return LLMGateway(OpenAICompatibleProvider(s.openai_api_key, s.openai_base_url, s.openai_model))
    if s.llm_provider == "azure-openai" and s.azure_api_key and s.azure_endpoint and s.azure_deployment:
        return LLMGateway(AzureOpenAIProvider(s.azure_endpoint, s.azure_deployment, s.azure_api_key, s.azure_api_version))
    return LLMGateway(MockProvider())
