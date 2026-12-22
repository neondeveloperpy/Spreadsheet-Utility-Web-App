"""Faire Brand Payouts & Order Settlement CSV parser."""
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
    slug="faire",
    name="Faire",
    kind="marketplace",
    description="Parse Faire wholesale payout & commission CSVs into QuickBooks & Xero journals.",
    sample_filename="faire_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    has_faire = has_any(h, ["faire commission", "net payout", "payout fee", "order number"])
    has_fields = has_any(h, ["commission", "faire commission"]) and has_any(h, ["net payout", "payout date"])
    return has_faire and has_fields


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Payout Date", "Order Date", "Date")
    gross_col = find_col(df, "Order Total", "Subtotal", "Gross Sales")
    comm_col = find_col(df, "Faire Commission", "Commission")
    payout_fee_col = find_col(df, "Payout Fee", "Processing Fee")
    refund_col = find_col(df, "Refunds", "Returns", "Refund Amount")
    ship_col = find_col(df, "Shipping", "Shipping Cost")
    tax_col = find_col(df, "Tax", "Sales Tax")
    net_col = find_col(df, "Net Payout", "Net")
    order_col = find_col(df, "Order Number", "Payout ID")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[gross_col]) if gross_col else 0.0
        comm = abs(parse_money(row[comm_col])) if comm_col else 0.0
        pfee = abs(parse_money(row[payout_fee_col])) if payout_fee_col else 0.0
        fees = round(comm + pfee, 2)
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
                "description": "Faire Wholesale Payout",
                "reference": str(row[order_col]).strip() if order_col and pd.notna(row[order_col]) else "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
