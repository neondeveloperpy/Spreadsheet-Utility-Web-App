"""Order CSV -> sales tax by state summary (service tool)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from fasthtml.common import *

from app.components.form_fields import CheckboxField, FormGrid
from app.components.reconciliation_panel import ReconciliationPanel
from app.components.tool_controls import ToolControls
from app.components.tool_forms import ToolApplyForm
from app.core.exceptions import ToolProcessingError
from app.core.registry import BaseTool, ExportResult, ToolContext, tool
from app.core.security import secure_filename
from app.core.session_store import DatasetRecord
from app.dataframes.io import load_dataframe
from app.exporters.sales_tax import (
    build_order_table,
    build_report,
    export_sales_tax_excel,
    is_sales_tax_input,
    summarize_by_state,
)


@tool
class SalesTaxSummaryTool(BaseTool):
    slug = "sales-tax-summary"
    title = "Order CSV → Sales Tax by State"
    description = (
        "Turn a Shopify, Etsy, WooCommerce or Square order export into per-state sales, "
        "shipping and tax-collected totals in Excel, with a tie-out check."
    )
    icon = "🧮"
    category = "Accounting"
    accept = ".csv,.xlsx,.xls,.tsv"
    apply_button_label = "Build Sales Tax Summary"
    forced_output_extension = ".xlsx"
    is_service_tool = True

    def parse(self, record: DatasetRecord, form: dict | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
        df = load_dataframe(record.path, record.extension)
        if not is_sales_tax_input(df):
            found = ", ".join(str(c) for c in list(df.columns)[:12])
            raise ToolProcessingError(
                "Could not find the columns needed for a sales tax summary: a tax column "
                "(for example 'Taxes' or 'Sales Tax') and a state column (for example "
                f"'Shipping Province Code' or 'Ship State'). Columns found: {found}."
            )
        return df, {}

    def normalize(
        self,
        df: pd.DataFrame,
        form: dict | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        orders, info = build_order_table(df)
        meta = dict(metadata or {})
        meta["sales_tax_info"] = info
        return orders, meta

    def render_reconciliation(self, ctx: ToolContext, form: dict | None = None):
        info = ctx.metadata["sales_tax_info"]
        summary = summarize_by_state(ctx.df)
        report = build_report(ctx.df, summary, info)
        return ReconciliationPanel(report, title="Sales Tax Tie-Out")

    def render_controls(self, ctx: ToolContext):
        has_date = ctx.metadata.get("sales_tax_info", {}).get("has_date", False)
        return ToolControls(
            Div(
                H3("Sales Tax Summary Options", cls="text-lg font-semibold text-slate-900"),
                P(
                    "One row per order is built from your file, then grouped by ship-to state. "
                    "The workbook has Tax by State, By State and Month, Orders and Checks sheets.",
                    cls="text-sm text-slate-500 mt-0.5",
                ),
            ),
            ToolApplyForm(
                self,
                ctx.token,
                FormGrid(
                    Div(
                        CheckboxField(
                            "include_monthly",
                            "Include a state-by-month breakdown" + ("" if has_date else " (needs a date column)"),
                            checked=has_date,
                        ),
                        cls="flex items-end pb-2",
                    ),
                    cols=1,
                ),
            ),
        )

    def export(self, df: pd.DataFrame, form: dict, out_path: Path, ctx: ToolContext) -> ExportResult:
        info = ctx.metadata["sales_tax_info"]
        include_monthly = form.get("include_monthly") in {"on", "true", "1", True}
        summary, report = export_sales_tax_excel(df, out_path, info, include_monthly=include_monthly)
        stem = Path(ctx.record.display_name).stem
        return ExportResult(
            output_path=out_path,
            output_extension=".xlsx",
            download_filename=secure_filename(f"{stem}_sales_tax_by_state.xlsx"),
            preview_df=summary,
            reconciliation=report,
            toast_message="Sales tax summary built and checked!",
        )
