"""Mercury Bank statement PDF & CSV parser."""
from __future__ import annotations

import pandas as pd

from app.parsers.bank_common import normalize_bank_dataframe
from app.parsers.base import ParserInfo, has_all, has_any, header_set

PARSER_INFO = ParserInfo(
    slug="mercury",
    name="Mercury",
    kind="bank",
    description="Convert Mercury startup checking statement PDFs and CSVs into CSV, QBO, or Xero.",
    accepted_extensions=".pdf,.csv",
    sample_filename="mercury_statement_sample.pdf",
)


def detect(headers) -> bool:
    h = header_set(headers)
    # Mercury CSV: Date (UTC), Description, Amount, Status, Source Account, Bank Description, Reference
    return has_all(h, ["date utc", "description", "amount"]) or (
        has_all(h, ["description", "amount"]) and has_any(h, ["bank description", "source account", "mercury category"])
    )


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    return normalize_bank_dataframe(df, "Mercury", include_details=include_details)
