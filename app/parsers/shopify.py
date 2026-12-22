"""Shopify Payments payout & transaction CSV parser."""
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
    slug="shopify",
    name="Shopify",
    kind="marketplace",
    description="Parse Shopify Payments payout transactions or payout summary CSVs into QuickBooks & Xero.",
    sample_filename="shopify_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # Shopify Payout Transactions CSV: Transaction Date, Type, Order, Card Brand, Payout ID, Amount, Fee, Net
    tx_csv = has_all(h, ["transaction date", "type", "amount", "fee", "net"]) and has_any(
        h, ["payout id", "payout date", "card brand", "card source", "order"]
    )
    # Shopify Payouts Summary CSV: Payout Date, Status, Charges, Refunds, Adjustments, Reserved Funds, Fees, Total
    summary_csv = has_all(h, ["payout date", "charges", "refunds", "fees", "total"])
    return tx_csv or summary_csv


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    # Variant A: Shopify Payouts Summary CSV
    charges_col = find_col(df, "Charges")
    if charges_col and find_col(df, "Payout Date"):
        date_col = find_col(df, "Payout Date")
        refunds_col = find_col(df, "Refunds")
        adj_col = find_col(df, "Adjustments")
        fees_col = find_col(df, "Fees")
        total_col = find_col(df, "Total")
        status_col = find_col(df, "Status")

        rows = []
        for _, row in df.iterrows():
            status = str(row[status_col]).strip().lower() if status_col else ""
            if status in {"canceled", "failed"}:
                continue
            gross = parse_money(row[charges_col])
            adj = parse_money(row[adj_col]) if adj_col else 0.0
            if adj > 0:
                gross = round(gross + adj, 2)
            refunds = abs(parse_money(row[refunds_col])) if refunds_col else 0.0
            fees = abs(parse_money(row[fees_col])) if fees_col else 0.0
            if adj < 0:
                fees = round(fees + abs(adj), 2)
            net = parse_money(row[total_col]) if total_col else round(gross - fees - refunds, 2)
            rows.append(
                {
                    "date": parse_date_value(row[date_col]),
                    "gross": round(gross, 2),
                    "fees": round(fees, 2),
                    "refunds": round(refunds, 2),
                    "shipping": 0.0,
                    "tax": 0.0,
                    "net": round(net, 2),
                    "description": "Shopify Payout Summary",
                    "reference": "",
                }
            )
        return finalize_normalized(pd.DataFrame(rows), include_details=include_details)

    # Variant B: Shopify Payout Transactions CSV
    date_col = find_col(df, "Transaction Date", "Payout Date")
    type_col = find_col(df, "Type")
    order_col = find_col(df, "Order")
    payout_col = find_col(df, "Payout ID")
    amt_col = find_col(df, "Amount")
    fee_col = find_col(df, "Fee")
    net_col = find_col(df, "Net")
    tax_col = find_col(df, "Tax", "Taxes")
    ship_col = find_col(df, "Shipping")

    rows = []
    for _, row in df.iterrows():
        tx = str(row[type_col]).strip().lower() if type_col else "charge"
        amt = parse_money(row[amt_col]) if amt_col else 0.0
        fee = abs(parse_money(row[fee_col])) if fee_col else 0.0
        net = parse_money(row[net_col]) if net_col else round(amt - fee, 2)
        tax = parse_money(row[tax_col]) if tax_col else 0.0
        shipping = parse_money(row[ship_col]) if ship_col else 0.0

        gross = refunds = 0.0
        if tx in {"refund", "chargeback", "dispute"} or amt < 0:
            refunds = abs(amt)
            if fee_col and parse_money(row[fee_col]) < 0:
                fee = -abs(parse_money(row[fee_col]))
        else:
            gross = round(amt - tax - shipping, 2) if (tax or shipping) else amt

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fee, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": round(net, 2),
                "description": f"Shopify {tx}".strip(),
                "reference": str(row[order_col] if order_col else (row[payout_col] if payout_col else "")).strip(),
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
