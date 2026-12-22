"""
Bank statement PDF extraction powered by `pdfplumber`.

Extracts structured transaction rows and statement metadata (bank name,
opening/closing balance, summary totals) from bank statement PDFs so bank
parsers (`chase`, `bank_of_america`, `mercury`, `wells_fargo`) can detect
and normalize them with the same `detect()` / `normalize()` contract.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd
import pdfplumber

from app.core.exceptions import ValidationError
from app.parsers.base import parse_date_value, parse_money

# Matches lines like:
#   01/15/2026  STRIPE TRANSFER 12345          2,450.00    14,820.50
#   01/16       ACH DEBIT AWS CLOUD             -142.10    14,678.40
#   2026-01-18  CARD PURCHASE OFFICE DEPOT       -68.45
_TX_LINE_RE = re.compile(
    r"^(?P<date>(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?))\s+"
    r"(?P<desc>.+?)\s+"
    r"(?P<amt>[-+(]?\$?\d[\d,]*\.\d{2}\)?)"
    r"(?:\s+(?P<bal>[-+(]?\$?\d[\d,]*\.\d{2}\)?))?$"
)

_BALANCE_LINE_PATTERNS = {
    "beginning_balance": re.compile(
        r"(?:beginning|opening|previous)\s+balance[:\s]+([-+(]?\$?\d[\d,]*\.\d{2}\)?)",
        re.IGNORECASE,
    ),
    "ending_balance": re.compile(
        r"(?:ending|closing|new)\s+balance[:\s]+([-+(]?\$?\d[\d,]*\.\d{2}\)?)",
        re.IGNORECASE,
    ),
}

_BANK_HINTS = [
    ("chase", re.compile(r"\b(?:jpmorgan\s+chase|chase\s+bank|chase\s+business|chase\.com)\b", re.I)),
    ("bank-of-america", re.compile(r"\b(?:bank\s+of\s+america|bofa|bankofamerica)\b", re.I)),
    ("mercury", re.compile(r"\b(?:mercury\s+technologies|mercury\s+bank|mercury\.com|choice\s+financial\s+group.*mercury)\b", re.I)),
    ("wells-fargo", re.compile(r"\b(?:wells\s+fargo|wellsfargo)\b", re.I)),
]


def detect_bank_from_text(text: str) -> str | None:
    for slug, pattern in _BANK_HINTS:
        if pattern.search(text or ""):
            return slug
    return None


def _clean_table(table: list[list[Any]]) -> pd.DataFrame | None:
    rows = [
        [("" if cell is None else str(cell).replace("\n", " ").strip()) for cell in row]
        for row in table
        if row and any(cell is not None and str(cell).strip() for cell in row)
    ]
    if len(rows) < 2:
        return None

    # Find header row containing date + amount/description keywords
    header_idx = 0
    for idx, row in enumerate(rows[:4]):
        joined = " ".join(c.lower() for c in row)
        if "date" in joined and any(k in joined for k in ("description", "amount", "debit", "credit", "deposit", "balance")):
            header_idx = idx
            break

    headers = [c or f"col_{i}" for i, c in enumerate(rows[header_idx])]
    data_rows = [r for r in rows[header_idx + 1 :] if len(r) == len(headers)]
    if not data_rows:
        return None

    df = pd.DataFrame(data_rows, columns=headers)
    # Verify at least one row looks like a transaction (has a date or money value)
    joined_cols = " ".join(c.lower() for c in df.columns)
    if not any(k in joined_cols for k in ("date", "amount", "debit", "credit", "description")):
        return None
    return df


def _parse_text_transactions(text: str, default_year: str = "2026") -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    year = int(default_year)
    prev_month = 0
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        m = _TX_LINE_RE.match(line)
        if not m:
            continue

        raw_date = m.group("date")
        if re.match(r"^\d{1,2}/\d{1,2}$", raw_date):
            month = int(raw_date.split("/")[0])
            # Statements that span New Year list December rows before January
            # rows; roll the year forward when the month number wraps around.
            if prev_month >= 11 and month <= 2:
                year += 1
            prev_month = month
            raw_date = f"{raw_date}/{year}"

        desc = m.group("desc").strip()
        # Skip summary header/footer lines accidentally matching numbers
        if any(skip in desc.lower() for skip in ("beginning balance", "ending balance", "total deposits", "total withdrawals")):
            continue

        amt = parse_money(m.group("amt"))
        bal = parse_money(m.group("bal")) if m.group("bal") else None
        records.append(
            {
                "Date": parse_date_value(raw_date),
                "Description": desc,
                "Amount": amt,
                "Balance": bal if bal is not None else "",
            }
        )

    return pd.DataFrame(records)


def extract_bank_pdf(path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Read a bank statement PDF with `pdfplumber` and return `(df, metadata)`."""
    if not path.exists():
        raise ValidationError("Uploaded PDF could not be located.")

    full_text_parts: list[str] = []
    extracted_tables: list[pd.DataFrame] = []

    try:
        with pdfplumber.open(str(path)) as pdf:
            if not pdf.pages:
                raise ValidationError("That PDF has no readable pages.")

            for page in pdf.pages:
                text = page.extract_text() or ""
                if text:
                    full_text_parts.append(text)

                tables = page.extract_tables() or []
                for tbl in tables:
                    df_tbl = _clean_table(tbl)
                    if df_tbl is not None and not df_tbl.empty:
                        extracted_tables.append(df_tbl)
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(
            "We couldn't parse that PDF statement. Make sure it is a text-based "
            "bank statement PDF (not an encrypted or corrupted file)."
        ) from exc

    full_text = "\n".join(full_text_parts)
    bank_hint = detect_bank_from_text(full_text)

    year_match = re.search(r"\b(20\d{2})\b", full_text)
    default_year = year_match.group(1) if year_match else "2026"

    metadata: dict[str, Any] = {
        "source_format": "pdf",
        "bank_hint": bank_hint,
        "page_count": len(full_text_parts),
    }

    for key, pattern in _BALANCE_LINE_PATTERNS.items():
        m = pattern.search(full_text)
        if m:
            metadata[key] = parse_money(m.group(1))

    # Prefer structured tables extracted by pdfplumber if they contain rows;
    # otherwise fall back to line-by-line text parsing.
    if extracted_tables:
        # Combine tables that share column counts or pick the transaction tables
        tx_tables = []
        for tbl in extracted_tables:
            cols_lower = " ".join(str(c).lower() for c in tbl.columns)
            if "date" in cols_lower and any(k in cols_lower for k in ("amount", "debit", "credit", "deposit", "withdrawal")):
                tx_tables.append(tbl)
        if tx_tables:
            # Normalize column names across multi-page tables if identical count
            base_cols = list(tx_tables[0].columns)
            aligned = [tx_tables[0]]
            for t in tx_tables[1:]:
                if len(t.columns) == len(base_cols):
                    t_copy = t.copy()
                    t_copy.columns = base_cols
                    aligned.append(t_copy)
            df = pd.concat(aligned, ignore_index=True)
            # Filter out summary rows if present
            desc_col = next((c for c in df.columns if "desc" in str(c).lower()), None)
            if desc_col:
                mask = ~df[desc_col].astype(str).str.lower().str.contains(
                    "beginning balance|ending balance|total deposits|total withdrawals",
                    regex=True,
                    na=False,
                )
                df = df[mask].reset_index(drop=True)
            if not df.empty:
                return df, metadata

    text_df = _parse_text_transactions(full_text, default_year=default_year)
    if text_df.empty:
        raise ValidationError(
            "No transaction rows were found in that PDF. Try exporting a CSV "
            "statement or ensure the PDF contains selectable transaction text."
        )

    return text_df, metadata
