"""Poshmark sales report CSV parser."""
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
    slug="poshmark",
    name="Poshmark",
    kind="marketplace",
    description="Parse Poshmark sales reports into QuickBooks & Xero journals.",
    sample_filename="poshmark_sales_sample.csv",
)

_REVERSED = ("return", "cancel", "refund")


def detect(headers) -> bool:
    return has_any(header_set(headers), ["poshmark fee", "posh fee", "poshmark fees", "posh fees"])


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Order Date", "Date Sold", "Date")
    price_col = find_col(df, "Item Price", "Order Price", "Order Total", "Sale Price", "Price")
    fee_col = find_col(df, "Poshmark Fee", "Posh Fee", "Poshmark Fees", "Posh Fees", "Seller Fee")
    net_col = find_col(df, "Net Earnings", "Seller Earnings", "Earnings", "Payout")
    status_col = find_col(df, "Status", "Order Status")
    title_col = find_col(df, "Listing Title", "Item Title", "Title")
    ref_col = find_col(df, "Order ID", "Order Number")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[price_col]) if price_col else 0.0
        fee = abs(parse_money(row[fee_col])) if fee_col else 0.0
        status = str(row[status_col]).strip().lower() if status_col else ""
        reversed_sale = any(w in status for w in _REVERSED)
        refunds = gross if reversed_sale else 0.0
        fees = 0.0 if reversed_sale else fee
        # Poshmark sells the prepaid label and collects and remits sales tax
        # itself, so neither buyer shipping nor tax is the seller's money.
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
                "description": str(row[title_col]).strip() if title_col and pd.notna(row[title_col]) else "Poshmark sale",
                "reference": str(row[ref_col]).strip() if ref_col and pd.notna(row[ref_col]) else "",
            }
        )
    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
