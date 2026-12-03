"""AI provider interface + implementations.

The comparison engine talks to providers through this small protocol,
so a new model is added by implementing two methods — no changes to
the API or the comparison logic.

- ``MockProvider``: deterministic, needs no key. Used for demos, tests
  and when no API key is configured.
- ``OpenAIProvider``: calls the OpenAI Chat Completions API with the
  key from the ``OPENAI_API_KEY`` environment variable. Never commit a
  key; see ``.env.example``.
"""

from __future__ import annotations

import json
from typing import Protocol

import httpx

from ..config import settings


class AIProvider(Protocol):
    name: str

    def generate_code(self, prompt: str) -> str:
        """Generate source code for *prompt*."""
        ...

    def review_code(self, code: str) -> str:
        """Return a short textual review of *code*."""
        ...


MOCK_SOLUTION = '''"""Two Sum — reference solution (mock provider)."""


def two_sum(nums, target):
    """Return indices of the two numbers that add up to target."""
    seen = {}
    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []
'''


class MockProvider:
    """Deterministic provider for demos and tests."""

    name = "mock"

    def generate_code(self, prompt: str) -> str:
        return MOCK_SOLUTION

    def review_code(self, code: str) -> str:
        lines = len(code.splitlines())
        return (
            f"Mock review: {lines} lines of code. "
            "No API key is configured, so this is a placeholder review. "
            "Set OPENAI_API_KEY to get a real model review."
        )


class OpenAIProvider:
    """OpenAI Chat Completions provider (key from env only)."""

    name = "openai"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str = "https://api.openai.com/v1",
    ) -> None:
        self.api_key = api_key or settings.openai_api_key
        if not self.api_key:
            raise ValueError(
                "OPENAI_API_KEY is not set. Set it in the environment "
                "or .env file to use the OpenAI provider."
            )
        self.model = model or settings.openai_model
        self.base_url = base_url

    def _chat(self, messages: list[dict]) -> str:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.2,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    def generate_code(self, prompt: str) -> str:
        content = self._chat(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a senior Python engineer. "
                        "Return only the requested code, no explanations."
                    ),
                },
                {"role": "user", "content": prompt},
            ]
        )
        return content

    def review_code(self, code: str) -> str:
        return self._chat(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a senior code reviewer. Review the code "
                        "for correctness, readability, security and "
                        "performance, and keep the review under 200 words."
                    ),
                },
                {"role": "user", "content": f"Review this Python code:\n\n{code}"},
            ]
        )


def get_provider(name: str = "mock") -> AIProvider:
    """Return a provider by name. Unknown names fall back to mock."""
    if name == "openai":
        return OpenAIProvider()
    return MockProvider()
