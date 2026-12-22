"""TikTok Shop Seller Center settlement CSV parser."""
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
    slug="tiktok-shop",
    name="TikTok Shop",
    kind="marketplace",
    description="Parse TikTok Shop settlement & order payout CSVs into QuickBooks & Xero journals.",
    sample_filename="tiktok_shop_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    has_tt = has_any(h, ["statement id", "order adjustment id", "tiktok commission fee", "settlement amount", "total settlement amount"])
    has_rev = has_any(h, ["total revenue", "gross sales", "subtotal after seller discounts", "order created time", "statement date"])
    return has_tt and has_rev


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Statement Date", "Order settled time", "Order created time", "Date")
    gross_col = find_col(df, "Gross Sales", "Total revenue", "Subtotal after seller discounts", "Product Sales")
    fee_col = find_col(df, "Total Fees", "Platform Commission", "TikTok Commission Fee", "Transaction Fee")
    refund_col = find_col(df, "Customer Refund", "Refunds", "Refund Amount")
    ship_col = find_col(df, "Shipping Fee", "Shipping", "Customer-paid shipping")
    tax_col = find_col(df, "Sales Tax", "Tax")
    net_col = find_col(df, "Total Settlement Amount", "Settlement Amount", "Net Payout", "Net")
    id_col = find_col(df, "Statement ID", "Order/adjustment ID", "Order ID")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[gross_col]) if gross_col else 0.0
        fees = abs(parse_money(row[fee_col])) if fee_col else 0.0
        refunds = abs(parse_money(row[refund_col])) if refund_col else 0.0
        shipping = parse_money(row[ship_col]) if ship_col else 0.0
        tax = parse_money(row[tax_col]) if tax_col else 0.0
        net = parse_money(row[net_col]) if net_col else round(gross + shipping + tax - fees - refunds, 2)

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": round(net, 2),
                "description": "TikTok Shop Settlement",
                "reference": str(row[id_col]).strip() if id_col and pd.notna(row[id_col]) else "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
