"""Mercari sales report CSV parser."""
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
    slug="mercari",
    name="Mercari",
    kind="marketplace",
    description="Parse Mercari sales reports into QuickBooks & Xero journals.",
    sample_filename="mercari_sales_sample.csv",
)

_REVERSED = ("refund", "cancel", "return")


def detect(headers) -> bool:
    h = header_set(headers)
    return has_any(h, ["mercari fee", "mercari fees"]) or (
        has_all(h, ["selling fee", "payment processing fee"]) and has_any(h, ["net proceeds", "item title", "date sold"])
    )


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Date Sold", "Order Date", "Date")
    price_col = find_col(df, "Sale Price", "Item Price", "Price")
    fee_cols = [
        c
        for c in (
            find_col(df, "Selling Fee", "Mercari Fee", "Mercari Fees"),
            find_col(df, "Payment Processing Fee", "Merchant Fee"),
            find_col(df, "Shipping Label Cost", "Shipping Cost"),
        )
        if c
    ]
    net_col = find_col(df, "Net Proceeds", "Net Earnings", "Earnings", "Net")
    status_col = find_col(df, "Status")
    title_col = find_col(df, "Item Title", "Title")
    ref_col = find_col(df, "Order ID", "Order Number")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[price_col]) if price_col else 0.0
        fees = round(sum(abs(parse_money(row[c])) for c in fee_cols), 2)
        status = str(row[status_col]).strip().lower() if status_col else ""
        refunds = 0.0
        if any(w in status for w in _REVERSED):
            refunds = gross
            fees = 0.0
        # Mercari collects and remits sales tax, and usually the buyer pays
        # shipping directly, so neither is posted.
        net = parse_money(row[net_col]) if net_col else round(gross - fees - refunds, 2)

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": 0.0,
                "tax": 0.0,
                "net": round(net, 2),
                "description": str(row[title_col]).strip() if title_col and pd.notna(row[title_col]) else "Mercari sale",
                "reference": str(row[ref_col]).strip() if ref_col and pd.notna(row[ref_col]) else "",
            }
        )
    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
