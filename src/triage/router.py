"""Lógica de roteamento: traduz uma Classification em uma RoutingDecision."""

from __future__ import annotations

from .models import Category, Classification, Priority, RoutingDecision

# Mapa de categoria -> (fila, equipe).
_QUEUE_BY_CATEGORY: dict[Category, tuple[str, str]] = {
    Category.BILLING: ("financeiro", "Financeiro"),
    Category.BUG: ("engenharia", "Engenharia"),
    Category.FEATURE_REQUEST: ("produto", "Produto"),
    Category.COMPLAINT: ("relacionamento", "Sucesso do Cliente"),
    Category.ACCOUNT: ("suporte-contas", "Suporte"),
    Category.HOW_TO: ("suporte-nivel-1", "Suporte"),
    Category.OTHER: ("triagem-geral", "Triagem"),
}

# SLA-alvo (horas) por prioridade.
_SLA_BY_PRIORITY: dict[Priority, int] = {
    Priority.URGENT: 1,
    Priority.HIGH: 4,
    Priority.MEDIUM: 24,
    Priority.LOW: 72,
}

_REPLY_BY_CATEGORY: dict[Category, str] = {
    Category.BILLING: (
        "Recebemos sua solicitação financeira e nossa equipe vai analisar "
        "os detalhes de cobrança o quanto antes."
    ),
    Category.BUG: (
        "Obrigado pelo reporte. Registramos o problema e a engenharia já "
        "está investigando; manteremos você informado."
    ),
    Category.FEATURE_REQUEST: (
        "Agradecemos a sugestão! Encaminhamos ao time de produto para "
        "avaliação no roadmap."
    ),
    Category.COMPLAINT: (
        "Sentimos muito pela experiência. Um especialista de relacionamento "
        "entrará em contato para resolver a situação."
    ),
    Category.ACCOUNT: (
        "Vamos ajudar com o acesso à sua conta. Siga as instruções de "
        "verificação que enviaremos em seguida."
    ),
    Category.HOW_TO: (
        "Boa pergunta! Vamos te enviar um passo a passo e os links da "
        "documentação relevante."
    ),
    Category.OTHER: (
        "Recebemos sua mensagem e vamos direcioná-la ao time correto o "
        "mais breve possível."
    ),
}


class Router:
    """Decide fila, equipe, SLA e resposta sugerida a partir da classificação."""

    def route(self, classification: Classification) -> RoutingDecision:
        queue, team = _QUEUE_BY_CATEGORY[classification.category]
        sla_hours = _SLA_BY_PRIORITY[classification.priority]
        reply = _REPLY_BY_CATEGORY[classification.category]

        # Mensagens urgentes ganham um prefixo de prioridade na resposta.
        if classification.priority is Priority.URGENT:
            reply = "[PRIORIDADE] " + reply

        return RoutingDecision(
            queue=queue,
            team=team,
            suggested_reply=reply,
            sla_hours=sla_hours,
        )
