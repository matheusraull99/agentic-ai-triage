"""Geração de relatórios: JSON estruturado + planilha Excel (XlsxWriter)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import xlsxwriter
from loguru import logger

from .models import TriageResult


def write_json(results: list[TriageResult], path: str | Path) -> Path:
    """Escreve os resultados como JSON estruturado."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = [r.model_dump(mode="json") for r in results]
    out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    logger.info("Relatório JSON escrito em {}.", out)
    return out


def write_excel(results: list[TriageResult], path: str | Path) -> Path:
    """Escreve um relatório Excel com abas 'Triage' e 'Summary'."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    workbook = xlsxwriter.Workbook(str(out))
    try:
        header_fmt = workbook.add_format(
            {"bold": True, "bg_color": "#1F2937", "font_color": "#FFFFFF", "border": 1}
        )
        cell_fmt = workbook.add_format({"border": 1, "valign": "top", "text_wrap": True})

        _write_triage_sheet(workbook, results, header_fmt, cell_fmt)
        _write_summary_sheet(workbook, results, header_fmt, cell_fmt)
    finally:
        workbook.close()

    logger.info("Relatório Excel escrito em {}.", out)
    return out


def _write_triage_sheet(workbook, results, header_fmt, cell_fmt) -> None:
    sheet = workbook.add_worksheet("Triage")
    headers = [
        "ID",
        "Canal",
        "Mensagem",
        "Categoria",
        "Prioridade",
        "Sentimento",
        "Fila",
        "Equipe",
        "SLA (h)",
        "Resposta sugerida",
        "Motor",
    ]
    for col, title in enumerate(headers):
        sheet.write(0, col, title, header_fmt)

    for row, result in enumerate(results, start=1):
        msg = result.message
        cls = result.classification
        rt = result.routing
        body_preview = (msg.subject or msg.body).strip().splitlines()[0:1]
        body_preview = body_preview[0][:200] if body_preview else ""
        sheet.write(row, 0, msg.id, cell_fmt)
        sheet.write(row, 1, msg.channel, cell_fmt)
        sheet.write(row, 2, body_preview, cell_fmt)
        sheet.write(row, 3, cls.category.value, cell_fmt)
        sheet.write(row, 4, cls.priority.value, cell_fmt)
        sheet.write(row, 5, cls.sentiment.value, cell_fmt)
        sheet.write(row, 6, rt.queue, cell_fmt)
        sheet.write(row, 7, rt.team, cell_fmt)
        sheet.write(row, 8, rt.sla_hours, cell_fmt)
        sheet.write(row, 9, rt.suggested_reply, cell_fmt)
        sheet.write(row, 10, result.engine, cell_fmt)

    sheet.set_column(0, 1, 12)
    sheet.set_column(2, 2, 40)
    sheet.set_column(3, 8, 14)
    sheet.set_column(9, 9, 45)
    sheet.set_column(10, 10, 10)
    sheet.freeze_panes(1, 0)


def _write_summary_sheet(workbook, results, header_fmt, cell_fmt) -> None:
    sheet = workbook.add_worksheet("Summary")
    by_category = Counter(r.classification.category.value for r in results)
    by_priority = Counter(r.classification.priority.value for r in results)

    sheet.write(0, 0, "Total de mensagens", header_fmt)
    sheet.write(0, 1, len(results), cell_fmt)

    sheet.write(2, 0, "Categoria", header_fmt)
    sheet.write(2, 1, "Contagem", header_fmt)
    row = 3
    for category, count in sorted(by_category.items()):
        sheet.write(row, 0, category, cell_fmt)
        sheet.write(row, 1, count, cell_fmt)
        row += 1

    row += 1
    sheet.write(row, 0, "Prioridade", header_fmt)
    sheet.write(row, 1, "Contagem", header_fmt)
    row += 1
    for priority, count in sorted(by_priority.items()):
        sheet.write(row, 0, priority, cell_fmt)
        sheet.write(row, 1, count, cell_fmt)
        row += 1

    sheet.set_column(0, 0, 24)
    sheet.set_column(1, 1, 12)


def write_reports(
    results: list[TriageResult], output_dir: str | Path
) -> tuple[Path, Path]:
    """Escreve JSON e Excel; retorna ``(json_path, xlsx_path)``."""
    out_dir = Path(output_dir)
    json_path = write_json(results, out_dir / "triage_results.json")
    xlsx_path = write_excel(results, out_dir / "triage_report.xlsx")
    return json_path, xlsx_path
