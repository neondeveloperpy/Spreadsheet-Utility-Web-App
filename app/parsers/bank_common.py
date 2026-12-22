"""Shared normalization helper for bank statement CSV & PDF parsers."""
from __future__ import annotations

import re

import pandas as pd

from app.parsers.base import (
    finalize_normalized,
    find_col,
    parse_date_value,
    parse_money,
)

_FEE_KEYWORDS = re.compile(
    r"\b(?:fee|service\s+charge|maintenance|overdraft|wire\s+fee|atm\s+fee|interest\s+charge)\b",
    re.IGNORECASE,
)


def normalize_bank_dataframe(
    df: pd.DataFrame,
    bank_label: str,
    *,
    include_details: bool = False,
) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Posting Date", "Date (UTC)", "Date", "Posted Date", "Transaction Date")
    desc_col = find_col(df, "Description", "Bank Description", "Payee", "Memo", "Details")
    amt_col = find_col(df, "Amount", "Net Amount")
    debit_col = find_col(df, "Debit", "Withdrawals", "Withdrawal", "Debits")
    credit_col = find_col(df, "Credit", "Deposits", "Deposit", "Credits")
    bal_col = find_col(df, "Balance", "Running Bal.", "Running Balance")
    ref_col = find_col(df, "Check or Slip #", "Reference", "Check #", "Check Number", "Transaction ID")
    type_col = find_col(df, "Type", "Details", "Transaction Type")

    rows = []
    for _, row in df.iterrows():
        date_str = parse_date_value(row[date_col]) if date_col else ""
        desc = str(row[desc_col]).strip() if desc_col and pd.notna(row[desc_col]) else f"{bank_label} Transaction"
        tx_type = str(row[type_col]).strip() if type_col and pd.notna(row[type_col]) else ""
        ref = str(row[ref_col]).strip() if ref_col and pd.notna(row[ref_col]) else ""

        if amt_col:
            amt = parse_money(row[amt_col])
            # If Details column says DEBIT and amount was positive in raw table
            if amt > 0 and tx_type.upper() == "DEBIT":
                amt = -amt
        elif debit_col or credit_col:
            credit = abs(parse_money(row[credit_col])) if credit_col else 0.0
            debit = abs(parse_money(row[debit_col])) if debit_col else 0.0
            amt = round(credit - debit, 2)
        else:
            amt = 0.0

        if not date_str and amt == 0.0:
            continue

        gross = fees = refunds = 0.0
        if amt >= 0:
            gross = amt
        elif _FEE_KEYWORDS.search(desc) or "fee" in tx_type.lower():
            fees = abs(amt)
        else:
            refunds = abs(amt)

        bal = parse_money(row[bal_col]) if bal_col and pd.notna(row[bal_col]) and str(row[bal_col]).strip() else None
        rows.append(
            {
                "date": date_str,
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": 0.0,
                "tax": 0.0,
                "net": round(amt, 2),
                "description": desc,
                "reference": ref,
                "type": tx_type or ("Credit" if amt >= 0 else "Debit"),
                "balance": bal,
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
