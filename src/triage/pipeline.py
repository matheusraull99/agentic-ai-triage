"""Orquestração end-to-end: lê a caixa de entrada, classifica e roteia."""

from __future__ import annotations

import json
from pathlib import Path

from loguru import logger

from .classifier import (
    AnthropicLike,
    LLMClassifier,
    RuleBasedClassifier,
    build_classifier,
)
from .models import SupportMessage, TriageResult
from .router import Router
from .settings import Settings


def load_inbox(path: str | Path) -> list[SupportMessage]:
    """Carrega mensagens de suporte de um arquivo JSON."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    messages = [SupportMessage.model_validate(item) for item in raw]
    logger.info("Carregadas {} mensagens de {}.", len(messages), path)
    return messages


class TriagePipeline:
    """Pipeline agêntico: classifica cada mensagem e decide o roteamento."""

    def __init__(
        self,
        classifier: RuleBasedClassifier | LLMClassifier,
        router: Router,
        engine: str,
    ) -> None:
        self._classifier = classifier
        self._router = router
        self.engine = engine

    @classmethod
    def from_settings(
        cls, settings: Settings, client: AnthropicLike | None = None
    ) -> TriagePipeline:
        """Constrói o pipeline aplicando a degradação graciosa (LLM -> regras)."""
        classifier, engine = build_classifier(settings, client=client)
        return cls(classifier, Router(), engine)

    def process_message(self, message: SupportMessage) -> TriageResult:
        """Processa uma única mensagem."""
        classification = self._classifier.classify(message)
        routing = self._router.route(classification)
        return TriageResult(
            message=message,
            classification=classification,
            routing=routing,
            engine=self.engine,
        )

    def process_inbox(self, messages: list[SupportMessage]) -> list[TriageResult]:
        """Processa todas as mensagens da caixa de entrada."""
        logger.info(
            "Processando {} mensagens com o motor '{}'.", len(messages), self.engine
        )
        results = [self.process_message(m) for m in messages]
        logger.success("Triagem concluída: {} resultados.", len(results))
        return results
