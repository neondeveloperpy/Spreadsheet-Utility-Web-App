"""Multi-sheet Excel (.xlsx) exporter with reconciliation summary & journals."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

from app.core.registry import ReconciliationReport
from app.exporters.qbo_journal import to_qbo_dataframe
from app.exporters.reconciliation import reconcile_payout
from app.exporters.xero_journal import to_xero_dataframe


def _style_sheet(ws, currency_cols: set[str] | None = None) -> None:
    currency_cols = currency_cols or set()
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)

    headers = [cell.value for cell in ws[1]]
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for row in ws.iter_rows(min_row=2):
        for idx, cell in enumerate(row):
            col_name = str(headers[idx]) if idx < len(headers) else ""
            if col_name in currency_cols and isinstance(cell.value, (int, float)):
                cell.number_format = "$#,##0.00"

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 42)


def export_payout_excel(
    normalized_df: pd.DataFrame,
    out_path: Path,
    platform_name: str,
    settings: dict[str, Any] | None = None,
    *,
    expected_bank_deposit: float | None = None,
    group_by_date: bool = True,
) -> tuple[pd.DataFrame, ReconciliationReport]:
    journal_df, report = reconcile_payout(
        normalized_df,
        platform_name,
        settings,
        expected_bank_deposit=expected_bank_deposit,
        group_by_date=group_by_date,
    )
    qbo_df = to_qbo_dataframe(journal_df)
    xero_df = to_xero_dataframe(journal_df, platform_name, settings)

    recon_rows = [
        {
            "Check": c.label,
            "Status": "PASS" if c.passed else c.severity.upper(),
            "Expected": c.expected,
            "Actual": c.actual,
            "Difference": c.difference,
            "Notes": c.note,
        }
        for c in report.checks
    ]
    recon_df = pd.DataFrame(recon_rows)

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        recon_df.to_excel(writer, sheet_name="Reconciliation", index=False)
        normalized_df.to_excel(writer, sheet_name="Normalized Data", index=False)
        qbo_df.to_excel(writer, sheet_name="QBO Journal", index=False)
        xero_df.to_excel(writer, sheet_name="Xero Journal", index=False)

        _style_sheet(writer.sheets["Reconciliation"])
        _style_sheet(
            writer.sheets["Normalized Data"],
            currency_cols={"gross", "fees", "refunds", "shipping", "tax", "net"},
        )
        _style_sheet(writer.sheets["QBO Journal"])
        _style_sheet(writer.sheets["Xero Journal"])

    return normalized_df, report


def export_bank_excel(
    detailed_df: pd.DataFrame,
    out_path: Path,
    bank_name: str,
    report: ReconciliationReport,
) -> None:
    recon_rows = [
        {
            "Check": c.label,
            "Status": "PASS" if c.passed else c.severity.upper(),
            "Expected": c.expected,
            "Actual": c.actual,
            "Difference": c.difference,
            "Notes": c.note,
        }
        for c in report.checks
    ]
    recon_df = pd.DataFrame(recon_rows)

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        detailed_df.to_excel(writer, sheet_name=f"{bank_name[:25]} Transactions", index=False)
        recon_df.to_excel(writer, sheet_name="Reconciliation", index=False)
        _style_sheet(
            writer.sheets[f"{bank_name[:25]} Transactions"],
            currency_cols={"gross", "fees", "refunds", "shipping", "tax", "net", "balance"},
        )
        _style_sheet(writer.sheets["Reconciliation"])
