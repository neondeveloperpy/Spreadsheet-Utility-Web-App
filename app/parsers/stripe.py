"""Stripe Balance Transactions & Payouts CSV parser."""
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
    slug="stripe",
    name="Stripe",
    kind="marketplace",
    description="Parse Stripe Balance Transactions or Payout Reconciliation CSVs into QuickBooks & Xero.",
    sample_filename="stripe_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # Stripe Balance Transactions export: id, Type, Created (UTC), Amount, Fee, Net, Currency
    stripe_cols = has_all(h, ["type", "amount", "fee", "net"]) and has_any(
        h, ["created utc", "available on utc", "reporting category", "automatic payout id", "transfer", "id"]
    )
    # Exclude Shopify when Shopify-specific columns exist
    is_shopify = has_any(h, ["card brand", "card source", "payout date", "transaction date"])
    return stripe_cols and not is_shopify


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Created (UTC)", "Created", "Available On (UTC)", "Date")
    type_col = find_col(df, "Type", "Reporting Category")
    amt_col = find_col(df, "Amount")
    fee_col = find_col(df, "Fee")
    net_col = find_col(df, "Net")
    desc_col = find_col(df, "Description")
    id_col = find_col(df, "id", "Automatic Payout ID", "Transfer")

    rows = []
    for _, row in df.iterrows():
        tx = str(row[type_col]).strip().lower() if type_col else "charge"
        # Skip payout transfer rows to avoid double counting bank deposits
        if tx in {"payout", "payout_cancel", "payout_failure"}:
            continue

        amt = parse_money(row[amt_col]) if amt_col else 0.0
        fee = parse_money(row[fee_col]) if fee_col else 0.0
        net = parse_money(row[net_col]) if net_col else round(amt - fee, 2)

        gross = refunds = 0.0
        fees = fee
        if tx in {"refund", "payment_refund", "adjustment"} or amt < 0:
            if "fee" in tx or "stripe_fee" in tx:
                fees = abs(amt)
            else:
                refunds = abs(amt)
                fees = fee  # may be negative if Stripe refunded fee, or 0
        else:
            gross = amt

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": 0.0,
                "tax": 0.0,
                "net": round(net, 2),
                "description": (str(row[desc_col]).strip() if desc_col and pd.notna(row[desc_col]) else f"Stripe {tx}"),
                "reference": str(row[id_col]).strip() if id_col and pd.notna(row[id_col]) else "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
