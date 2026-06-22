"""Modelos Pydantic v2: entrada e saída estruturada do pipeline de triagem."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Category(StrEnum):
    """Categoria de negócio da mensagem de suporte."""

    BILLING = "billing"
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    COMPLAINT = "complaint"
    ACCOUNT = "account"
    HOW_TO = "how_to"
    OTHER = "other"


class Priority(StrEnum):
    """Prioridade de atendimento."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Sentiment(StrEnum):
    """Sentimento percebido na mensagem."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class SupportMessage(BaseModel):
    """Uma mensagem de suporte recebida (item da caixa de entrada)."""

    id: str
    channel: str = "email"
    subject: str = ""
    body: str


class Classification(BaseModel):
    """Resultado estruturado da classificação de uma mensagem."""

    category: Category
    priority: Priority
    sentiment: Sentiment
    entities: list[str] = Field(
        default_factory=list,
        description="Entidades-chave extraídas (produtos, pedidos, valores, e-mails).",
    )
    summary: str = Field(default="", description="Resumo de uma linha da mensagem.")
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confiança da classificação (0.0 a 1.0).",
    )


class RoutingDecision(BaseModel):
    """Decisão de roteamento derivada da classificação."""

    queue: str = Field(description="Fila/equipe de destino.")
    team: str = Field(description="Equipe responsável.")
    suggested_reply: str = Field(description="Resposta sugerida ao cliente.")
    sla_hours: int = Field(description="Tempo-alvo de resposta em horas.")


class TriageResult(BaseModel):
    """Resultado consolidado de uma mensagem após classificação + roteamento."""

    message: SupportMessage
    classification: Classification
    routing: RoutingDecision
    engine: str = Field(
        description="Motor utilizado na classificação: 'llm' ou 'rules'.",
    )
