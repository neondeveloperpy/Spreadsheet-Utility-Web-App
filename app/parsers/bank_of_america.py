"""Bank of America statement PDF & CSV parser."""
from __future__ import annotations

import pandas as pd

from app.parsers.bank_common import normalize_bank_dataframe
from app.parsers.base import ParserInfo, has_all, has_any, header_set

PARSER_INFO = ParserInfo(
    slug="bank-of-america",
    name="Bank of America",
    kind="bank",
    description="Convert Bank of America statement PDFs and CSVs into clean CSV, Excel, or QuickBooks.",
    accepted_extensions=".pdf,.csv",
    sample_filename="bofa_statement_sample.pdf",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # BofA CSV: Date, Description, Amount, Running Bal.
    bofa_csv = has_all(h, ["date", "description", "amount", "running bal"]) or has_all(
        h, ["posted date", "payee", "amount"]
    )
    bofa_pdf = has_all(h, ["date", "description"]) and has_any(h, ["running balance", "running bal", "deposits", "withdrawals"])
    return bofa_csv or bofa_pdf


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    return normalize_bank_dataframe(df, "Bank of America", include_details=include_details)
