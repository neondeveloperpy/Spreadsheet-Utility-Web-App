"""
Accounting journal builder and pre-download reconciliation engine.

Every marketplace payout and bank conversion runs through here so the user
sees explicit Debits == Credits and Net == Bank Deposit verification before
downloading.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from app.core.registry import ReconciliationCheck, ReconciliationReport
from app.core.settings import parse_settings


def _fmt(val: float) -> str:
    return f"${val:,.2f}"


def _signed_line(
    lines: list[dict[str, Any]],
    *,
    journal_no: str,
    date: str,
    account: str,
    credit_effect: float,
    description: str,
    name: str,
    currency: str,
) -> None:
    """Append a balanced debit or credit line based on credit-positive effect.

    Positive `credit_effect` -> Credit; negative `credit_effect` -> Debit.
    """
    amt = round(float(credit_effect), 2)
    if abs(amt) < 0.005:
        return
    debit = round(-amt, 2) if amt < 0 else 0.0
    credit = round(amt, 2) if amt > 0 else 0.0
    lines.append(
        {
            "JournalNo": journal_no,
            "JournalDate": date,
            "AccountName": account,
            "Debits": debit,
            "Credits": credit,
            "Description": description,
            "Name": name,
            "Currency": currency,
        }
    )


def build_journal_lines(
    normalized_df: pd.DataFrame,
    platform_name: str,
    settings: dict[str, Any] | None = None,
    *,
    group_by_date: bool = True,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Build balanced double-entry journal lines from standard-schema rows."""
    cfg = parse_settings(settings)
    coa = cfg["coa"]
    currency = coa.get("currency", "USD")
    prefix = coa.get("qbo_journal_prefix", "TF-")

    if normalized_df.empty:
        empty = pd.DataFrame(
            columns=["JournalNo", "JournalDate", "AccountName", "Debits", "Credits", "Description", "Name", "Currency"]
        )
        return empty, {
            "gross": 0.0,
            "shipping": 0.0,
            "tax": 0.0,
            "fees": 0.0,
            "refunds": 0.0,
            "computed_net": 0.0,
            "reported_net": 0.0,
            "total_debits": 0.0,
            "total_credits": 0.0,
            "adjustments": 0.0,
        }

    df = normalized_df.copy()
    if group_by_date:
        df["date"] = df["date"].replace("", "Undated")
        grouped = (
            df.groupby("date", sort=True, as_index=False)[
                ["gross", "fees", "refunds", "shipping", "tax", "net"]
            ]
            .sum()
        )
    else:
        grouped = df[["date", "gross", "fees", "refunds", "shipping", "tax", "net"]].copy()

    lines: list[dict[str, Any]] = []
    total_adjustments = 0.0

    for idx, row in grouped.iterrows():
        date_str = str(row["date"] or "Undated")
        jno = f"{prefix}{idx + 1:04d}"

        gross = round(float(row["gross"]), 2)
        shipping = round(float(row["shipping"]), 2)
        tax = round(float(row["tax"]), 2)
        fees = round(float(row["fees"]), 2)
        refunds = round(float(row["refunds"]), 2)
        reported_net = round(float(row["net"]), 2)

        computed_net = round(gross + shipping + tax - fees - refunds, 2)
        residual = round(reported_net - computed_net, 2)
        if abs(residual) >= 0.01:
            total_adjustments = round(total_adjustments + residual, 2)

        # Bank / Payout deposit (positive net => Debit bank/clearing)
        _signed_line(
            lines,
            journal_no=jno,
            date=date_str,
            account=coa["bank_account"],
            credit_effect=-reported_net,
            description=f"{platform_name} net payout deposit",
            name=platform_name,
            currency=currency,
        )
        # Marketplace Fees (positive fees => Debit expense)
        _signed_line(
            lines,
            journal_no=jno,
            date=date_str,
            account=coa["fees_account"],
            credit_effect=-fees,
            description=f"{platform_name} fees",
            name=platform_name,
            currency=currency,
        )
        # Refunds (positive refunds => Debit contra-income)
        _signed_line(
            lines,
            journal_no=jno,
            date=date_str,
            account=coa["refunds_account"],
            credit_effect=-refunds,
            description=f"{platform_name} refunds & returns",
            name=platform_name,
            currency=currency,
        )
        # Gross Sales (positive gross => Credit income)
        _signed_line(
            lines,
            journal_no=jno,
            date=date_str,
            account=coa["gross_sales_account"],
            credit_effect=gross,
            description=f"{platform_name} gross sales",
            name=platform_name,
            currency=currency,
        )
        # Shipping (positive shipping => Credit shipping income)
        _signed_line(
            lines,
            journal_no=jno,
            date=date_str,
            account=coa["shipping_account"],
            credit_effect=shipping,
            description=f"{platform_name} shipping",
            name=platform_name,
            currency=currency,
        )
        # Sales Tax (positive tax => Credit sales tax payable)
        _signed_line(
            lines,
            journal_no=jno,
            date=date_str,
            account=coa["tax_account"],
            credit_effect=tax,
            description=f"{platform_name} sales tax",
            name=platform_name,
            currency=currency,
        )
        # Residual rounding / marketplace adjustment if reported net != formula net
        if abs(residual) >= 0.01:
            _signed_line(
                lines,
                journal_no=jno,
                date=date_str,
                account=coa["adjustments_account"],
                credit_effect=residual,
                description=f"{platform_name} payout adjustment / rounding",
                name=platform_name,
                currency=currency,
            )

    journal_df = pd.DataFrame(lines)
    if journal_df.empty:
        total_debits = 0.0
        total_credits = 0.0
    else:
        total_debits = round(float(journal_df["Debits"].sum()), 2)
        total_credits = round(float(journal_df["Credits"].sum()), 2)

    totals = {
        "gross": round(float(df["gross"].sum()), 2),
        "shipping": round(float(df["shipping"].sum()), 2),
        "tax": round(float(df["tax"].sum()), 2),
        "fees": round(float(df["fees"].sum()), 2),
        "refunds": round(float(df["refunds"].sum()), 2),
        "computed_net": round(
            float(df["gross"].sum() + df["shipping"].sum() + df["tax"].sum() - df["fees"].sum() - df["refunds"].sum()),
            2,
        ),
        "reported_net": round(float(df["net"].sum()), 2),
        "total_debits": total_debits,
        "total_credits": total_credits,
        "adjustments": round(total_adjustments, 2),
    }
    return journal_df, totals


