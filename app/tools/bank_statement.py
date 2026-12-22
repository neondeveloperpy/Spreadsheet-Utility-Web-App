"""Bank Statement PDF & CSV Converter service tool (pdfplumber -> normalize -> export)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from fasthtml.common import *

from app.components.form_fields import FormGrid, SelectField, TextField
from app.components.tool_controls import ToolControls
from app.components.tool_forms import ToolApplyForm
from app.core.exceptions import ToolProcessingError
from app.core.registry import BaseTool, ExportResult, ToolContext, tool
from app.core.security import secure_filename
from app.core.session_store import DatasetRecord
from app.core.settings import parse_settings
from app.dataframes.io import load_dataframe
from app.exporters.excel_exporter import export_bank_excel
from app.exporters.qbo_journal import to_qbo_dataframe
from app.exporters.reconciliation import build_journal_lines, reconcile_bank_statement
from app.exporters.xero_journal import to_xero_dataframe
from app.parsers import BANK_PARSERS, detect_parser, get_parser
from app.parsers.base import parse_money
from app.parsers.pdf_bank import extract_bank_pdf

_BANK_EXPORT_FORMATS = [
    ("csv", "Clean Bank Transactions (.csv)"),
    ("xlsx", "Excel Workbook + Reconciliation (.xlsx)"),
    ("qbo", "QuickBooks Online Journal (.csv)"),
    ("xero", "Xero Manual Journal (.csv)"),
]


@tool
class BankStatementTool(BaseTool):
    slug = "bank-statement-converter"
    title = "Bank Statement PDF → CSV"
    description = (
        "Extract transactions from Chase, Bank of America, Mercury, or Wells Fargo "
        "statement PDFs and CSVs, check the balances add up, and export clean transactions."
    )
    icon = "🏦"
    category = "Banking"
    accept = ".pdf,.csv"
    apply_button_label = "Reconcile & Export"
    is_service_tool = True

    def parse(self, record: DatasetRecord, form: dict | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
        if record.extension == ".pdf":
            raw_df, pdf_meta = extract_bank_pdf(record.path)
            hint = (form or {}).get("bank") or pdf_meta.get("bank_hint")
            parser = detect_parser(raw_df, kind="bank", hint=hint) or BANK_PARSERS[0]
            meta = {
                **pdf_meta,
                "parser_slug": parser.PARSER_INFO.slug,
                "parser_name": parser.PARSER_INFO.name,
            }
            return raw_df, meta

        raw_df = load_dataframe(record.path, record.extension)
        hint = (form or {}).get("bank") or None
        if hint == "auto":
            hint = None
        parser = detect_parser(raw_df, kind="bank", hint=hint) or BANK_PARSERS[0]
        return raw_df, {
            "source_format": "csv",
            "parser_slug": parser.PARSER_INFO.slug,
            "parser_name": parser.PARSER_INFO.name,
        }

    def normalize(
        self,
        df: pd.DataFrame,
        form: dict | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        meta = dict(metadata or {})
        selected = (form or {}).get("bank")
        parser = get_parser(selected) if selected and selected != "auto" else None
        if parser is None:
            parser = get_parser(meta.get("parser_slug", "")) or BANK_PARSERS[0]

        detailed_df = parser.normalize(df, include_details=True)
        if detailed_df.empty:
            raise ToolProcessingError(
                "No valid bank transactions could be normalized from this statement."
            )
        meta["parser_slug"] = parser.PARSER_INFO.slug
        meta["parser_name"] = parser.PARSER_INFO.name
        return detailed_df, meta

    def output_extension(self, ctx: ToolContext, form: dict | None = None) -> str:
        fmt = (form or {}).get("export_format", "csv")
        return ".xlsx" if fmt == "xlsx" else ".csv"

    def render_reconciliation(self, ctx: ToolContext, form: dict | None = None):
        from app.components.reconciliation_panel import ReconciliationPanel

        form = form or {}
        raw_end = (form.get("expected_ending_balance") or "").strip()
        expected_end = parse_money(raw_end) if raw_end else None
        report = reconcile_bank_statement(
            ctx.df,
            ctx.metadata,
            expected_ending_balance=expected_end,
        )
        return ReconciliationPanel(
            report,
            title=f"Statement Reconciliation · {ctx.metadata.get('parser_name', 'Bank')}",
        )

    def render_controls(self, ctx: ToolContext):
        detected_slug = ctx.metadata.get("parser_slug", "chase")
        bank_options = [("auto", f"Auto-detected ({ctx.metadata.get('parser_name', 'Bank')})")] + [
            (p.PARSER_INFO.slug, p.PARSER_INFO.name) for p in BANK_PARSERS
        ]
        default_end = ctx.metadata.get("ending_balance")
        end_val = f"{default_end:.2f}" if isinstance(default_end, (int, float)) else ""
        return ToolControls(
            Div(
                H3("Bank Statement Export Options", cls="text-lg font-semibold text-slate-900"),
                P(
                    f"Source: {ctx.metadata.get('source_format', 'csv').upper()} · "
                    "COA accounts from ",
                    A("Settings", href="/settings", cls="text-blue-600 underline font-medium"),
                    ".",
                    cls="text-sm text-slate-500 mt-0.5",
                ),
            ),
            ToolApplyForm(
                self,
                ctx.token,
                FormGrid(
                    SelectField(bank_options, "bank", "Bank format", selected=detected_slug),
                    SelectField(_BANK_EXPORT_FORMATS, "export_format", "Export format", selected="csv"),
                    TextField(
                        "expected_ending_balance",
                        "Statement ending balance (optional proof)",
                        placeholder="e.g. 18420.55",
                        value=end_val,
                    ),
                    cols=3,
                ),
                Input(type="hidden", name="settings_json", value="", data_settings_input="1"),
            ),
        )

    def export(
        self,
        df: pd.DataFrame,
        form: dict,
        out_path: Path,
        ctx: ToolContext,
    ) -> ExportResult:
        settings = parse_settings(form.get("settings_json"))
        bank_name = ctx.metadata.get("parser_name", "Bank")
        bank_slug = ctx.metadata.get("parser_slug", "bank")
        fmt = form.get("export_format", "csv")

        raw_end = (form.get("expected_ending_balance") or "").strip()
        expected_end = parse_money(raw_end) if raw_end else None
        report = reconcile_bank_statement(df, ctx.metadata, expected_ending_balance=expected_end)

        stem = Path(ctx.record.display_name).stem
        if fmt == "xlsx":
            export_bank_excel(df, out_path, bank_name, report)
            preview_df = df
            ext = ".xlsx"
            dl_name = secure_filename(f"{stem}_{bank_slug}_statement.xlsx")
        elif fmt == "qbo":
            journal_df, _ = build_journal_lines(df, bank_name, settings, group_by_date=True)
            preview_df = to_qbo_dataframe(journal_df)
            preview_df.to_csv(out_path, index=False)
            ext = ".csv"
            dl_name = secure_filename(f"{stem}_{bank_slug}_qbo.csv")
        elif fmt == "xero":
            journal_df, _ = build_journal_lines(df, bank_name, settings, group_by_date=True)
            preview_df = to_xero_dataframe(journal_df, bank_name, settings)
            preview_df.to_csv(out_path, index=False)
            ext = ".csv"
            dl_name = secure_filename(f"{stem}_{bank_slug}_xero.csv")
        else:
            df.to_csv(out_path, index=False)
            preview_df = df
            ext = ".csv"
            dl_name = secure_filename(f"{stem}_{bank_slug}_transactions.csv")

        return ExportResult(
            output_path=out_path,
            output_extension=ext,
            download_filename=dl_name,
            preview_df=preview_df,
            reconciliation=report,
            toast_message=f"Extracted and reconciled {len(df):,} {bank_name} transactions!",
        )
