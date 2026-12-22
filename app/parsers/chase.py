"""Chase Bank statement PDF & CSV parser."""
from __future__ import annotations

import pandas as pd

from app.parsers.bank_common import normalize_bank_dataframe
from app.parsers.base import ParserInfo, has_all, has_any, header_set

PARSER_INFO = ParserInfo(
    slug="chase",
    name="Chase",
    kind="bank",
    description="Convert Chase checking or business statement PDFs and CSVs into clean CSV, QBO, or Xero.",
    accepted_extensions=".pdf,.csv",
    sample_filename="chase_statement_sample.pdf",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # Chase CSV: Details, Posting Date, Description, Amount, Type, Balance, Check or Slip #
    chase_csv = has_all(h, ["details", "posting date", "description", "amount"]) or has_all(
        h, ["posting date", "description", "amount", "balance"]
    )
    # Chase PDF table extracted by pdfplumber: Date, Description, Amount, Balance
    chase_pdf = has_all(h, ["date", "description", "amount"]) and has_any(h, ["balance", "check or slip"])
    return chase_csv or chase_pdf


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    return normalize_bank_dataframe(df, "Chase", include_details=include_details)
