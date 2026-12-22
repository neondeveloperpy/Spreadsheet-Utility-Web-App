"""eBay Transaction Report CSV parser (Seller Hub, Reports, Downloads)."""
from __future__ import annotations

import pandas as pd

from app.parsers.base import (
    ParserInfo,
    finalize_normalized,
    find_col,
    has_any,
    header_set,
    norm_header,
    parse_date_value,
    parse_money,
)

PARSER_INFO = ParserInfo(
    slug="ebay",
    name="eBay",
    kind="marketplace",
    description="Parse eBay Seller Hub transaction reports into QuickBooks & Xero journals.",
    sample_filename="ebay_transactions_sample.csv",
)

_SKIP_TYPES = ("payout", "transfer")


def detect(headers) -> bool:
    h = header_set(headers)
    return "transaction creation date" in h and has_any(
        h,
        [
            "gross transaction amount",
            "final value fee fixed",
            "final value fee variable",
            "ebay collected tax",
            "seller collected tax",
        ],
    )


def _fee_columns(df: pd.DataFrame) -> list[str]:
    cols = []
    for col in df.columns:
        n = norm_header(col)
        if ("fee" in n.split() or n.endswith("fee")) and "payout" not in n and "exchange" not in n:
            cols.append(col)
    return cols


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    date_col = find_col(df, "Transaction creation date", "Date")
    type_col = find_col(df, "Type")
    order_col = find_col(df, "Order number", "Legacy order ID")
    title_col = find_col(df, "Item title", "Description")
    subtotal_col = find_col(df, "Item subtotal")
    ship_col = find_col(df, "Shipping and handling")
    seller_tax_col = find_col(df, "Seller collected tax")
    gross_col = find_col(df, "Gross transaction amount")
    net_col = find_col(df, "Net amount")
    fee_cols = _fee_columns(df)

    rows = []
    for _, row in df.iterrows():
        tx_type = str(row[type_col]).strip().lower() if type_col else "order"
        if any(word in tx_type for word in _SKIP_TYPES):
            continue  # payouts only move money that was already counted

        net = parse_money(row[net_col]) if net_col else 0.0
        fees_abs = round(sum(abs(parse_money(row[c])) for c in fee_cols), 2)
        gross = shipping = tax = fees = refunds = 0.0

        if "refund" in tx_type:
            # The refunded item+shipping, with any returned fees as a fee credit.
            refunds = round(max(-net, 0.0) + fees_abs, 2)
            fees = -fees_abs
        elif tx_type in {"order", "sale", "charge"} or (gross_col and parse_money(row[gross_col]) > 0 and fees_abs):
            shipping = parse_money(row[ship_col]) if ship_col else 0.0
            tax = parse_money(row[seller_tax_col]) if seller_tax_col else 0.0
            if subtotal_col and parse_money(row[subtotal_col]):
                gross = parse_money(row[subtotal_col])
            else:
                gross = (parse_money(row[gross_col]) if gross_col else net) - shipping - tax
            fees = fees_abs
        else:
            # Shipping labels, ad fees, disputes, adjustments: net cost or credit.
            fees = -net

        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": round(net, 2),
                "type": str(row[type_col]).strip() if type_col else "",
                "description": str(row[title_col]).strip() if title_col and pd.notna(row[title_col]) else "eBay transaction",
                "reference": str(row[order_col]).strip() if order_col and pd.notna(row[order_col]) else "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
