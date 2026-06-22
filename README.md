# 🤖 Agentic AI Triage

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Anthropic Claude](https://img.shields.io/badge/Anthropic-Claude%20Sonnet%204.6-D97757?logo=anthropic&logoColor=white)](https://www.anthropic.com/)
[![Tests](https://img.shields.io/badge/tests-passing-3FB950?logo=pytest&logoColor=white)](#-testes)
[![Ruff](https://img.shields.io/badge/lint-ruff-261230?logo=ruff&logoColor=white)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Automação de **Agentic AI** que faz a **triagem inteligente de mensagens de suporte**:
classifica cada mensagem (categoria, prioridade e sentimento), extrai entidades-chave,
decide a **ação de roteamento** (fila/equipe + SLA + resposta sugerida) e produz um
**resultado estruturado** com relatório em **Excel e JSON**.

É uma vitrine prática de **Agentic AI + orquestração de processos**: o pipeline pensa
(classifica), decide (roteia) e entrega (relatórios), com **degradação graciosa** —
roda 100% offline e de graça quando não há chave de API.

---

## ✨ Destaques

- **Agentic AI de verdade**: classificar → decidir → rotear → reportar, orquestrado de ponta a ponta.
- **SDK oficial da Anthropic** com **saída estruturada** (`messages.parse` validando um modelo Pydantic).
- **Usa os modelos Claude mais recentes** — padrão `claude-sonnet-4-6` (configurável).
- **Degradação graciosa**: sem `ANTHROPIC_API_KEY`, o pipeline cai automaticamente para um
  classificador determinístico (regras/regex) — **offline, custo zero e totalmente testável**.
- **Cliente LLM injetável**: os testes usam um mock e **nunca tocam a rede**.
- **Pydantic v2** para todos os contratos de dados (enums de categoria/prioridade/sentimento, entidades, confiança).
- **Relatórios** em Excel (XlsxWriter, abas `Triage` + `Summary`) e JSON.
- **Logging** com Loguru, deixando claro se usou **LLM** ou o **fallback de regras**.
- **Qualidade**: `ruff` limpo e suíte `pytest` (12+ testes) rodando offline.

> 🔒 A chave de API **nunca** é embutida no código — é lida de `ANTHROPIC_API_KEY` via `pydantic-settings`.

---

## 🧭 Pipeline

```mermaid
flowchart LR
    A[📥 inbox.json] --> B[load_inbox]
    B --> C{Tem ANTHROPIC_API_KEY?}
    C -- Sim --> D[LLMClassifier<br/>Claude Sonnet 4.6<br/>saída estruturada]
    C -- Não --> E[RuleBasedClassifier<br/>regras / regex • offline]
    D --> F[Classification<br/>categoria • prioridade • sentimento • entidades]
    E --> F
    F --> G[Router<br/>fila • equipe • SLA • resposta]
    G --> H[TriageResult]
    H --> I[📊 Excel<br/>Triage + Summary]
    H --> J[🗂️ JSON estruturado]
```

---

## 🗂️ Estrutura

```
agentic-ai-triage/
├── data/
│   └── inbox.json            # ~12 mensagens sintéticas variadas
├── src/triage/
│   ├── __init__.py
│   ├── models.py             # Modelos Pydantic v2 + enums
│   ├── settings.py           # Config via pydantic-settings (.env)
│   ├── classifier.py         # Regras (offline) + LLM (Anthropic) injetável
│   ├── router.py             # Decisão de roteamento
│   ├── pipeline.py           # Orquestração end-to-end
│   ├── report.py             # Relatórios Excel (XlsxWriter) + JSON
│   └── main.py               # CLI
├── tests/                    # pytest (12+ testes, 100% offline)
├── output/                   # Saídas geradas (ignorado no git)
├── .env.example
├── pyproject.toml            # ruff + pytest
├── requirements.txt
├── LICENSE                   # MIT
└── README.md
```

---

## 🚀 Como rodar

### 1. Ambiente (Windows / Python 3.13)

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
# instala o pacote (layout src/) para habilitar `python -m triage.main`
./.venv/Scripts/python.exe -m pip install -e .
```

### 2a. Sem API key (fallback offline — recomendado para testar)

Nada a configurar. O pipeline detecta a ausência da chave e usa o classificador
determinístico:

```bash
./.venv/Scripts/python.exe -m triage.main --inbox data/inbox.json --output output
```

No log você verá: `Motor de classificação: regras determinísticas (fallback offline).`

### 2b. Com API key (classificação via Claude)

```bash
cp .env.example .env
# edite .env e preencha ANTHROPIC_API_KEY=sk-ant-...
./.venv/Scripts/python.exe -m triage.main --inbox data/inbox.json --output output
```

No log você verá: `Motor de classificação: LLM (Anthropic / claude-sonnet-4-6).`

### 3. Saídas

- `output/triage_results.json` — resultado estruturado completo.
- `output/triage_report.xlsx` — aba **Triage** (mensagem, categoria, prioridade, fila…)
  e aba **Summary** (contagens por categoria e prioridade).

---

## 🧪 Testes

```bash
./.venv/Scripts/python.exe -m pytest
```

A suíte cobre: classificador de regras, classificador LLM com **cliente mockado**
(valida a requisição e o parse da saída estruturada no modelo Pydantic, **sem rede**),
lógica de roteamento, pipeline end-to-end e geração dos relatórios (lidos de volta com `openpyxl`).

### Lint

```bash
./.venv/Scripts/python.exe -m ruff check .
```

---

## 🔌 Decisões de arquitetura

- **Cliente injetável**: `build_classifier(settings, client=...)` permite trocar o
  motor sem mudar o pipeline — produção usa o cliente Anthropic real, testes usam mock.
- **Contratos Pydantic**: `Classification`, `RoutingDecision` e `TriageResult` garantem
  dados validados ponta a ponta e serialização limpa para JSON/Excel.
- **Saída estruturada**: o LLM responde diretamente no schema do `Classification`,
  eliminando parsing frágil de texto livre.

---

## 🗺️ Roadmap

- [ ] Webhook/API (FastAPI) para triagem em tempo real por mensagem.
- [ ] Persistência em banco (histórico de triagem + métricas por equipe).
- [ ] Painel de métricas (volume por fila, SLA cumprido, sentimento ao longo do tempo).
- [ ] Confiança adaptativa: rotear para revisão humana quando `confidence` for baixa.
- [ ] Suporte multilíngue explícito e detecção automática de idioma.
- [ ] Integração com Bitrix24 / Huggy / Slack para abrir o ticket na fila correta.

---

## 📄 Licença

[MIT](LICENSE) © 2026 Matheus Raul
