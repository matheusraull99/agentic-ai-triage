"""CLI do Agentic AI Triage.

Uso:
    python -m triage.main --inbox data/inbox.json --output output
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from loguru import logger

from .pipeline import TriagePipeline, load_inbox
from .report import write_reports
from .settings import get_settings


def _configure_logging() -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="triage",
        description="Triagem agêntica de mensagens de suporte (classifica + roteia).",
    )
    parser.add_argument(
        "--inbox",
        default="data/inbox.json",
        help="Caminho do JSON com as mensagens de entrada.",
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Diretório de saída para os relatórios JSON e Excel.",
    )
    return parser


def run(inbox: str, output: str) -> tuple[Path, Path]:
    """Executa o pipeline completo e escreve os relatórios."""
    settings = get_settings()
    pipeline = TriagePipeline.from_settings(settings)

    if pipeline.engine == "llm":
        logger.info(
            "Motor de classificação: LLM (Anthropic / {}).", settings.anthropic_model
        )
    else:
        logger.info(
            "Motor de classificação: regras determinísticas (fallback offline)."
        )

    messages = load_inbox(inbox)
    results = pipeline.process_inbox(messages)
    json_path, xlsx_path = write_reports(results, output)
    logger.success("Pronto! JSON: {} | Excel: {}", json_path, xlsx_path)
    return json_path, xlsx_path


def main(argv: list[str] | None = None) -> int:
    _configure_logging()
    args = build_parser().parse_args(argv)
    run(args.inbox, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
