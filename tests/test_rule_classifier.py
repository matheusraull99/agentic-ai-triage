"""Testes do classificador determinístico (offline)."""

from __future__ import annotations

from triage.classifier import RuleBasedClassifier
from triage.models import Category, Priority, Sentiment, SupportMessage


def _msg(body: str, subject: str = "") -> SupportMessage:
    return SupportMessage(id="T", subject=subject, body=body)


def test_billing_message_is_classified_as_billing():
    clf = RuleBasedClassifier()
    result = clf.classify(
        _msg("Fui cobrado duas vezes na fatura, quero reembolso do pagamento.")
    )
    assert result.category is Category.BILLING
    assert result.priority is Priority.HIGH


def test_bug_with_negative_sentiment_is_high_priority():
    clf = RuleBasedClassifier()
    result = clf.classify(
        _msg("O app crashou com erro, está quebrado e horrível, não funciona.")
    )
    assert result.category is Category.BUG
    assert result.sentiment is Sentiment.NEGATIVE
    assert result.priority is Priority.HIGH


def test_urgent_terms_force_urgent_priority():
    clf = RuleBasedClassifier()
    result = clf.classify(_msg("URGENTE: o sistema está fora do ar em produção."))
    assert result.priority is Priority.URGENT


def test_feature_request_is_low_priority():
    clf = RuleBasedClassifier()
    result = clf.classify(
        _msg("Seria ótimo se pudessem adicionar essa funcionalidade ao roadmap.")
    )
    assert result.category is Category.FEATURE_REQUEST
    assert result.priority is Priority.LOW


def test_positive_message_sentiment():
    clf = RuleBasedClassifier()
    result = clf.classify(_msg("Obrigado! O suporte foi excelente, adoro o produto."))
    assert result.sentiment is Sentiment.POSITIVE


def test_entity_extraction_email_and_amount():
    clf = RuleBasedClassifier()
    result = clf.classify(
        _msg("Meu email é cliente@example.com e o valor foi R$ 149,90.")
    )
    joined = " ".join(result.entities)
    assert "cliente@example.com" in joined
    assert any("149" in e for e in result.entities)


def test_unknown_message_falls_back_to_other():
    clf = RuleBasedClassifier()
    result = clf.classify(_msg("xyzzy lorem ipsum sem palavras-chave conhecidas"))
    assert result.category is Category.OTHER
    assert 0.0 <= result.confidence <= 1.0
