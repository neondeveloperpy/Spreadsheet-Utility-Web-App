"""QuickBooks Online (QBO) Journal Entry CSV exporter."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from app.core.registry import ReconciliationReport
from app.exporters.reconciliation import reconcile_payout

QBO_COLUMNS = [
    "*JournalNo",
    "*JournalDate",
    "*AccountName",
    "Debits",
    "Credits",
    "Description",
    "Name",
    "Currency",
]


def to_qbo_dataframe(journal_df: pd.DataFrame) -> pd.DataFrame:
    if journal_df.empty:
        return pd.DataFrame(columns=QBO_COLUMNS)

    out = pd.DataFrame(
        {
            "*JournalNo": journal_df["JournalNo"],
            "*JournalDate": journal_df["JournalDate"],
            "*AccountName": journal_df["AccountName"],
            "Debits": journal_df["Debits"].map(lambda v: f"{v:.2f}" if v else ""),
            "Credits": journal_df["Credits"].map(lambda v: f"{v:.2f}" if v else ""),
            "Description": journal_df["Description"],
            "Name": journal_df["Name"],
            "Currency": journal_df["Currency"],
        }
    )
    return out


def export_qbo_journal(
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
    qbo_df.to_csv(out_path, index=False)
    return qbo_df, report
