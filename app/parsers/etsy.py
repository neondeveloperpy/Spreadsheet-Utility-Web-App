"""Etsy payout & payment account CSV parser."""
from __future__ import annotations

import pandas as pd

from app.parsers.base import (
    ParserInfo,
    finalize_normalized,
    find_col,
    has_all,
    has_any,
    header_set,
    parse_date_series,
    parse_money,
    parse_money_series,
)

PARSER_INFO = ParserInfo(
    slug="etsy",
    name="Etsy",
    kind="marketplace",
    description="Parse Etsy Payment Account or Sold Orders CSVs into QuickBooks & Xero journals.",
    sample_filename="etsy_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # Etsy Payment Account CSV: Date, Type, Title, Info, Currency, Amount, Fees & Taxes, Net
    payment_acct = has_all(h, ["date", "type", "amount", "net"]) and has_any(
        h, ["fees taxes", "fees and taxes", "title", "info"]
    )
    # Etsy Sold Orders / Deposits CSV
    orders_csv = has_all(h, ["sale date", "order value", "card processing fees", "order net"]) or has_all(
        h, ["sale date", "order total", "order net"]
    )
    return payment_acct or orders_csv


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    # Variant A: Etsy Sold Orders summary export (one row per order)
    sale_date_col = find_col(df, "Sale Date")
    order_value_col = find_col(df, "Order Value", "Order Total")
    if sale_date_col and order_value_col:
        out = pd.DataFrame(index=df.index)
        out["date"] = parse_date_series(df[sale_date_col], len(df))
        out["gross"] = parse_money_series(df[order_value_col], len(df))
        discount_col = find_col(df, "Discount Amount")
        if discount_col:
            out["gross"] = (out["gross"] - parse_money_series(df[discount_col], len(df)).abs()).round(2)
        out["shipping"] = parse_money_series(find_col(df, "Shipping") and df[find_col(df, "Shipping")], len(df))
        out["tax"] = parse_money_series(find_col(df, "Sales Tax", "Tax") and df[find_col(df, "Sales Tax", "Tax")], len(df))
        out["fees"] = parse_money_series(
            find_col(df, "Card Processing Fees", "Fees", "Fees & Taxes")
            and df[find_col(df, "Card Processing Fees", "Fees", "Fees & Taxes")],
            len(df),
        ).abs()
        refund_col = find_col(df, "Refund Amount", "Refunds")
        out["refunds"] = parse_money_series(refund_col and df[refund_col], len(df)).abs()
        net_col = find_col(df, "Order Net", "Adjusted Net Order Amount", "Net")
        if net_col:
            out["net"] = parse_money_series(df[net_col], len(df))
        else:
            out["net"] = (out["gross"] + out["shipping"] + out["tax"] - out["fees"] - out["refunds"]).round(2)
        if include_details:
            order_id_col = find_col(df, "Order ID")
            out["description"] = "Etsy Order" + (
                " #" + df[order_id_col].astype(str) if order_id_col else ""
            )
        return finalize_normalized(out, include_details=include_details)

    # Variant B: Etsy Payment Account ledger CSV (row per transaction: Sale, Fee, Tax, Shipping, Refund)
    date_col = find_col(df, "Date", "Transaction Date")
    type_col = find_col(df, "Type")
    title_col = find_col(df, "Title", "Description")
    info_col = find_col(df, "Info", "Reference")
    amt_col = find_col(df, "Amount")
    fee_col = find_col(df, "Fees & Taxes", "Fees and Taxes", "Fees")
    net_col = find_col(df, "Net")

    rows = []
    for _, row in df.iterrows():
        tx_type = str(row[type_col]).strip().lower() if type_col else ""
        title = str(row[title_col]).strip() if title_col else ""
        info = str(row[info_col]).strip() if info_col else ""
        combined = f"{tx_type} {title}".lower()

        amt = parse_money(row[amt_col]) if amt_col else 0.0
        fee_val = abs(parse_money(row[fee_col])) if fee_col else 0.0
        net_val = parse_money(row[net_col]) if net_col else (amt - fee_val)

        # Skip pure bank deposit transfer rows so we don't double count payouts
        if tx_type in {"deposit", "payout"}:
            continue

        gross = 0.0
        fees = fee_val
        refunds = 0.0
        shipping = 0.0
        tax = 0.0

        if "refund" in combined:
            refunds = abs(amt) if amt < 0 else abs(net_val)
            # If Etsy refunded part of a fee, net_val might reflect credit
            if fee_col and parse_money(row[fee_col]) > 0 and amt < 0:
                fees = -abs(parse_money(row[fee_col]))
        elif "shipping" in combined or "label" in combined:
            shipping = amt if amt != 0 else net_val
        elif "tax" in combined or "vat" in combined:
            tax = amt if amt != 0 else net_val
        elif "fee" in combined or "listing" in combined or "marketing" in combined or "ads" in combined:
            fees = abs(amt) if amt != 0 else abs(net_val)
            if fee_val and amt == 0:
                fees = fee_val
        else:
            # Standard Sale
            gross = amt

        if net_col and tx_type in {"sale", "payment", ""}:
            net = net_val
        elif tx_type in {"fee", "listing", "marketing", "ads"}:
            net = -abs(fees)
        elif "refund" in combined:
            net = round(-refunds - fees, 2) if net_col is None else net_val
        else:
            net = net_val if net_col else round(gross + shipping + tax - fees - refunds, 2)

        rows.append(
            {
                "date": parse_date_series(pd.Series([row[date_col] if date_col else ""])).iloc[0],
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": round(net, 2),
                "description": f"Etsy {title or tx_type}".strip(),
                "reference": info,
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