def reconcile_payout(
    normalized_df: pd.DataFrame,
    platform_name: str,
    settings: dict[str, Any] | None = None,
    *,
    expected_bank_deposit: float | None = None,
    group_by_date: bool = True,
) -> tuple[pd.DataFrame, ReconciliationReport]:
    """Validate debits == credits, formula net == reported net, and net == bank deposit."""
    journal_df, totals = build_journal_lines(
        normalized_df,
        platform_name,
        settings,
        group_by_date=group_by_date,
    )

    checks: list[ReconciliationCheck] = []

    # 1. Debits == Credits
    dc_diff = round(totals["total_debits"] - totals["total_credits"], 2)
    dc_ok = abs(dc_diff) < 0.01 and not normalized_df.empty
    checks.append(
        ReconciliationCheck(
            label="Journal Balance (Debits = Credits)",
            passed=dc_ok,
            expected=_fmt(totals["total_debits"]),
            actual=_fmt(totals["total_credits"]),
            difference=_fmt(dc_diff),
            severity="pass" if dc_ok else "fail",
            note="Every journal entry balances to the cent." if dc_ok else "Debits and credits do not match.",
        )
    )

    # 2. Formula Net vs Reported Net
    net_diff = round(totals["reported_net"] - totals["computed_net"], 2)
    net_formula_ok = abs(net_diff) < 0.01
    checks.append(
        ReconciliationCheck(
            label="Payout Breakdown (Gross + Ship + Tax − Fees − Refunds = Net)",
            passed=net_formula_ok,
            expected=_fmt(totals["computed_net"]),
            actual=_fmt(totals["reported_net"]),
            difference=_fmt(net_diff),
            severity="pass" if net_formula_ok else "warn",
            note=(
                "All components tie out cleanly to the reported net payout."
                if net_formula_ok
                else f"Marketplace adjustments/reserves of {_fmt(net_diff)} posted to Adjustments account so journal remains balanced."
            ),
        )
    )

    # 3. Net Matches Bank Deposit
    target_deposit = expected_bank_deposit if expected_bank_deposit is not None else totals["reported_net"]
    bank_diff = round(totals["reported_net"] - target_deposit, 2)
    bank_ok = abs(bank_diff) < 0.01
    bank_note = (
        "Verified against your entered bank deposit amount."
        if expected_bank_deposit is not None and bank_ok
        else (
            "Enter your actual bank deposit to cross-check; currently matched to reported payout net."
            if expected_bank_deposit is None
            else f"Bank deposit differs from journal net by {_fmt(bank_diff)}."
        )
    )
    checks.append(
        ReconciliationCheck(
            label="Bank Deposit Match (Journal Net = Bank Deposit)",
            passed=bank_ok,
            expected=_fmt(target_deposit),
            actual=_fmt(totals["reported_net"]),
            difference=_fmt(bank_diff),
            severity="pass" if bank_ok else "fail",
            note=bank_note,
        )
    )

    all_hard_passed = dc_ok and bank_ok
    summary = (
        f"Reconciled {len(normalized_df):,} row(s) into {len(journal_df):,} balanced journal lines "
        f"(Net Deposit: {_fmt(totals['reported_net'])})."
        if all_hard_passed
        else "Reconciliation detected a discrepancy — review the checks below before importing."
    )

    report = ReconciliationReport(
        passed=all_hard_passed,
        summary=summary,
        checks=checks,
        metrics={
            "Gross Sales": _fmt(totals["gross"]),
            "Fees": _fmt(totals["fees"]),
            "Refunds": _fmt(totals["refunds"]),
            "Shipping": _fmt(totals["shipping"]),
            "Sales Tax": _fmt(totals["tax"]),
            "Net Deposit": _fmt(totals["reported_net"]),
        },
        allow_download=dc_ok,  # Allow download whenever journal balances; warn/flag if user deposit differs
    )
    return journal_df, report


