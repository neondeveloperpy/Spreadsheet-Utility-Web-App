"""Depop sales / transaction history CSV parser."""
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
    slug="depop",
    name="Depop",
    kind="marketplace",
    description="Parse Depop sales exports into QuickBooks & Xero journals.",
    sample_filename="depop_sales_sample.csv",
)

_REVERSED = ("refund", "cancel", "return")


def detect(headers) -> bool:
    h = header_set(headers)
    return has_any(h, ["depop fee", "depop fees", "depop payments fee", "depop payment fee"]) or (
        has_all(h, ["date of sale", "item price"]) and has_any(h, ["payment processing fee", "marketplace fee"])
    )


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Date of sale", "Date", "Sale Date")
    price_col = find_col(df, "Item price", "Price", "Sale Price")
    ship_col = find_col(df, "Shipping charged", "Shipping to buyer", "Buyer shipping cost", "Shipping")
    fee_cols = [
        c
        for c in (
            find_col(df, "Depop fee", "Depop fees"),
            find_col(df, "Depop payments fee", "Depop payment fee"),
            find_col(df, "Payment processing fee"),
            find_col(df, "Marketplace fee"),
            find_col(df, "Boosting fee"),
            find_col(df, "Shipping label cost", "Label cost"),
        )
        if c
    ]
    net_col = find_col(df, "Net payout", "Payout", "Net")
    status_col = find_col(df, "Status")
    item_col = find_col(df, "Item", "Item description", "Description")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[price_col]) if price_col else 0.0
        shipping = parse_money(row[ship_col]) if ship_col else 0.0
        fees = round(sum(abs(parse_money(row[c])) for c in fee_cols), 2)
        status = str(row[status_col]).strip().lower() if status_col else ""
        refunds = 0.0
        if any(w in status for w in _REVERSED):
            refunds = round(gross + shipping, 2)
            fees = 0.0
        # Depop collects and remits sales tax itself, so it is not posted.
        net = parse_money(row[net_col]) if net_col else round(gross + shipping - fees - refunds, 2)

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": 0.0,
                "net": round(net, 2),
                "description": str(row[item_col]).strip() if item_col and pd.notna(row[item_col]) else "Depop sale",
                "reference": "",
            }
        )
    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
