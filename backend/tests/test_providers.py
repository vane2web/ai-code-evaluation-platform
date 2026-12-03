"""Tests for the AI provider interface."""

import pytest

from app.ai.providers import MockProvider, OpenAIProvider, get_provider


def test_mock_provider_generates_code():
    provider = MockProvider()
    code = provider.generate_code("Write a two_sum function.")
    assert "def two_sum" in code


def test_mock_provider_reviews_code():
    provider = MockProvider()
    review = provider.review_code("x = 1\n")
    assert "Mock review" in review


def test_get_provider_defaults_to_mock():
    assert isinstance(get_provider("unknown-name"), MockProvider)
    assert isinstance(get_provider(), MockProvider)


def test_openai_provider_requires_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        OpenAIProvider(api_key="")
