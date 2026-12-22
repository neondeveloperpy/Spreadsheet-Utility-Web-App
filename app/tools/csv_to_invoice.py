"""CSV / Excel to PDF Invoices & Packing Slips ZIP service tool."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from fasthtml.common import *

from app.components.form_fields import CheckboxField, FormGrid, SelectField
from app.components.tool_controls import ToolControls
from app.components.tool_forms import ToolApplyForm
from app.core.registry import BaseTool, ExportResult, ReconciliationCheck, ReconciliationReport, ToolContext, tool
from app.core.security import secure_filename
from app.core.session_store import DatasetRecord
from app.core.settings import parse_settings
from app.dataframes.io import load_dataframe
from app.exporters.pdf_invoice import (
    build_invoice_documents,
    detect_invoice_input_kind,
    export_invoices_zip,
)


@tool
class CsvToInvoiceTool(BaseTool):
    slug = "csv-to-invoice"
    title = "CSV → PDF Invoices"
    description = (
        "Turn order or timesheet CSV/Excel files into branded PDF invoices "
        "(one per customer or order) plus packing slips in a ZIP."
    )
    icon = "🧾"
    category = "Billing"
    accept = ".csv,.xlsx,.xls,.tsv"
    apply_button_label = "Generate PDF Invoices ZIP"
    forced_output_extension = ".zip"
    is_service_tool = True

    def parse(self, record: DatasetRecord, form: dict | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
        df = load_dataframe(record.path, record.extension)
        kind = detect_invoice_input_kind(df)
        return df, {"input_kind": kind}

    def normalize(
        self,
        df: pd.DataFrame,
        form: dict | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        meta = dict(metadata or {})
        meta.setdefault("input_kind", detect_invoice_input_kind(df))
        return df, meta

    def render_reconciliation(self, ctx: ToolContext, form: dict | None = None):
        from app.components.reconciliation_panel import ReconciliationPanel

        form = form or {}
        settings = parse_settings(form.get("settings_json"))
        docs, meta = build_invoice_documents(
            ctx.df,
            group_by=form.get("group_by", "auto"),
            settings=settings,
        )
        total_sub = round(sum(d.subtotal for d in docs), 2)
        total_grand = round(sum(d.grand_total for d in docs), 2)
        checks = [
            ReconciliationCheck(
                label="Pre-Flight Grouping Check",
                passed=len(docs) > 0,
                expected=f"{len(ctx.df):,} input rows",
                actual=f"{len(docs):,} invoice(s) ({meta['group_by']})",
                difference="0",
                severity="pass",
                note=f"Detected {meta['input_kind']} layout; ready to render ReportLab PDFs.",
            )
        ]
        if meta["has_source_total"]:
            src = meta["source_total_sum"]
            diff = round(total_grand - src, 2)
            checks.append(
                ReconciliationCheck(
                    label="Input Amount Verification",
                    passed=abs(diff) < 0.01,
                    expected=f"${src:,.2f}",
                    actual=f"${total_grand:,.2f}",
                    difference=f"${diff:,.2f}",
                    severity="pass" if abs(diff) < 0.01 else "warn",
                )
            )
        report = ReconciliationReport(
            passed=all(c.passed for c in checks),
            summary=f"Ready to generate {len(docs):,} PDF invoice(s) totaling ${total_grand:,.2f}.",
            checks=checks,
            metrics={
                "Detected Layout": meta["input_kind"].title(),
                "Invoices": f"{len(docs):,}",
                "Subtotal": f"${total_sub:,.2f}",
                "Total": f"${total_grand:,.2f}",
            },
        )
        return ReconciliationPanel(report, title="Invoice Validation Preview")

    def render_controls(self, ctx: ToolContext):
        kind = ctx.metadata.get("input_kind", "order")
        default_group = "customer" if kind == "timesheet" else "order"
        return ToolControls(
            Div(
                H3("PDF Invoice & Packing Slip Options", cls="text-lg font-semibold text-slate-900"),
                P(
                    "Company branding and invoice prefixes come from ",
                    A("Settings", href="/settings", cls="text-blue-600 underline font-medium"),
                    ".",
                    cls="text-sm text-slate-500 mt-0.5",
                ),
            ),
            ToolApplyForm(
                self,
                ctx.token,
                FormGrid(
                    SelectField(
                        [
                            ("auto", f"Auto ({default_group.title()})"),
                            ("order", "One PDF per Order"),
                            ("customer", "One PDF per Customer / Client"),
                        ],
                        "group_by",
                        "Group invoices by",
                        selected="auto",
                    ),
                    Div(
                        CheckboxField(
                            "include_packing_slips",
                            "Include PDF packing slips in ZIP",
                            checked=(kind == "order"),
                        ),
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
        group_by = form.get("group_by", "auto")
        include_slips = form.get("include_packing_slips") in {"on", "true", "1", True}

        summary_df, report = export_invoices_zip(
            df,
            out_path,
            group_by=group_by,
            include_packing_slips=include_slips,
            settings=settings,
        )
        stem = Path(ctx.record.display_name).stem
        dl_name = secure_filename(f"{stem}_invoices_bundle.zip")
        return ExportResult(
            output_path=out_path,
            output_extension=".zip",
            download_filename=dl_name,
            preview_df=summary_df,
            reconciliation=report,
            toast_message="PDF invoices ZIP generated and validated!",
        )
