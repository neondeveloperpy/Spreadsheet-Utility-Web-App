"""Xero Manual Journal CSV exporter."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from app.core.registry import ReconciliationReport
from app.core.settings import parse_settings
from app.exporters.reconciliation import reconcile_payout

XERO_COLUMNS = [
    "*Narration",
    "*Date",
    "Description",
    "*Account",
    "*TaxRate",
    "*Amount",
]


def to_xero_dataframe(
    journal_df: pd.DataFrame,
    platform_name: str,
    settings: dict[str, Any] | None = None,
) -> pd.DataFrame:
    if journal_df.empty:
        return pd.DataFrame(columns=XERO_COLUMNS)

    cfg = parse_settings(settings)
    tax_rate = cfg["coa"].get("xero_tax_rate", "Tax Exempt")

    # Xero Manual Journal uses positive amounts for Debits and negative for Credits.
    amounts = (journal_df["Debits"] - journal_df["Credits"]).round(2)

    return pd.DataFrame(
        {
            "*Narration": journal_df["JournalNo"].map(lambda jno: f"{platform_name} Payout {jno}"),
            "*Date": journal_df["JournalDate"],
            "Description": journal_df["Description"],
            "*Account": journal_df["AccountName"],
            "*TaxRate": tax_rate,
            "*Amount": amounts.map(lambda v: f"{v:.2f}"),
        }
    )


def export_xero_journal(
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
    xero_df = to_xero_dataframe(journal_df, platform_name, settings)
    xero_df.to_csv(out_path, index=False)
    return xero_df, report
