"""Whatnot Seller Ledger & Payouts CSV parser."""
from __future__ import annotations

import pandas as pd

from app.parsers.base import (
    ParserInfo,
    finalize_normalized,
    find_col,
    has_any,
    header_set,
    parse_date_value,
    parse_money,
)

PARSER_INFO = ParserInfo(
    slug="whatnot",
    name="Whatnot",
    kind="marketplace",
    description="Parse Whatnot Seller Ledger & livestream payout CSVs into QuickBooks & Xero.",
    sample_filename="whatnot_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    has_whatnot = has_any(h, ["net earnings", "whatnot fee", "commission fee", "listing title", "livestream id"])
    has_amt = has_any(h, ["sale price", "gross amount", "payout amount", "net earnings"])
    return has_whatnot and has_amt


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Transaction Date", "Date", "Payout Date")
    gross_col = find_col(df, "Sale Price", "Gross Amount", "Subtotal")
    comm_col = find_col(df, "Commission Fee", "Whatnot Fee", "Platform Fee")
    proc_col = find_col(df, "Processing Fee", "Payment Processing Fee")
    refund_col = find_col(df, "Refund", "Refunds", "Refund Amount")
    ship_col = find_col(df, "Shipping", "Shipping Cost", "Shipping Paid")
    tax_col = find_col(df, "Sales Tax", "Tax")
    net_col = find_col(df, "Net Earnings", "Payout Amount", "Net")
    order_col = find_col(df, "Order ID", "Listing Title")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[gross_col]) if gross_col else 0.0
        comm = abs(parse_money(row[comm_col])) if comm_col else 0.0
        proc = abs(parse_money(row[proc_col])) if proc_col else 0.0
        fees = round(comm + proc, 2)
        refunds = abs(parse_money(row[refund_col])) if refund_col else 0.0
        shipping = parse_money(row[ship_col]) if ship_col else 0.0
        tax = parse_money(row[tax_col]) if tax_col else 0.0
        net = parse_money(row[net_col]) if net_col else round(gross + shipping + tax - fees - refunds, 2)

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": fees,
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": round(net, 2),
                "description": "Whatnot Payout",
                "reference": str(row[order_col]).strip() if order_col and pd.notna(row[order_col]) else "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
