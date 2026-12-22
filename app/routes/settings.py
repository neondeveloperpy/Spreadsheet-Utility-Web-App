"""Browser-storage & JSON-file Settings page (no database)."""
from __future__ import annotations

import json

from fasthtml.common import *

from app.components.layout.layout import Layout
from app.components.shared.buttons import PrimaryButton, SecondaryButton
from app.core.settings import DEFAULT_BRANDING, DEFAULT_COA, get_default_settings


def _field(section: str, key: str, label: str, default_val: str, *, placeholder: str = "", multiline: bool = False):
    input_id = f"setting-{section}-{key}"
    ctrl = (
        Textarea(
            default_val,
            id=input_id,
            name=f"{section}.{key}",
            rows=2,
            placeholder=placeholder,
            cls="form-input",
            data_setting_section=section,
            data_setting_key=key,
        )
        if multiline
        else Input(
            type="color" if key == "accent_color" else "text",
            value=default_val,
            id=input_id,
            name=f"{section}.{key}",
            placeholder=placeholder,
            cls="form-input h-10 p-1" if key == "accent_color" else "form-input",
            data_setting_section=section,
            data_setting_key=key,
        )
    )
    return Div(
        Label(label, fr=input_id, cls="text-sm font-medium text-slate-700"),
        ctrl,
        cls="space-y-1.5",
    )


def register_routes(rt):

    @rt("/settings", methods=["GET"])
    def settings_page():
        defaults_json = json.dumps(get_default_settings())

        coa_fields = [
            _field("coa", "bank_account", "Bank / Deposit Account", DEFAULT_COA["bank_account"]),
            _field("coa", "clearing_account", "Clearing Account", DEFAULT_COA["clearing_account"]),
            _field("coa", "gross_sales_account", "Gross Sales Account", DEFAULT_COA["gross_sales_account"]),
            _field("coa", "fees_account", "Marketplace / Processing Fees Account", DEFAULT_COA["fees_account"]),
            _field("coa", "refunds_account", "Refunds & Allowances Account", DEFAULT_COA["refunds_account"]),
            _field("coa", "shipping_account", "Shipping Income Account", DEFAULT_COA["shipping_account"]),
            _field("coa", "tax_account", "Sales Tax Payable Account", DEFAULT_COA["tax_account"]),
            _field("coa", "adjustments_account", "Adjustments / Rounding Account", DEFAULT_COA["adjustments_account"]),
            _field("coa", "currency", "Currency Code", DEFAULT_COA["currency"]),
            _field("coa", "qbo_journal_prefix", "QuickBooks Journal # Prefix", DEFAULT_COA["qbo_journal_prefix"]),
            _field("coa", "xero_tax_rate", "Xero Tax Rate", DEFAULT_COA["xero_tax_rate"]),
        ]

        branding_fields = [
            _field("branding", "company_name", "Company / Business Name", DEFAULT_BRANDING["company_name"]),
            _field("branding", "company_email", "Billing Email", DEFAULT_BRANDING["company_email"]),
            _field("branding", "company_phone", "Phone", DEFAULT_BRANDING["company_phone"]),
            _field("branding", "tax_id", "Tax ID / EIN / VAT (optional)", DEFAULT_BRANDING["tax_id"], placeholder="e.g. 12-3456789"),
            _field("branding", "invoice_prefix", "Invoice Number Prefix", DEFAULT_BRANDING["invoice_prefix"]),
            _field("branding", "packing_slip_prefix", "Packing Slip Prefix", DEFAULT_BRANDING["packing_slip_prefix"]),
            _field("branding", "payment_terms", "Default Payment Terms", DEFAULT_BRANDING["payment_terms"]),
            _field("branding", "currency_symbol", "Currency Symbol", DEFAULT_BRANDING["currency_symbol"]),
            _field("branding", "accent_color", "Brand Accent Color", DEFAULT_BRANDING["accent_color"]),
            _field("branding", "company_address", "Business Address", DEFAULT_BRANDING["company_address"], multiline=True),
            _field("branding", "footer_note", "Invoice Footer Note", DEFAULT_BRANDING["footer_note"], multiline=True),
        ]

        return Layout(
            Div(
                Div(
                    H1("Accounting & Branding Settings", cls="text-3xl font-bold text-slate-900"),
                    P(
                        "Stored locally in your browser (localStorage) or exported as a portable JSON file — zero database, nothing stored on our servers.",
                        cls="text-slate-500 mt-2 max-w-2xl",
                    ),
                    cls="mb-8",
                ),
                Form(
                    Div(
                        H2("Chart of Accounts Mapping (QuickBooks & Xero)", cls="text-lg font-semibold text-slate-900"),
                        P("Used automatically when generating QuickBooks Online and Xero journal entries.", cls="text-sm text-slate-500 mt-1 mb-5"),
                        Div(*coa_fields, cls="grid grid-cols-1 md:grid-cols-2 gap-4"),
                        cls="bg-white border border-slate-200 rounded-xl p-6 shadow-sm",
                    ),
                    Div(
                        H2("Invoice & Packing Slip Branding (PDF Output)", cls="text-lg font-semibold text-slate-900"),
                        P("Applied to every ReportLab PDF invoice and packing slip.", cls="text-sm text-slate-500 mt-1 mb-5"),
                        Div(*branding_fields, cls="grid grid-cols-1 md:grid-cols-2 gap-4"),
                        cls="bg-white border border-slate-200 rounded-xl p-6 shadow-sm",
                    ),
                    Div(
                        PrimaryButton("Save to Browser", type="submit"),
                        SecondaryButton("Download JSON", type="button", id="settings-export-json"),
                        Label(
                            "Import JSON",
                            Input(type="file", accept=".json", id="settings-import-json", cls="sr-only"),
                            cls="inline-flex items-center justify-center gap-2 bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-sm font-semibold px-4 py-2.5 rounded-lg transition cursor-pointer",
                        ),
                        SecondaryButton("Reset Defaults", type="button", id="settings-reset-defaults"),
                        Span(id="settings-status-msg", cls="text-sm font-medium text-emerald-700 ml-auto"),
                        cls="flex flex-wrap items-center gap-3 bg-white border border-slate-200 rounded-xl p-5 shadow-sm",
                    ),
                    id="tabulaflow-settings-form",
                    data_default_settings=defaults_json,
                    cls="space-y-6",
                ),
                cls="max-w-4xl mx-auto",
            ),
            title="Settings",
            noindex=True,
        )
