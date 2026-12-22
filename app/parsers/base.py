"""
Shared utilities and standard schema helpers for marketplace and bank parsers.

Every parser module in `app/parsers/` exposes:
- `PARSER_INFO`: metadata (slug, name, kind, description, sample_filename)
- `detect(headers) -> bool`: inspects column headers (list/Index or DataFrame)
- `normalize(df) -> pd.DataFrame`: returns the standard schema:
  `date, gross, fees, refunds, shipping, tax, net`
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

import pandas as pd

STANDARD_SCHEMA: list[str] = [
    "date",
    "gross",
    "fees",
    "refunds",
    "shipping",
    "tax",
    "net",
]


@dataclass(frozen=True)
class ParserInfo:
    slug: str
    name: str
    kind: str  # "marketplace" | "bank"
    description: str
    accepted_extensions: str = ".csv,.xlsx,.xls"
    sample_filename: str = ""


def extract_headers(headers_or_df: Iterable[str] | pd.DataFrame) -> list[str]:
    if isinstance(headers_or_df, pd.DataFrame):
        return [str(c) for c in headers_or_df.columns]
    return [str(h) for h in headers_or_df]


def norm_header(header: str) -> str:
    """Normalize a column header for resilient matching."""
    text = str(header).strip().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def header_set(headers_or_df: Iterable[str] | pd.DataFrame) -> set[str]:
    return {norm_header(h) for h in extract_headers(headers_or_df)}


def has_all(headers: set[str], required: Sequence[str]) -> bool:
    return all(norm_header(r) in headers for r in required)


def has_any(headers: set[str], candidates: Sequence[str]) -> bool:
    return any(norm_header(c) in headers for c in candidates)


def find_col(df: pd.DataFrame, *candidates: str) -> str | None:
    """Return the first actual column name in `df` matching any candidate."""
    lookup: dict[str, str] = {}
    for col in df.columns:
        key = norm_header(str(col))
        if key not in lookup:
            lookup[key] = str(col)
    for cand in candidates:
        matched = lookup.get(norm_header(cand))
        if matched is not None:
            return matched
    return None


def parse_money(val) -> float:
    """Parse currency strings like '$1,234.56', '(45.00)', '-$12.30', '--' -> float."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    if isinstance(val, (int, float)):
        return round(float(val), 2)

    s = str(val).strip()
    if not s or s in {"--", "-", "N/A", "n/a", "nan", "None", "null"}:
        return 0.0

    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1].strip()
    if s.startswith("-"):
        negative = True
        s = s[1:].strip()
    elif s.startswith("+"):
        s = s[1:].strip()

    s = re.sub(r"[^0-9.]", "", s)
    if not s or s == ".":
        return 0.0
    try:
        num = float(s)
    except ValueError:
        return 0.0
    return round(-num if negative else num, 2)


def parse_money_series(series: pd.Series | None, length: int = 0) -> pd.Series:
    if series is None:
        return pd.Series([0.0] * length, dtype="float64")
    return series.apply(parse_money).astype("float64")


def parse_date_value(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    if not s:
        return ""
    # Strip common timezone suffixes like ' UTC' or ' PST'
    s_clean = re.sub(r"\s+(UTC|GMT|EST|EDT|PST|PDT|CST|CDT)$", "", s, flags=re.IGNORECASE)
    try:
        dt = pd.to_datetime(s_clean, errors="coerce")
        if pd.notna(dt):
            return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    return s[:10]


def parse_date_series(series: pd.Series | None, length: int = 0) -> pd.Series:
    if series is None:
        return pd.Series([""] * length, dtype="object")
    return series.apply(parse_date_value)


def finalize_normalized(
    df: pd.DataFrame,
    *,
    include_details: bool = False,
) -> pd.DataFrame:
    """Enforce standard schema columns, types, rounding, and ordering."""
    out = pd.DataFrame(index=df.index)
    out["date"] = df["date"].fillna("").astype(str) if "date" in df else ""
    for col in ("gross", "fees", "refunds", "shipping", "tax", "net"):
        if col in df:
            out[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).round(2)
        else:
            out[col] = 0.0

    # Drop completely blank rows (e.g. trailing totals/empty rows)
    non_empty = (
        (out["date"].str.strip() != "")
        | (out["gross"] != 0.0)
        | (out["fees"] != 0.0)
        | (out["refunds"] != 0.0)
        | (out["shipping"] != 0.0)
        | (out["tax"] != 0.0)
        | (out["net"] != 0.0)
    )
    out = out[non_empty].copy()

    if include_details:
        for extra in ("description", "reference", "type", "balance"):
            if extra in df.columns:
                out[extra] = df.loc[out.index, extra].fillna("").astype(str) if extra != "balance" else pd.to_numeric(df.loc[out.index, extra], errors="coerce")

    out = out.reset_index(drop=True)
    if not include_details:
        return out[STANDARD_SCHEMA]
    return out
