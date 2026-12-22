"""
Marketplace and bank parser registry.

Every parser module exposes `PARSER_INFO`, `detect(headers)`, and `normalize(df)`.
"""
from __future__ import annotations

from typing import Iterable

import pandas as pd

from app.parsers import (
    amazon,
    bank_of_america,
    chase,
    depop,
    ebay,
    etsy,
    faire,
    gumroad,
    mercari,
    mercury,
    poshmark,
    shopify,
    stripe,
    tiktok_shop,
    walmart,
    wells_fargo,
    whatnot,
)

MARKETPLACE_PARSERS = [
    etsy,
    amazon,
    shopify,
    stripe,
    tiktok_shop,
    ebay,
    walmart,
    poshmark,
    depop,
    mercari,
    whatnot,
    faire,
    gumroad,
]

BANK_PARSERS = [
    chase,
    bank_of_america,
    mercury,
    wells_fargo,
]

ALL_PARSERS = MARKETPLACE_PARSERS + BANK_PARSERS

_BY_SLUG = {p.PARSER_INFO.slug: p for p in ALL_PARSERS}
_BY_SLUG["bank_of_america"] = bank_of_america
_BY_SLUG["tiktok_shop"] = tiktok_shop
_BY_SLUG["wells_fargo"] = wells_fargo


def get_parser(slug: str):
    return _BY_SLUG.get((slug or "").strip().lower())


def detect_parser(
    headers_or_df: Iterable[str] | pd.DataFrame,
    *,
    kind: str | None = None,
    hint: str | None = None,
):
    """Return the first matching parser module, or None if unrecognized."""
    if hint:
        hinted = get_parser(hint)
        if hinted is not None and (kind is None or hinted.PARSER_INFO.kind == kind):
            return hinted

    candidates = (
        MARKETPLACE_PARSERS if kind == "marketplace"
        else BANK_PARSERS if kind == "bank"
        else ALL_PARSERS
    )
    for parser in candidates:
        if parser.detect(headers_or_df):
            return parser
    return None
