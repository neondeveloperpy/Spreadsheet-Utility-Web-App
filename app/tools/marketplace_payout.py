"""Marketplace Payout Converter service tool (parse -> normalize -> export)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from fasthtml.common import *

from app.components.form_fields import CheckboxField, FormGrid, SelectField, TextField
from app.components.tool_forms import ToolApplyForm
from app.components.tool_controls import ToolControls
from app.core.exceptions import ToolProcessingError
from app.core.registry import BaseTool, ExportResult, ToolContext, tool
from app.core.security import secure_filename
from app.core.session_store import DatasetRecord
from app.core.settings import parse_settings
from app.dataframes.io import load_dataframe
from app.exporters.excel_exporter import export_payout_excel
from app.exporters.qbo_journal import export_qbo_journal
from app.exporters.reconciliation import reconcile_payout
from app.exporters.xero_journal import export_xero_journal
from app.parsers import MARKETPLACE_PARSERS, detect_parser, get_parser
from app.parsers.base import parse_money

_EXPORT_FORMATS = [
    ("qbo", "QuickBooks Online Journal (.csv)"),
    ("xero", "Xero Manual Journal (.csv)"),
    ("xlsx", "Reconciliation & Journals Workbook (.xlsx)"),
    ("normalized_csv", "Standard Normalized Schema (.csv)"),
]


@tool
class MarketplacePayoutTool(BaseTool):
    slug = "marketplace-payout-converter"
    title = "Marketplace Payout Converter"
    description = (
        "Convert Etsy, eBay, Amazon, Walmart, Shopify, Stripe, Poshmark, Depop, Mercari, TikTok Shop, Whatnot, Faire, or "
        "Gumroad payout CSVs into reconciled QuickBooks Online & Xero journals."
    )
    icon = "💳"
    category = "Accounting"
    accept = ".csv,.xlsx,.xls,.tsv"
    apply_button_label = "Reconcile & Export"
    is_service_tool = True

    def parse(self, record: DatasetRecord, form: dict | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
        raw_df = load_dataframe(record.path, record.extension)
        hint = (form or {}).get("marketplace") or None
        if hint == "auto":
            hint = None
        detected = detect_parser(raw_df, kind="marketplace", hint=hint)
        if detected is None:
            # Try matching filename if headers are slightly customized
            fname = record.display_name.lower()
            for p in MARKETPLACE_PARSERS:
                if p.PARSER_INFO.slug.replace("-", "_") in fname or p.PARSER_INFO.slug in fname:
                    detected = p
                    break
        if detected is None:
            supported = ", ".join(p.PARSER_INFO.name for p in MARKETPLACE_PARSERS)
            raise ToolProcessingError(
                f"Could not auto-detect marketplace columns in '{record.display_name}'. "
                f"Supported marketplaces: {supported}. Try a sample file or verify headers."
            )
        return raw_df, {
            "parser_slug": detected.PARSER_INFO.slug,
            "parser_name": detected.PARSER_INFO.name,
        }

    def normalize(
        self,
        df: pd.DataFrame,
        form: dict | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        meta = dict(metadata or {})
        selected = (form or {}).get("marketplace")
        parser = get_parser(selected) if selected and selected != "auto" else None
        if parser is None:
            parser = get_parser(meta.get("parser_slug", "")) or detect_parser(df, kind="marketplace")
        if parser is None:
            raise ToolProcessingError("Please select a valid marketplace format.")
        normalized_df = parser.normalize(df)
        if normalized_df.empty:
            raise ToolProcessingError(
                f"Parsed as {parser.PARSER_INFO.name}, but no payout or sale rows were found."
            )
        meta["parser_slug"] = parser.PARSER_INFO.slug
        meta["parser_name"] = parser.PARSER_INFO.name
        return normalized_df, meta

    def output_extension(self, ctx: ToolContext, form: dict | None = None) -> str:
        fmt = (form or {}).get("export_format", "qbo")
        return ".xlsx" if fmt == "xlsx" else ".csv"

    def render_reconciliation(self, ctx: ToolContext, form: dict | None = None):
        from app.components.reconciliation_panel import ReconciliationPanel

        form = form or {}
        settings = parse_settings(form.get("settings_json"))
        platform_name = ctx.metadata.get("parser_name", "Marketplace")
        raw_dep = (form.get("expected_deposit") or "").strip()
        expected_dep = parse_money(raw_dep) if raw_dep else None
        group_by_date = form.get("group_by_date", "on") in {"on", "true", "1", True}

        _, report = reconcile_payout(
            ctx.df,
            platform_name,
            settings,
            expected_bank_deposit=expected_dep,
            group_by_date=group_by_date,
        )
        return ReconciliationPanel(
            report,
            title=f"Pre-Download Reconciliation · {platform_name}",
        )

    def render_controls(self, ctx: ToolContext):
        detected_slug = ctx.metadata.get("parser_slug", "auto")
        parser_options = [("auto", f"Auto-detected ({ctx.metadata.get('parser_name', 'Auto')})")] + [
            (p.PARSER_INFO.slug, p.PARSER_INFO.name) for p in MARKETPLACE_PARSERS
        ]
        return ToolControls(
            Div(
                H3("Payout Export Settings", cls="text-lg font-semibold text-slate-900"),
                P(
                    "Chart-of-accounts mapping is loaded automatically from ",
                    A("Settings", href="/settings", cls="text-blue-600 underline font-medium"),
                    " (browser storage).",
                    cls="text-sm text-slate-500 mt-0.5",
                ),
            ),
            ToolApplyForm(
                self,
                ctx.token,
                FormGrid(
                    SelectField(parser_options, "marketplace", "Marketplace format", selected=detected_slug),
                    SelectField(_EXPORT_FORMATS, "export_format", "Export format", selected="qbo"),
                    TextField(
                        "expected_deposit",
                        "Expected bank deposit (optional verification)",
                        placeholder="e.g. 1245.60",
                    ),
                    Div(
                        CheckboxField("group_by_date", "Summarize journal lines by date", checked=True),
                        cls="flex items-end pb-2",
                    ),
                    cols=2,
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
        platform_name = ctx.metadata.get("parser_name", "Marketplace")
        platform_slug = ctx.metadata.get("parser_slug", "marketplace")
        fmt = form.get("export_format", "qbo")
        raw_dep = (form.get("expected_deposit") or "").strip()
        expected_dep = parse_money(raw_dep) if raw_dep else None
        group_by_date = form.get("group_by_date") in {"on", "true", "1", True}

        stem = Path(ctx.record.display_name).stem
        if fmt == "xero":
            preview_df, report = export_xero_journal(
                df,
                out_path,
                platform_name,
                settings,
                expected_bank_deposit=expected_dep,
                group_by_date=group_by_date,
            )
            ext = ".csv"
            dl_name = secure_filename(f"{stem}_{platform_slug}_xero_journal.csv")
        elif fmt == "xlsx":
            preview_df, report = export_payout_excel(
                df,
                out_path,
                platform_name,
                settings,
                expected_bank_deposit=expected_dep,
                group_by_date=group_by_date,
            )
            ext = ".xlsx"
            dl_name = secure_filename(f"{stem}_{platform_slug}_reconciled.xlsx")
        elif fmt == "normalized_csv":
            _, report = reconcile_payout(
                df,
                platform_name,
                settings,
                expected_bank_deposit=expected_dep,
                group_by_date=group_by_date,
            )
            df.to_csv(out_path, index=False)
            preview_df = df
            ext = ".csv"
            dl_name = secure_filename(f"{stem}_{platform_slug}_normalized.csv")
        else:
            preview_df, report = export_qbo_journal(
                df,
                out_path,
                platform_name,
                settings,
                expected_bank_deposit=expected_dep,
                group_by_date=group_by_date,
            )
            ext = ".csv"
            dl_name = secure_filename(f"{stem}_{platform_slug}_qbo_journal.csv")

        return ExportResult(
            output_path=out_path,
            output_extension=ext,
            download_filename=dl_name,
            preview_df=preview_df,
            reconciliation=report,
            toast_message="Reconciled and exported! Review the checks below before downloading.",
        )
