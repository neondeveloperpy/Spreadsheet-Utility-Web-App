"""Order CSV -> sales tax by state summary (Excel) with reconciliation checks.

Works on order exports from Shopify, Etsy, WooCommerce, Square, BigCommerce and
similar tools: anything with a destination state and a tax amount per order.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.core.exceptions import ToolProcessingError
from app.core.registry import ReconciliationCheck, ReconciliationReport
from app.parsers.base import find_col, parse_date_value, parse_money_series

US_STATES: dict[str, str] = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
    "PR": "Puerto Rico", "GU": "Guam", "VI": "U.S. Virgin Islands", "AS": "American Samoa",
    "MP": "Northern Mariana Islands",
}
_NAME_TO_CODE = {name.lower(): code for code, name in US_STATES.items()}
_US_COUNTRIES = {"", "us", "usa", "u.s.", "u.s.a.", "united states", "united states of america"}

UNKNOWN = "Unknown / missing state"
NON_US = "Outside the US"

STATE_COLS = (
    "Shipping Province Code", "Shipping Province", "Shipping State", "Ship State",
    "Ship To State", "Ship-To State", "Shipping Address State", "Shipping State Code",
    "Ship State/Province", "State", "Province",
)
BILLING_STATE_COLS = ("Billing Province Code", "Billing Province", "Billing State")
COUNTRY_COLS = (
    "Shipping Country Code", "Shipping Country", "Ship Country", "Ship To Country",
    "Shipping Address Country", "Country",
)
TAX_COLS = ("Taxes", "Tax", "Sales Tax", "Total Tax", "Tax Amount", "Sales Tax Collected")
SUBTOTAL_COLS = ("Subtotal", "Order Subtotal", "Item Subtotal", "Item Total", "Order Value", "Product Total")
SHIPPING_COLS = ("Shipping", "Shipping Fee", "Shipping Cost", "Shipping Charged", "Shipping Total")
TOTAL_COLS = ("Total", "Order Total", "Grand Total", "Total Amount")
DATE_COLS = ("Created at", "Order Date", "Sale Date", "Date", "Paid at", "Created")
ORDER_COLS = ("Name", "Order ID", "Order Number", "Order #", "Order")


def normalize_state(value: Any) -> str:
    """Return a 2-letter US state code, or '' when it can't be recognised."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    if not text:
        return ""
    upper = text.upper().replace(".", "")
    if upper in US_STATES:
        return upper
    return _NAME_TO_CODE.get(text.lower().replace(".", ""), "")


def detect_columns(df: pd.DataFrame) -> dict[str, str | None]:
    return {
        "state": find_col(df, *STATE_COLS),
        "billing_state": find_col(df, *BILLING_STATE_COLS),
        "country": find_col(df, *COUNTRY_COLS),
        "tax": find_col(df, *TAX_COLS),
        "subtotal": find_col(df, *SUBTOTAL_COLS),
        "shipping": find_col(df, *SHIPPING_COLS),
        "total": find_col(df, *TOTAL_COLS),
        "date": find_col(df, *DATE_COLS),
        "order": find_col(df, *ORDER_COLS),
    }


def is_sales_tax_input(df: pd.DataFrame) -> bool:
    cols = detect_columns(df)
    return bool(cols["tax"] and (cols["state"] or cols["billing_state"]))


def _first_nonblank(series: pd.Series) -> Any:
    for v in series:
        if v is not None and not (isinstance(v, float) and pd.isna(v)) and str(v).strip():
            return v
    return ""