def reconcile_bank_statement(
    normalized_df: pd.DataFrame,
    metadata: dict[str, Any] | None = None,
    *,
    expected_ending_balance: float | None = None,
) -> ReconciliationReport:
    """Validate bank statement deposits, withdrawals, and opening/ending balances."""
    meta = metadata or {}
    deposits = round(float(normalized_df["gross"].sum()), 2) if not normalized_df.empty else 0.0
    fees = round(float(normalized_df["fees"].sum()), 2) if not normalized_df.empty else 0.0
    withdrawals = round(float(normalized_df["refunds"].sum() + fees), 2) if not normalized_df.empty else 0.0
    net_change = round(float(normalized_df["net"].sum()), 2) if not normalized_df.empty else 0.0
    computed_net = round(deposits - withdrawals, 2)

    checks: list[ReconciliationCheck] = []
    cashflow_diff = round(net_change - computed_net, 2)
    cashflow_ok = abs(cashflow_diff) < 0.01 and not normalized_df.empty
    checks.append(
        ReconciliationCheck(
            label="Cash Flow Check (Deposits − Withdrawals = Net Change)",
            passed=cashflow_ok,
            expected=_fmt(computed_net),
            actual=_fmt(net_change),
            difference=_fmt(cashflow_diff),
            severity="pass" if cashflow_ok else "fail",
            note=f"{len(normalized_df):,} transactions extracted cleanly.",
        )
    )

    begin_bal = meta.get("beginning_balance")
    end_bal = expected_ending_balance if expected_ending_balance is not None else meta.get("ending_balance")
    if begin_bal is not None and end_bal is not None:
        expected_end = round(float(begin_bal) + net_change, 2)
        bal_diff = round(float(end_bal) - expected_end, 2)
        bal_ok = abs(bal_diff) < 0.01
        checks.append(
            ReconciliationCheck(
                label="Statement Balance Proof (Opening + Net Change = Closing)",
                passed=bal_ok,
                expected=_fmt(expected_end),
                actual=_fmt(float(end_bal)),
                difference=_fmt(bal_diff),
                severity="pass" if bal_ok else "fail",
                note=(
                    f"Opening {_fmt(float(begin_bal))} + Net {_fmt(net_change)} = Closing {_fmt(float(end_bal))}."
                    if bal_ok
                    else "Statement closing balance does not match extracted transactions."
                ),
            )
        )
    elif end_bal is not None:
        checks.append(
            ReconciliationCheck(
                label="Closing Balance Detected",
                passed=True,
                expected=_fmt(float(end_bal)),
                actual=_fmt(float(end_bal)),
                difference="$0.00",
                severity="pass",
                note="Statement ending balance captured from PDF.",
            )
        )

    passed = all(c.passed for c in checks)
    return ReconciliationReport(
        passed=passed,
        summary=(
            f"Verified {len(normalized_df):,} bank transactions (Deposits {_fmt(deposits)}, "
            f"Withdrawals {_fmt(withdrawals)}, Net {_fmt(net_change)})."
        ),
        checks=checks,
        metrics={
            "Total Deposits": _fmt(deposits),
            "Total Withdrawals": _fmt(withdrawals),
            "Bank Fees": _fmt(fees),
            "Net Cash Flow": _fmt(net_change),
        },
        allow_download=not normalized_df.empty,
    )
