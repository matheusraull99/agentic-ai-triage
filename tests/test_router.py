"""Testes da lógica de roteamento."""

from __future__ import annotations

from triage.models import Category, Classification, Priority, Sentiment
from triage.router import Router


def _cls(category: Category, priority: Priority) -> Classification:
    return Classification(
        category=category, priority=priority, sentiment=Sentiment.NEUTRAL
    )


def test_billing_routes_to_financeiro():
    decision = Router().route(_cls(Category.BILLING, Priority.HIGH))
    assert decision.queue == "financeiro"
    assert decision.team == "Financeiro"
    assert decision.sla_hours == 4


def test_bug_routes_to_engenharia():
    decision = Router().route(_cls(Category.BUG, Priority.MEDIUM))
    assert decision.team == "Engenharia"
    assert decision.sla_hours == 24


def test_urgent_priority_has_one_hour_sla_and_prefix():
    decision = Router().route(_cls(Category.BUG, Priority.URGENT))
    assert decision.sla_hours == 1
    assert decision.suggested_reply.startswith("[PRIORIDADE]")


def test_feature_request_low_priority_sla():
    decision = Router().route(_cls(Category.FEATURE_REQUEST, Priority.LOW))
    assert decision.team == "Produto"
    assert decision.sla_hours == 72
