"""Classificadores de mensagens de suporte.

Dois caminhos:

* ``RuleBasedClassifier`` — heurísticas determinísticas (regex/palavras-chave).
  Roda 100% offline, sem custo, e é totalmente testável.
* ``LLMClassifier`` — usa o SDK oficial da Anthropic (``messages.parse``) para
  produzir saída estruturada (tool-use / structured output) validada no
  modelo Pydantic ``Classification``.

O cliente Anthropic é uma dependência injetável: os testes passam um mock e
nenhuma chamada de rede é feita.
"""

from __future__ import annotations

import re
from typing import Protocol

from loguru import logger

from .models import Category, Classification, Priority, Sentiment, SupportMessage
from .settings import Settings

# --------------------------------------------------------------------------- #
# Heurísticas (classificador determinístico, offline)
# --------------------------------------------------------------------------- #

_CATEGORY_KEYWORDS: dict[Category, tuple[str, ...]] = {
    Category.BILLING: (
        "invoice",
        "cobran",
        "fatura",
        "charge",
        "refund",
        "reembolso",
        "payment",
        "pagamento",
        "billing",
        "card",
        "cartão",
        "subscription",
        "assinatura",
    ),
    Category.BUG: (
        "bug",
        "error",
        "erro",
        "crash",
        "broken",
        "quebrad",
        "not working",
        "não funciona",
        "exception",
        "fails",
        "falha",
        "500",
    ),
    Category.FEATURE_REQUEST: (
        "feature",
        "funcionalidade",
        "request",
        "would be great",
        "seria ótimo",
        "suggestion",
        "sugestão",
        "please add",
        "poderiam adicionar",
        "wish",
        "roadmap",
    ),
    Category.COMPLAINT: (
        "complaint",
        "reclamaç",
        "terrible",
        "péssimo",
        "awful",
        "horrível",
        "unacceptable",
        "inaceitável",
        "angry",
        "furious",
        "disappointed",
        "decepcion",
    ),
    Category.ACCOUNT: (
        "login",
        "password",
        "senha",
        "account",
        "conta",
        "sign in",
        "access",
        "acesso",
        "locked",
        "bloquead",
        "reset",
        "2fa",
    ),
    Category.HOW_TO: (
        "how do i",
        "como faço",
        "how to",
        "como",
        "tutorial",
        "documentation",
        "documentação",
        "guide",
        "where can i",
        "onde",
    ),
}

_URGENT_TERMS: tuple[str, ...] = (
    "urgent",
    "urgente",
    "asap",
    "immediately",
    "imediatamente",
    "down",
    "fora do ar",
    "production",
    "produção",
    "data loss",
    "perda de dados",
    "can't access",
    "não consigo acessar",
)

_NEGATIVE_TERMS: tuple[str, ...] = (
    "terrible",
    "péssimo",
    "awful",
    "horrível",
    "angry",
    "furious",
    "furioso",
    "disappointed",
    "decepcion",
    "unacceptable",
    "inaceitável",
    "frustrat",
    "hate",
    "worst",
    "pior",
)

_POSITIVE_TERMS: tuple[str, ...] = (
    "thank",
    "obrigad",
    "great",
    "ótimo",
    "love",
    "adoro",
    "awesome",
    "excelente",
    "appreciate",
    "agradeço",
)

