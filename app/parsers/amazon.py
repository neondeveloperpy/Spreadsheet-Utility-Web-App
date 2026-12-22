"""Amazon Seller Central settlement & date-range transaction CSV parser."""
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
    parse_date_value,
    parse_money,
    parse_money_series,
)

PARSER_INFO = ParserInfo(
    slug="amazon",
    name="Amazon",
    kind="marketplace",
    description="Parse Amazon Seller Central settlement or date-range reports into balanced journals.",
    sample_filename="amazon_payout_sample.csv",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # Amazon Date Range Transaction Report
    date_range = has_all(h, ["product sales", "selling fees"]) and has_any(
        h, ["fba fees", "settlement id", "marketplace facilitator tax", "total"]
    )
    # Amazon Flat File Settlement Report
    settlement = has_all(h, ["settlement id", "transaction type", "amount description", "amount"])
    return date_range or settlement


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    if df.empty:
        return finalize_normalized(pd.DataFrame(), include_details=include_details)

    # Variant A: Date Range Transaction Report
    product_sales_col = find_col(df, "product sales", "Product Sales")
    selling_fees_col = find_col(df, "selling fees", "Selling Fees")
    if product_sales_col and selling_fees_col:
        date_col = find_col(df, "date/time", "date time", "deposit-date", "Date")
        ship_col = find_col(df, "shipping credits", "Shipping Credits")
        promo_col = find_col(df, "promotional rebates", "Promotional Rebates")
        tax_col = find_col(df, "sales tax collected", "product sales tax", "Sales Tax Collected")
        fac_tax_col = find_col(df, "Marketplace Facilitator Tax", "marketplace facilitator tax")
        fba_col = find_col(df, "fba fees", "FBA Fees")
        other_fee_col = find_col(df, "other transaction fees", "Other Transaction Fees")
        other_col = find_col(df, "other", "Other")
        total_col = find_col(df, "total", "Total")
        type_col = find_col(df, "type", "Type")
        order_col = find_col(df, "order id", "Order ID")

        rows = []
        for _, row in df.iterrows():
            tx_type = str(row[type_col]).strip().lower() if type_col else ""
            if tx_type in {"transfer", "deposit"}:
                continue

            sales = parse_money(row[product_sales_col])
            promo = parse_money(row[promo_col]) if promo_col else 0.0
            ship = parse_money(row[ship_col]) if ship_col else 0.0
            tax_collected = parse_money(row[tax_col]) if tax_col else 0.0
            fac_tax = parse_money(row[fac_tax_col]) if fac_tax_col else 0.0
            selling_fee = parse_money(row[selling_fees_col])
            fba_fee = parse_money(row[fba_col]) if fba_col else 0.0
            other_fee = parse_money(row[other_fee_col]) if other_fee_col else 0.0
            other = parse_money(row[other_col]) if other_col else 0.0

            net_tax = round(tax_collected + fac_tax, 2)
            total_val = parse_money(row[total_col]) if total_col else None

            if "refund" in tx_type:
                refunds = round(abs(sales + promo + ship + net_tax), 2)
                gross = 0.0
                shipping = 0.0
                tax = 0.0
                # Refund fee credit reduces fees (negative fee or positive adjustment)
                fees = round(-(selling_fee + fba_fee + other_fee), 2)
                if total_val is not None:
                    # Keep fees consistent with refund + total
                    fees = round(-refunds - total_val, 2) if fees == 0 else fees
            else:
                gross = round(sales + promo, 2)
                shipping = round(ship, 2)
                tax = net_tax
                fees = round(abs(selling_fee) + abs(fba_fee) + abs(other_fee) + max(0.0, -other), 2)
                if other > 0:
                    gross = round(gross + other, 2)
                refunds = 0.0

            net = total_val if total_val is not None else round(gross + shipping + tax - fees - refunds, 2)
            rows.append(
                {
                    "date": parse_date_value(row[date_col]) if date_col else "",
                    "gross": round(gross, 2),
                    "fees": round(fees, 2),
                    "refunds": round(refunds, 2),
                    "shipping": round(shipping, 2),
                    "tax": round(tax, 2),
                    "net": round(net, 2),
                    "description": f"Amazon {row[type_col] if type_col else 'Order'}".strip(),
                    "reference": str(row[order_col]).strip() if order_col else "",
                }
            )
        return finalize_normalized(pd.DataFrame(rows), include_details=include_details)

    # Variant B: Amazon Settlement Flat File (one line per amount-description)
    date_col = find_col(df, "posted-date", "posted-date-time", "deposit-date", "settlement-end-date")
    tx_col = find_col(df, "transaction-type", "transaction type")
    desc_col = find_col(df, "amount-description", "amount description")
    amt_type_col = find_col(df, "amount-type", "amount type")
    amt_col = find_col(df, "amount")
    order_col = find_col(df, "order-id", "order id")

    rows = []
    for _, row in df.iterrows():
        tx = str(row[tx_col]).strip().lower() if tx_col else ""
        desc = str(row[desc_col]).strip().lower() if desc_col else ""
        amt_type = str(row[amt_type_col]).strip().lower() if amt_type_col else ""
        amt = parse_money(row[amt_col]) if amt_col else 0.0
        if amt == 0.0:
            continue

        gross = fees = refunds = shipping = tax = 0.0
        if "refund" in tx:
            if "fee" in amt_type or "commission" in desc or "refundcommission" in desc:
                fees = -amt  # fee credit reduces fees
            else:
                refunds = abs(amt)
        elif "shipping" in desc:
            shipping = amt
        elif "tax" in desc or "tax" in amt_type:
            tax = amt
        elif "fee" in amt_type or "fee" in desc or "commission" in desc or "fba" in desc or amt < 0:
            fees = abs(amt)
        else:
            gross = amt

        net = round(gross + shipping + tax - fees - refunds, 2)
        rows.append(
            {
                "date": parse_date_value(row[date_col]) if date_col else "",
                "gross": round(gross, 2),
                "fees": round(fees, 2),
                "refunds": round(refunds, 2),
                "shipping": round(shipping, 2),
                "tax": round(tax, 2),
                "net": net,
                "description": f"Amazon {desc or tx}".strip(),
                "reference": str(row[order_col]).strip() if order_col else "",
            }
        )

    return finalize_normalized(pd.DataFrame(rows), include_details=include_details)
