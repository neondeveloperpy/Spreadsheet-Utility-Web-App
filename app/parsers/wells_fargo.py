"""Wells Fargo statement PDF & CSV parser."""
from __future__ import annotations

import pandas as pd

from app.parsers.bank_common import normalize_bank_dataframe
from app.parsers.base import ParserInfo, has_all, has_any, header_set

PARSER_INFO = ParserInfo(
    slug="wells-fargo",
    name="Wells Fargo",
    kind="bank",
    description="Convert Wells Fargo statement PDFs and CSVs into clean CSV, Excel, or QuickBooks.",
    accepted_extensions=".pdf,.csv",
    sample_filename="wells_fargo_statement_sample.pdf",
)


def detect(headers) -> bool:
    h = header_set(headers)
    return has_all(h, ["date", "description"]) and has_any(
        h, ["deposits additions", "withdrawals subtractions", "ending daily balance", "check number"]
    )


def normalize(df: pd.DataFrame, *, include_details: bool = False) -> pd.DataFrame:
    return normalize_bank_dataframe(df, "Wells Fargo", include_details=include_details)