# Padrões de extração de entidades.
_ENTITY_PATTERNS: tuple[tuple[str, str], ...] = (
    ("email", r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    ("order", r"\b(?:order|pedido|#)\s*#?\s*\d{3,}\b"),
    ("amount", r"(?:R\$|\$|US\$|€)\s?\d[\d.,]*"),
    ("invoice", r"\b(?:invoice|fatura|nf)\s*#?\s*\d+\b"),
)


def _match_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


class RuleBasedClassifier:
    """Classificador determinístico baseado em palavras-chave e regex."""

    def classify(self, message: SupportMessage) -> Classification:
        text = f"{message.subject}\n{message.body}".lower()

        category = self._pick_category(text)
        sentiment = self._pick_sentiment(text)
        priority = self._pick_priority(text, category, sentiment)
        entities = self._extract_entities(f"{message.subject}\n{message.body}")
        summary = self._summarize(message)
        confidence = 0.55 if category is Category.OTHER else 0.7

        return Classification(
            category=category,
            priority=priority,
            sentiment=sentiment,
            entities=entities,
            summary=summary,
            confidence=confidence,
        )

    def _pick_category(self, text: str) -> Category:
        scores: dict[Category, int] = {}
        for category, keywords in _CATEGORY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text)
            if score:
                scores[category] = score
        if not scores:
            return Category.OTHER
        return max(scores, key=lambda c: scores[c])

    def _pick_sentiment(self, text: str) -> Sentiment:
        if _match_any(text, _NEGATIVE_TERMS):
            return Sentiment.NEGATIVE
        if _match_any(text, _POSITIVE_TERMS):
            return Sentiment.POSITIVE
        return Sentiment.NEUTRAL

    def _pick_priority(
        self, text: str, category: Category, sentiment: Sentiment
    ) -> Priority:
        if _match_any(text, _URGENT_TERMS):
            return Priority.URGENT
        if category is Category.BUG and sentiment is Sentiment.NEGATIVE:
            return Priority.HIGH
        if category in (Category.COMPLAINT, Category.BILLING):
            return Priority.HIGH
        if category is Category.FEATURE_REQUEST:
            return Priority.LOW
        if sentiment is Sentiment.NEGATIVE:
            return Priority.MEDIUM
        return Priority.MEDIUM

    def _extract_entities(self, text: str) -> list[str]:
        found: list[str] = []
        for _label, pattern in _ENTITY_PATTERNS:
            for match in re.findall(pattern, text, flags=re.IGNORECASE):
                value = match.strip()
                if value and value not in found:
                    found.append(value)
        return found

    def _summarize(self, message: SupportMessage) -> str:
        base = message.subject.strip() or message.body.strip()
        first_line = base.splitlines()[0] if base else ""
        return first_line[:120]


# --------------------------------------------------------------------------- #
# Classificador via LLM (Anthropic SDK, saída estruturada)
# --------------------------------------------------------------------------- #

_SYSTEM_PROMPT = (
    "Você é um motor de triagem de mensagens de suporte. "
    "Classifique a mensagem em categoria, prioridade e sentimento, "
    "extraia entidades-chave (pedidos, valores, e-mails, produtos) e "
    "gere um resumo de uma linha. Seja objetivo e consistente."
)


class AnthropicLike(Protocol):
    """Superfície mínima do cliente Anthropic usada por este módulo.

    Permite injetar um mock nos testes sem depender do SDK concreto.
    """

    @property
    def messages(self): ...  # pragma: no cover - apenas tipagem


class LLMClassifier:
    """Classificador que usa o SDK oficial da Anthropic com saída estruturada.

    O cliente é injetado para permitir testes com mock (sem rede).
    """

    def __init__(self, client: AnthropicLike, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    def classify(self, message: SupportMessage) -> Classification:
        user_content = (
            f"Canal: {message.channel}\n"
            f"Assunto: {message.subject}\n"
            f"Mensagem:\n{message.body}"
        )
        response = self._client.messages.parse(
            model=self._settings.anthropic_model,
            max_tokens=self._settings.max_tokens,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_content}],
            output_format=Classification,
        )
        parsed = response.parsed_output
        if not isinstance(parsed, Classification):  # defensivo
            parsed = Classification.model_validate(parsed)
        logger.debug("LLM classificou {} como {}", message.id, parsed.category.value)
        return parsed


def build_classifier(
    settings: Settings, client: AnthropicLike | None = None
) -> tuple[RuleBasedClassifier | LLMClassifier, str]:
    """Fábrica que decide entre LLM e regras (degradação graciosa).

    Retorna ``(classifier, engine)`` onde ``engine`` é ``"llm"`` ou ``"rules"``.

    * Se um ``client`` for injetado, usa o LLM (caminho de teste/produção).
    * Senão, se houver chave de API, instancia o cliente Anthropic real.
    * Caso contrário, cai para o classificador determinístico offline.
    """
    if client is not None:
        logger.info("Usando classificador LLM (cliente injetado).")
        return LLMClassifier(client, settings), "llm"

    if settings.has_api_key:
        try:
            import anthropic

            real_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            logger.info(
                "Usando classificador LLM via Anthropic (modelo {}).",
                settings.anthropic_model,
            )
            return LLMClassifier(real_client, settings), "llm"
        except Exception as exc:  # pragma: no cover - falha de import/init
            logger.warning(
                "Falha ao inicializar o cliente Anthropic ({}); "
                "caindo para o classificador determinístico.",
                exc,
            )

    logger.info("Sem chave de API — usando classificador determinístico (offline).")
    return RuleBasedClassifier(), "rules"
