"""
Stateless settings schema for Chart-of-Accounts mapping and invoice branding.

Settings live in browser localStorage (under `tabulaflow_settings_v1`) or in
a user-downloaded JSON file -- no database is used. When a tool runs, the
browser submits `settings_json` alongside the form, and `parse_settings`
merges it cleanly onto `DEFAULT_SETTINGS`.
"""
from __future__ import annotations

import copy
import json
from typing import Any

DEFAULT_COA: dict[str, str] = {
    "bank_account": "Business Checking",
    "clearing_account": "Marketplace Payout Clearing",
    "gross_sales_account": "Marketplace Sales",
    "fees_account": "Merchant Processing Fees",
    "refunds_account": "Refunds and Allowances",
    "shipping_account": "Shipping Income",
    "tax_account": "Sales Tax Payable",
    "adjustments_account": "Marketplace Adjustments",
    "currency": "USD",
    "qbo_journal_prefix": "TF-",
    "xero_tax_rate": "Tax Exempt",
}

DEFAULT_BRANDING: dict[str, str] = {
    "company_name": "Your Company Name",
    "company_address": "",
    "company_email": "",
    "company_phone": "",
    "tax_id": "",
    "invoice_prefix": "INV-",
    "packing_slip_prefix": "PACK-",
    "payment_terms": "Net 30",
    "currency_symbol": "$",
    "accent_color": "#1d4ed8",
    "footer_note": "Thank you for your business!",
}

DEFAULT_SETTINGS: dict[str, Any] = {
    "version": 1,
    "coa": DEFAULT_COA,
    "branding": DEFAULT_BRANDING,
}


def get_default_settings() -> dict[str, Any]:
    return copy.deepcopy(DEFAULT_SETTINGS)


def parse_settings(raw: str | dict | None) -> dict[str, Any]:
    """Merge user-supplied JSON/dict settings with safe defaults."""
    merged = get_default_settings()
    if not raw:
        return merged

    data: Any = raw
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return merged
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return merged

    if not isinstance(data, dict):
        return merged

    coa_in = data.get("coa")
    if isinstance(coa_in, dict):
        for key, default_val in DEFAULT_COA.items():
            val = coa_in.get(key)
            if isinstance(val, str) and val.strip():
                merged["coa"][key] = val.strip()[:120]
            else:
                merged["coa"][key] = default_val

    brand_in = data.get("branding")
    if isinstance(brand_in, dict):
        for key, default_val in DEFAULT_BRANDING.items():
            val = brand_in.get(key)
            if isinstance(val, str):
                cleaned = val.strip()[:400]
                if cleaned or key == "tax_id":
                    merged["branding"][key] = cleaned

    return merged
