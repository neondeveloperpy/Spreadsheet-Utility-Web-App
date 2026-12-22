"""Gumroad Sales & Payouts CSV parser."""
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
    slug="gumroad",
    name="Gumroad",
    kind="marketplace",
    description="Parse Gumroad sales & creator payout CSVs into QuickBooks & Xero journals.",
    sample_filename="gumroad_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    return has_any(h, ["gumroad fee", "creator earnings", "gumroad fees"]) or (
        has_any(h, ["purchase date", "product name"]) and has_any(h, ["refunded", "affiliate fee", "vat"])
    )


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Purchase Date", "Date", "Payout Date")
    gross_col = find_col(df, "Price", "Sale Price", "Gross", "Subtotal")
    fee_col = find_col(df, "Gumroad Fee", "Gumroad Fees", "Fee")
    aff_col = find_col(df, "Affiliate Fee")
    refund_col = find_col(df, "Refunded", "Refund Amount", "Refunds")
    ship_col = find_col(df, "Shipping")
    tax_col = find_col(df, "Tax", "VAT", "Sales Tax")
    net_col = find_col(df, "Creator Earnings", "Net", "Net Earnings")
    prod_col = find_col(df, "Product Name", "Item Name", "Sale ID")

    rows = []
    for _, row in df.iterrows():
        gross = parse_money(row[gross_col]) if gross_col else 0.0
        gfee = abs(parse_money(row[fee_col])) if fee_col else 0.0
        afee = abs(parse_money(row[aff_col])) if aff_col else 0.0
        fees = round(gfee + afee, 2)

        # Gumroad's "Refunded" column can be a boolean ("Yes"/"True") or an amount
        refunds = 0.0
        if refund_col:
            raw_ref = str(row[refund_col]).strip().lower()
            if raw_ref in {"yes", "true", "1", "refunded"}:
                refunds = abs(gross)
            elif raw_ref not in {"no", "false", "0", "", "nan", "none"}:
                refunds = abs(parse_money(row[refund_col]))

        shipping = parse_money(row[ship_col]) if ship_col else 0.0
        tax = parse_money(row[tax_col]) if tax_col else 0.0
        net = parse_money(row[net_col]) if net_col else round(gross + shipping + tax - fees - refunds, 2)
        # A refund transaction row repeats the original price but carries
        # negative earnings: it is the refund itself, not a second sale.
        if refunds and net_col and net < 0:
            gross, shipping, tax, fees = 0.0, 0.0, 0.0, 0.0

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": fees,
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": round(net, 2),
                "description": str(row[prod_col]).strip() if prod_col and pd.notna(row[prod_col]) else "Gumroad Sale",
                "reference": "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