def build_order_table(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Collapse the raw export to one row per order with a clean state code.

    Returns (orders_df, info) where info carries values used by the checks.
    """
    cols = detect_columns(df)
    state_col = cols["state"] or cols["billing_state"]
    if not cols["tax"] or not state_col:
        found = ", ".join(str(c) for c in list(df.columns)[:12])
        raise ToolProcessingError(
            "This file needs a tax column (for example 'Taxes' or 'Sales Tax') and a state "
            "column (for example 'Shipping Province Code' or 'Ship State'). "
            f"Columns found: {found}."
        )

    n = len(df)
    work = pd.DataFrame(
        {
            "state_raw": df[state_col] if state_col else [""] * n,
            "country_raw": df[cols["country"]] if cols["country"] else [""] * n,
            "tax": parse_money_series(df[cols["tax"]], n),
            "subtotal": parse_money_series(df[cols["subtotal"]], n) if cols["subtotal"] else pd.Series([0.0] * n),
            "shipping": parse_money_series(df[cols["shipping"]], n) if cols["shipping"] else pd.Series([0.0] * n),
            "total": parse_money_series(df[cols["total"]], n) if cols["total"] else pd.Series([0.0] * n),
            "date": df[cols["date"]].apply(parse_date_value) if cols["date"] else pd.Series([""] * n),
        }
    )
    source_tax_total = round(float(work["tax"].sum()), 2)

    if cols["order"]:
        work["order_id"] = df[cols["order"]].astype(str).str.strip()
    else:
        work["order_id"] = ""
    blank_id = work["order_id"].isin(["", "nan", "None"])
    work.loc[blank_id, "order_id"] = [f"row-{i + 2}" for i in work.index[blank_id]]

    # Collapse to one row per order (vectorised so large exports stay fast).
    grouped = work.groupby("order_id", sort=False)
    size = grouped.size()
    orders = pd.DataFrame(index=size.index)
    orders["line_rows"] = size
    for text_col in ("state_raw", "country_raw", "date"):
        blanked = work[text_col].where(work[text_col].astype(str).str.strip().ne(""))
        orders[text_col] = blanked.groupby(work["order_id"], sort=False).first().fillna("")

    # Some exports repeat order-level amounts on every line-item row. When every
    # row of a multi-line order carries the identical non-zero value, count it once.
    repeated_tax = pd.Series(False, index=size.index)
    for money in ("tax", "subtotal", "shipping", "total"):
        col = work[money]
        nonzero = col.where(col != 0)
        by_order = nonzero.groupby(work["order_id"], sort=False)
        repeated = (size > 1) & (by_order.count() == size) & (by_order.nunique() == 1)
        summed = col.groupby(work["order_id"], sort=False).sum()
        orders[money] = summed.where(~repeated, by_order.first()).round(2)
        if money == "tax":
            repeated_tax = repeated
    repeated_orders = int(repeated_tax.sum())
    orders = orders.reset_index()

    codes = orders["state_raw"].map(normalize_state)
    countries = orders["country_raw"].astype(str).str.strip().str.lower()
    is_foreign = ~countries.isin(_US_COUNTRIES)

    def _label(code: str, foreign: bool) -> str:
        if foreign:
            return NON_US
        return code if code else UNKNOWN

    orders["state"] = [_label(c, f) for c, f in zip(codes, is_foreign)]

    info = {
        "columns": cols,
        "source_rows": n,
        "orders": len(orders),
        "source_tax_total": source_tax_total,
        "repeated_tax_orders": repeated_orders,
        "used_billing_state": bool(not cols["state"] and cols["billing_state"]),
        "has_total": bool(cols["total"]),
        "has_date": bool(cols["date"]),
        "has_subtotal": bool(cols["subtotal"]),
    }
    return orders[["order_id", "date", "state", "subtotal", "shipping", "tax", "total", "line_rows"]], info


def summarize_by_state(orders: pd.DataFrame) -> pd.DataFrame:
    g = orders.groupby("state", sort=False).agg(
        orders=("order_id", "count"),
        sales=("subtotal", "sum"),
        shipping=("shipping", "sum"),
        tax=("tax", "sum"),
    ).reset_index()
    g[["sales", "shipping", "tax"]] = g[["sales", "shipping", "tax"]].round(2)
    g["rate"] = g.apply(lambda r: round(r["tax"] / r["sales"], 4) if r["sales"] else 0.0, axis=1)
    # Real states alphabetically first, then the two catch-all buckets.
    special = {UNKNOWN: 1, NON_US: 2}
    g["_k"] = g["state"].map(lambda s: special.get(s, 0))
    g = g.sort_values(["_k", "state"]).drop(columns="_k").reset_index(drop=True)
    g.insert(1, "state_name", g["state"].map(lambda s: US_STATES.get(s, s)))
    g.columns = ["State", "State Name", "Orders", "Sales (Subtotal)", "Shipping", "Tax Collected", "Effective Tax Rate"]
    return g


def summarize_by_month(orders: pd.DataFrame) -> pd.DataFrame:
    dated = orders[orders["date"].astype(str).str.len() >= 7].copy()
    if dated.empty:
        return pd.DataFrame(columns=["State", "Month", "Orders", "Sales (Subtotal)", "Shipping", "Tax Collected"])
    dated["Month"] = dated["date"].astype(str).str[:7]
    g = dated.groupby(["state", "Month"], sort=True).agg(
        orders=("order_id", "count"),
        sales=("subtotal", "sum"),
        shipping=("shipping", "sum"),
        tax=("tax", "sum"),
    ).reset_index()
    g[["sales", "shipping", "tax"]] = g[["sales", "shipping", "tax"]].round(2)
    g.columns = ["State", "Month", "Orders", "Sales (Subtotal)", "Shipping", "Tax Collected"]
    return g


def build_report(orders: pd.DataFrame, summary: pd.DataFrame, info: dict[str, Any]) -> ReconciliationReport:
    checks: list[ReconciliationCheck] = []
    table_tax = round(float(summary["Tax Collected"].sum()), 2)
    src_tax = info["source_tax_total"]
    # Repeated-per-line exports are counted once, so compare against the
    # order-level total as well as the raw column sum.
    order_tax = round(float(orders["tax"].sum()), 2)
    diff = round(table_tax - order_tax, 2)
    checks.append(
        ReconciliationCheck(
            label="State table tax = order tax",
            passed=abs(diff) < 0.01,
            expected=f"${order_tax:,.2f}",
            actual=f"${table_tax:,.2f}",
            difference=f"${diff:,.2f}",
            severity="pass" if abs(diff) < 0.01 else "fail",
            note=f"{info['orders']:,} orders grouped into {len(summary):,} state row(s).",
        )
    )

    if info["repeated_tax_orders"]:
        raw_vs = round(src_tax - order_tax, 2)
        checks.append(
            ReconciliationCheck(
                label="Repeated order-level tax",
                passed=True,
                expected=f"${src_tax:,.2f} (raw column sum)",
                actual=f"${order_tax:,.2f} (counted once per order)",
                difference=f"${-raw_vs:,.2f}",
                severity="warn",
                note=(
                    f"{info['repeated_tax_orders']:,} multi-line order(s) repeat the same tax on every "
                    "line, so each was counted once. If your export lists a different tax per line, "
                    "check those orders."
                ),
            )
        )
    else:
        raw_diff = round(order_tax - src_tax, 2)
        checks.append(
            ReconciliationCheck(
                label="Tax ties to the uploaded file",
                passed=abs(raw_diff) < 0.01,
                expected=f"${src_tax:,.2f}",
                actual=f"${order_tax:,.2f}",
                difference=f"${raw_diff:,.2f}",
                severity="pass" if abs(raw_diff) < 0.01 else "fail",
                note="Sum of the tax column in your file compared with the summary.",
            )
        )

    unknown = orders[orders["state"] == UNKNOWN]
    if len(unknown):
        checks.append(
            ReconciliationCheck(
                label="Orders with a recognised state",
                passed=False,
                expected=f"{info['orders']:,} of {info['orders']:,}",
                actual=f"{info['orders'] - len(unknown):,} of {info['orders']:,}",
                difference=f"{len(unknown):,} order(s), ${unknown['tax'].sum():,.2f} tax",
                severity="warn",
                note="These orders are listed under 'Unknown / missing state'. Fix the state in your file if you need them assigned.",
            )
        )
    else:
        checks.append(
            ReconciliationCheck(
                label="Orders with a recognised state",
                passed=True,
                expected=f"{info['orders']:,}",
                actual=f"{info['orders']:,}",
                severity="pass",
                note="Every order mapped to a US state or the outside-US group.",
            )
        )

    if info["has_total"] and info["has_subtotal"]:
        calc = (orders["subtotal"] + orders["shipping"] + orders["tax"]).round(2)
        off = orders[(calc - orders["total"]).abs() >= 0.01]
        checks.append(
            ReconciliationCheck(
                label="Order totals add up (subtotal + shipping + tax = total)",
                passed=off.empty,
                expected=f"{info['orders']:,} order(s)",
                actual=f"{info['orders'] - len(off):,} order(s) match",
                difference=f"{len(off):,} differ",
                severity="pass" if off.empty else "warn",
                note=(
                    "All order totals tie out."
                    if off.empty
                    else "Differences are usually gift cards, tips, duties or discounts applied after tax."
                ),
            )
        )

    if info["used_billing_state"]:
        checks.append(
            ReconciliationCheck(
                label="State source",
                passed=True,
                expected="Shipping state",
                actual="Billing state",
                severity="warn",
                note="No shipping state column was found, so billing state was used. Sales tax is usually based on the ship-to state.",
            )
        )

    hard_ok = all(c.passed or c.severity == "warn" for c in checks)
    top = summary[~summary["State"].isin([UNKNOWN, NON_US])].sort_values("Tax Collected", ascending=False)
    return ReconciliationReport(
        passed=all(c.passed for c in checks),
        summary=(
            f"{info['orders']:,} orders summarised across {len(summary):,} state row(s); "
            f"${table_tax:,.2f} total tax collected."
        ),
        checks=checks,
        metrics={
            "Orders": f"{info['orders']:,}",
            "Sales": f"${summary['Sales (Subtotal)'].sum():,.2f}",
            "Shipping": f"${summary['Shipping'].sum():,.2f}",
            "Tax Collected": f"${table_tax:,.2f}",
            "Top State": (f"{top.iloc[0]['State']} (${top.iloc[0]['Tax Collected']:,.2f})" if len(top) else "—"),
        },
        allow_download=hard_ok and not orders.empty,
    )


def _style_header(ws) -> None:
    fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    for cell in ws[1]:
        cell.fill = fill
        cell.font = Font(color="FFFFFF", bold=True, size=10)
        cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.freeze_panes = "A2"


def _autosize(ws) -> None:
    for col in ws.columns:
        width = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max(width + 3, 11), 44)


def export_sales_tax_excel(
    orders: pd.DataFrame,
    out_path: Path,
    info: dict[str, Any],
    *,
    include_monthly: bool = True,
) -> tuple[pd.DataFrame, ReconciliationReport]:
    summary = summarize_by_state(orders)
    report = build_report(orders, summary, info)
    monthly = summarize_by_month(orders) if include_monthly and info["has_date"] else None

    checks_df = pd.DataFrame(
        [
            {
                "Check": c.label,
                "Status": "PASS" if c.passed else c.severity.upper(),
                "Expected": c.expected,
                "Actual": c.actual,
                "Difference": c.difference,
                "Notes": c.note,
            }
            for c in report.checks
        ]
    )
    orders_out = orders.rename(
        columns={
            "order_id": "Order", "date": "Date", "state": "State", "subtotal": "Sales (Subtotal)",
            "shipping": "Shipping", "tax": "Tax Collected", "total": "Order Total", "line_rows": "Rows in file",
        }
    )

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Tax by State", index=False)
        if monthly is not None and not monthly.empty:
            monthly.to_excel(writer, sheet_name="By State and Month", index=False)
        orders_out.to_excel(writer, sheet_name="Orders", index=False)
        checks_df.to_excel(writer, sheet_name="Checks", index=False)

        ws = writer.sheets["Tax by State"]
        _style_header(ws)
        last = ws.max_row
        total_row = last + 1
        ws.cell(row=total_row, column=1, value="TOTAL").font = Font(bold=True)
        for col_idx in (3, 4, 5, 6):  # Orders, Sales, Shipping, Tax
            letter = get_column_letter(col_idx)
            cell = ws.cell(row=total_row, column=col_idx, value=f"=SUM({letter}2:{letter}{last})")
            cell.font = Font(bold=True)
        rate_cell = ws.cell(row=total_row, column=7, value=f"=IF(D{total_row}=0,0,F{total_row}/D{total_row})")
        rate_cell.font = Font(bold=True)
        for r in range(2, total_row + 1):
            for c in (4, 5, 6):
                ws.cell(row=r, column=c).number_format = "$#,##0.00"
            ws.cell(row=r, column=7).number_format = "0.00%"
        _autosize(ws)

        for name, money_cols in (
            ("By State and Month", (4, 5, 6)),
            ("Orders", (4, 5, 6, 7)),
        ):
            if name in writer.sheets:
                sheet = writer.sheets[name]
                _style_header(sheet)
                for row in sheet.iter_rows(min_row=2):
                    for c in money_cols:
                        row[c - 1].number_format = "$#,##0.00"
                _autosize(sheet)
        _style_header(writer.sheets["Checks"])
        _autosize(writer.sheets["Checks"])

    return summary, report
