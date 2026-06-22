"""Testes do classificador LLM com cliente Anthropic MOCKADO (sem rede)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from triage.classifier import LLMClassifier, build_classifier
from triage.models import Category, Classification, Priority, Sentiment, SupportMessage
from triage.settings import Settings


def _make_mock_client(classification: Classification) -> MagicMock:
    """Cria um cliente que imita ``client.messages.parse(...).parsed_output``."""
    client = MagicMock()
    client.messages.parse.return_value = SimpleNamespace(parsed_output=classification)
    return client


def test_llm_classifier_parses_structured_output_into_model():
    expected = Classification(
        category=Category.BILLING,
        priority=Priority.HIGH,
        sentiment=Sentiment.NEGATIVE,
        entities=["cliente@example.com", "R$ 149,90"],
        summary="Cobrança duplicada",
        confidence=0.92,
    )
    client = _make_mock_client(expected)
    settings = Settings(anthropic_api_key="sk-test", anthropic_model="claude-sonnet-4-6")

    clf = LLMClassifier(client, settings)
    result = clf.classify(
        SupportMessage(id="X", subject="Cobrança", body="Fui cobrado duas vezes.")
    )

    assert result == expected
    assert result.category is Category.BILLING


def test_llm_classifier_builds_correct_request():
    client = _make_mock_client(
        Classification(
            category=Category.BUG,
            priority=Priority.URGENT,
            sentiment=Sentiment.NEGATIVE,
        )
    )
    settings = Settings(
        anthropic_api_key="sk-test",
        anthropic_model="claude-sonnet-4-6",
        max_tokens=512,
    )

    clf = LLMClassifier(client, settings)
    clf.classify(SupportMessage(id="Y", subject="Erro", body="Deu erro 500."))

    client.messages.parse.assert_called_once()
    _, kwargs = client.messages.parse.call_args
    assert kwargs["model"] == "claude-sonnet-4-6"
    assert kwargs["max_tokens"] == 512
    assert kwargs["output_format"] is Classification
    assert kwargs["messages"][0]["role"] == "user"
    assert "Deu erro 500." in kwargs["messages"][0]["content"]
    assert "system" in kwargs


def test_build_classifier_uses_llm_when_client_injected():
    client = _make_mock_client(
        Classification(
            category=Category.OTHER,
            priority=Priority.MEDIUM,
            sentiment=Sentiment.NEUTRAL,
        )
    )
    settings = Settings()  # sem chave de API
    clf, engine = build_classifier(settings, client=client)
    assert engine == "llm"
    assert isinstance(clf, LLMClassifier)


def test_build_classifier_falls_back_to_rules_without_key():
    settings = Settings(anthropic_api_key=None)
    clf, engine = build_classifier(settings)
    assert engine == "rules"
