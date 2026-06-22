"""Testes end-to-end do pipeline (caminho de regras) e do relatório Excel."""

from __future__ import annotations

import json

from openpyxl import load_workbook

from triage.models import SupportMessage
from triage.pipeline import TriagePipeline, load_inbox
from triage.report import write_excel, write_json, write_reports
from triage.settings import Settings

INBOX_PATH = "data/inbox.json"


def _pipeline() -> TriagePipeline:
    return TriagePipeline.from_settings(Settings(anthropic_api_key=None))


def test_pipeline_processes_full_inbox_offline():
    pipeline = _pipeline()
    assert pipeline.engine == "rules"
    messages = load_inbox(INBOX_PATH)
    results = pipeline.process_inbox(messages)
    assert len(results) == len(messages) == 12
    for r in results:
        assert r.engine == "rules"
        assert r.routing.queue
        assert r.routing.sla_hours > 0


def test_pipeline_single_message_round_trip():
    pipeline = _pipeline()
    result = pipeline.process_message(
        SupportMessage(id="Z", subject="Bug", body="Deu erro e quebrou tudo, urgente!")
    )
    assert result.classification.category.value == "bug"
    assert result.routing.team == "Engenharia"


def test_write_json_produces_valid_payload(tmp_path):
    pipeline = _pipeline()
    results = pipeline.process_inbox(load_inbox(INBOX_PATH))
    json_path = write_json(results, tmp_path / "out.json")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(payload) == 12
    assert "classification" in payload[0]
    assert "routing" in payload[0]


def test_write_excel_has_expected_sheets_and_rows(tmp_path):
    pipeline = _pipeline()
    results = pipeline.process_inbox(load_inbox(INBOX_PATH))
    xlsx_path = write_excel(results, tmp_path / "report.xlsx")

    wb = load_workbook(xlsx_path)
    assert wb.sheetnames == ["Triage", "Summary"]

    triage = wb["Triage"]
    # 1 cabeçalho + 12 linhas de dados.
    assert triage.max_row == 13
    assert triage.cell(row=1, column=1).value == "ID"

    summary = wb["Summary"]
    assert summary.cell(row=1, column=1).value == "Total de mensagens"
    assert summary.cell(row=1, column=2).value == 12


def test_write_reports_creates_both_files(tmp_path):
    pipeline = _pipeline()
    results = pipeline.process_inbox(load_inbox(INBOX_PATH))
    json_path, xlsx_path = write_reports(results, tmp_path)
    assert json_path.exists()
    assert xlsx_path.exists()
