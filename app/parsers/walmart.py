"""Walmart Marketplace reconciliation report CSV parser.

Walmart lists each part of a sale (item price, shipping, commission, ...) on
its own row, so every row is classified by its "Amount Type".
"""
from __future__ import annotations

import pandas as pd

from app.parsers.base import (
    ParserInfo,
    finalize_normalized,
    find_col,
    has_all,
    has_any,
    header_set,
    parse_date_value,
    parse_money,
)

PARSER_INFO = ParserInfo(
    slug="walmart",
    name="Walmart",
    kind="marketplace",
    description="Parse Walmart Marketplace reconciliation reports into QuickBooks & Xero journals.",
    sample_filename="walmart_reconciliation_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    return has_all(h, ["amount type", "amount"]) and has_any(
        h, ["transaction posted timestamp", "partner item id", "period start date", "purchase order number"]
    )


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Transaction Posted Timestamp", "Transaction Date", "Date")
    type_col = find_col(df, "Transaction Type")
    amt_col = find_col(df, "Amount")
    kind_col = find_col(df, "Amount Type")
    po_col = find_col(df, "Purchase Order Number", "Purchase Order #", "Customer Order Number")
    item_col = find_col(df, "Partner Item Name", "Product Name", "Transaction Description")

    rows = []
    for _, row in df.iterrows():
        amount = parse_money(row[amt_col]) if amt_col else 0.0
        kind = str(row[kind_col]).strip().lower() if kind_col else ""
        if amount == 0.0:
            continue
        # Walmart collects and remits marketplace facilitator tax itself, so
        # tax rows are informational and are not part of the payout.
        if "tax" in kind:
            continue

        gross = shipping = fees = refunds = 0.0
        if "commission" in kind:
            fees = -amount  # negative amount = commission charged; positive = credit
        elif "shipping" in kind:
            if amount >= 0:
                shipping = amount
            else:
                refunds = -amount
        elif "product" in kind or "item" in kind or kind in {"price", "revenue"}:
            if amount >= 0:
                gross = amount
            else:
                refunds = -amount
        else:
            fees = -amount  # fulfillment, advertising, adjustments, reimbursements

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": 0.0,
                "net": round(amount, 2),
                "type": str(row[type_col]).strip() if type_col else "",
                "description": str(row[item_col]).strip() if item_col and pd.notna(row[item_col]) else "Walmart transaction",
                "reference": str(row[po_col]).strip() if po_col and pd.notna(row[po_col]) else "",
            }
        )
    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
