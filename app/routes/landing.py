"""
Dedicated SEO-friendly landing pages per marketplace, bank, and invoice workflow.

Each landing page includes a realistic sample file, a "Download Sample" link,
and a one-click "Try with Sample" button that loads the sample directly into
the live parse -> normalize -> reconcile -> export workspace.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass

from fasthtml.common import *
from starlette.responses import RedirectResponse, Response

from app.components.layout.layout import Layout
from app.components.seo_sections import seo_faqs, seo_section, seo_steps, seo_table
from app.components.shared.buttons import PrimaryButton, SecondaryButton
from app.components.shared.upload_box import UploadBox
from app.core.registry import registry
from app.core.security import secure_filename
from app.core.session_store import store
from app.core.toast import toast_response
from app.routes.landing_content import CONTENT
from app.routes.tools import build_workspace, load_context_for_record
from app.seo import breadcrumb_schema, faq_schema, howto_schema, software_schema
from app.samples import get_sample_file, get_sample_preview_text


@dataclass(frozen=True)
class LandingPageSpec:
    route_path: str
    sample_slug: str
    tool_slug: str
    preset_value: str
    category: str  # "Marketplace" | "Bank PDF" | "Billing"
    icon: str
    title: str
    subtitle: str
    highlights: tuple[str, ...]


LANDING_PAGES: list[LandingPageSpec] = [
    LandingPageSpec(
        route_path="/etsy-payout-to-quickbooks",
        sample_slug="etsy",
        tool_slug="marketplace-payout-converter",
        preset_value="etsy",
        category="Marketplace",
        icon="🧶",
        title="Etsy Payout CSV to QuickBooks & Xero",
        subtitle="Turn Etsy Payment Account and Sold Orders CSVs into balanced QBO & Xero journals with automatic fee, shipping, tax, and refund separation.",
        highlights=("Supports Etsy Payment Account & Sold Orders CSVs", "Auto-skips deposit transfer rows to prevent double counting", "Debits = Credits & Net = Bank Deposit verification"),
    ),
    LandingPageSpec(
        route_path="/amazon-payout-to-quickbooks",
        sample_slug="amazon",
        tool_slug="marketplace-payout-converter",
        preset_value="amazon",
        category="Marketplace",
        icon="📦",
        title="Amazon Settlement CSV to QuickBooks & Xero",
        subtitle="Convert Amazon Seller Central Date Range & Settlement flat files into clean, reconciled accounting journals.",
        highlights=("Separates Product Sales, FBA Fees, Selling Fees & Promos", "Handles Marketplace Facilitator Tax & Refunds cleanly", "Exports QBO Journal CSV, Xero Manual Journal, or Excel"),
    ),
    LandingPageSpec(
        route_path="/shopify-payout-to-quickbooks",
        sample_slug="shopify",
        tool_slug="marketplace-payout-converter",
        preset_value="shopify",
        category="Marketplace",
        icon="🛍️",
        title="Shopify Payout CSV to QuickBooks & Xero",
        subtitle="Convert Shopify Payments payout transaction & summary exports into ready-to-import QuickBooks Online and Xero journals.",
        highlights=("Supports Shopify Payout Transactions & Payout Summaries", "Tracks Charges, Refunds, Adjustments & Processing Fees", "Verifies payout totals match your bank deposit"),
    ),
    LandingPageSpec(
        route_path="/stripe-payout-to-quickbooks",
        sample_slug="stripe",
        tool_slug="marketplace-payout-converter",
        preset_value="stripe",
        category="Marketplace",
        icon="⚡",
        title="Stripe Payout CSV to QuickBooks & Xero",
        subtitle="Normalize Stripe Balance Transactions exports into reconciled QuickBooks Online and Xero journal entries.",
        highlights=("Parses Charges, Refunds, Fees & Adjustments", "Excludes internal payout transfer rows automatically", "Custom Chart-of-Accounts mapping via browser Settings"),
    ),
    LandingPageSpec(
        route_path="/tiktok-shop-payout-to-quickbooks",
        sample_slug="tiktok-shop",
        tool_slug="marketplace-payout-converter",
        preset_value="tiktok-shop",
        category="Marketplace",
        icon="🎵",
        title="TikTok Shop Settlement CSV to QuickBooks & Xero",
        subtitle="Convert TikTok Shop Seller Center settlement statements into balanced QuickBooks and Xero journals.",
        highlights=("Captures Gross Sales, Shipping, Tax, Commissions & Refunds", "Checks formula net against TikTok settlement amount", "Downloads QBO CSV, Xero CSV, or Excel workbook"),
    ),
    LandingPageSpec(
        route_path="/whatnot-payout-to-quickbooks",
        sample_slug="whatnot",
        tool_slug="marketplace-payout-converter",
        preset_value="whatnot",
        category="Marketplace",
        icon="🎙️",
        title="Whatnot Payout CSV to QuickBooks & Xero",
        subtitle="Turn Whatnot livestream seller ledgers into clean, balanced accounting entries in seconds.",
        highlights=("Combines Commission & Processing Fees cleanly", "Breaks out Shipping, Sales Tax & Cancellations", "Pre-download reconciliation check before export"),
    ),
    LandingPageSpec(
        route_path="/faire-payout-to-quickbooks",
        sample_slug="faire",
        tool_slug="marketplace-payout-converter",
        preset_value="faire",
        category="Marketplace",
        icon="🏪",
        title="Faire Payout CSV to QuickBooks & Xero",
        subtitle="Convert Faire wholesale payout exports into QuickBooks Online & Xero journals with commission tracking.",
        highlights=("Separates Wholesale Order Total, Faire Commission & Payout Fees", "Tracks Shipping & Returns accurately", "Instant Debits = Credits verification"),
    ),
    LandingPageSpec(
        route_path="/gumroad-payout-to-quickbooks",
        sample_slug="gumroad",
        tool_slug="marketplace-payout-converter",
        preset_value="gumroad",
        category="Marketplace",
        icon="💡",
        title="Gumroad Payout CSV to QuickBooks & Xero",
        subtitle="Turn Gumroad creator sales CSVs into reconciled QuickBooks & Xero journals with VAT, Gumroad fees, and affiliate splits.",
        highlights=("Handles Gumroad Fees, Affiliate Fees & Sales Tax / VAT", "Converts Yes/No Refunded flags accurately", "Exports QBO, Xero, or multi-sheet Excel"),
    ),
    LandingPageSpec(
        route_path="/ebay-payout-to-quickbooks",
        sample_slug="ebay",
        tool_slug="marketplace-payout-converter",
        preset_value="ebay",
        category="Marketplace",
        icon="🛒",
        title="eBay Transaction Report to QuickBooks & Xero",
        subtitle="Turn eBay Seller Hub transaction reports into balanced journals with final value fees, shipping labels and refunds separated.",
        highlights=('Final value, ad and international fees combined', 'Shipping labels and refunds posted correctly', 'Payout rows skipped so nothing is counted twice'),
    ),
    LandingPageSpec(
        route_path="/walmart-marketplace-payout-to-quickbooks",
        sample_slug="walmart",
        tool_slug="marketplace-payout-converter",
        preset_value="walmart",
        category="Marketplace",
        icon="🏬",
        title="Walmart Marketplace Payout to QuickBooks & Xero",
        subtitle="Convert Walmart reconciliation reports, where every commission and fee has its own row, into one balanced entry per day.",
        highlights=('Commission, fulfillment and ad fees grouped', 'Marketplace facilitator tax rows left out', 'Refunds and returned commission handled'),
    ),
    LandingPageSpec(
        route_path="/poshmark-sales-to-quickbooks",
        sample_slug="poshmark",
        tool_slug="marketplace-payout-converter",
        preset_value="poshmark",
        category="Marketplace",
        icon="👗",
        title="Poshmark Sales Report to QuickBooks & Xero",
        subtitle="Turn Poshmark sales reports into clean accounting entries with the Posh fee and returns separated.",
        highlights=('Poshmark fee posted as an expense', 'Returned orders reversed cleanly', 'Prepaid shipping and tax kept out of your income'),
    ),
    LandingPageSpec(
        route_path="/depop-sales-to-quickbooks",
        sample_slug="depop",
        tool_slug="marketplace-payout-converter",
        preset_value="depop",
        category="Marketplace",
        icon="🛍️",
        title="Depop Sales to QuickBooks & Xero",
        subtitle="Convert Depop sales exports into journals with payment processing fees, shipping and refunds separated.",
        highlights=('Payment processing and Depop fees combined', 'Shipping charged vs label cost separated', 'Refunded orders reversed'),
    ),
    LandingPageSpec(
        route_path="/mercari-sales-to-quickbooks",
        sample_slug="mercari",
        tool_slug="marketplace-payout-converter",
        preset_value="mercari",
        category="Marketplace",
        icon="📦",
        title="Mercari Sales Report to QuickBooks & Xero",
        subtitle="Convert Mercari sales reports into journals with the selling fee, payment processing fee and label costs split out.",
        highlights=('Selling and processing fees combined', 'Seller-paid shipping labels counted as costs', 'Cancelled and refunded orders reversed'),
    ),
    LandingPageSpec(
        route_path="/chase-statement-pdf-to-csv",
        sample_slug="chase",
        tool_slug="bank-statement-converter",
        preset_value="chase",
        category="Bank PDF",
        icon="🏦",
        title="Chase Statement PDF to CSV & QuickBooks",
        subtitle="Extract Chase checking & business statement PDFs with pdfplumber, verify opening-to-closing balances, and export clean CSV or QBO.",
        highlights=("Reads Chase PDF tables & transaction lines via pdfplumber", "Verifies Beginning Balance + Net Cash Flow = Ending Balance", "Exports Clean CSV, Excel, QBO Journal, or Xero Journal"),
    ),
    LandingPageSpec(
        route_path="/bank-of-america-statement-pdf-to-csv",
        sample_slug="bank-of-america",
        tool_slug="bank-statement-converter",
        preset_value="bank-of-america",
        category="Bank PDF",
        icon="🏛️",
        title="Bank of America Statement PDF to CSV & QuickBooks",
        subtitle="Convert Bank of America statement PDFs and CSVs into clean transaction spreadsheets and accounting imports.",
        highlights=("Extracts deposits, withdrawals, fees & running balances", "Reconciles total deposits minus withdrawals", "No database — your file is deleted after you download"),
    ),
    LandingPageSpec(
        route_path="/mercury-statement-pdf-to-csv",
        sample_slug="mercury",
        tool_slug="bank-statement-converter",
        preset_value="mercury",
        category="Bank PDF",
        icon="🪙",
        title="Mercury Statement PDF to CSV & QuickBooks",
        subtitle="Parse Mercury startup checking PDFs and CSVs into verified spreadsheets, Excel workbooks, or QBO/Xero journals.",
        highlights=("Detects Mercury statement layout & UTC dates", "Classifies wire/bank fees automatically", "Cross-checks statement ending balance"),
    ),
    LandingPageSpec(
        route_path="/wells-fargo-statement-pdf-to-csv",
        sample_slug="wells-fargo",
        tool_slug="bank-statement-converter",
        preset_value="wells-fargo",
        category="Bank PDF",
        icon="🐎",
        title="Wells Fargo Statement PDF to CSV & QuickBooks",
        subtitle="Extract Wells Fargo business checking PDFs into structured CSV, Excel, and QuickBooks-ready files.",
        highlights=("Extracts dates, descriptions, amounts & balances", "Reconciles statement cash flow before download", "Supports both PDF and CSV exports"),
    ),
    LandingPageSpec(
        route_path="/csv-to-pdf-invoices",
        sample_slug="csv-to-invoice",
        tool_slug="csv-to-invoice",
        preset_value="",
        category="Billing",
        icon="🧾",
        title="Order & Timesheet CSV to PDF Invoices + Packing Slips",
        subtitle="Generate branded ReportLab PDF invoices (one per customer or per order) plus matching packing slips inside a single ZIP download.",
        highlights=("Auto-detects Order CSVs and Timesheet CSVs", "Groups one PDF per Order or per Customer", "Includes branded packing slips & arithmetic verification"),
    ),
    LandingPageSpec(
        route_path="/order-csv-to-sales-tax-by-state",
        sample_slug="sales-tax",
        tool_slug="sales-tax-summary",
        preset_value="",
        category="Sales Tax",
        icon="🧮",
        title="Order CSV to Sales Tax by State (Excel)",
        subtitle="Turn a Shopify, Etsy, WooCommerce or Square order export into per-state sales, shipping and tax-collected totals, with a tie-out check.",
        highlights=("One row per order, even with multi-item orders", "State names and 2-letter codes both recognised", "Tax by State, State-by-Month, Orders and Checks sheets"),
    ),
]

_BY_SAMPLE_SLUG = {spec.sample_slug: spec for spec in LANDING_PAGES}


def _landing_card(spec: LandingPageSpec):
    return A(
        Span(spec.icon, cls="text-3xl"),
        H3(spec.title, cls="text-base font-bold text-night mt-3"),
        P(spec.subtitle, cls="text-sm text-slate-600 mt-1 leading-relaxed"),
        Div("Open and try the sample", cls="mt-3 text-sm font-bold text-blue-700 underline decoration-2 underline-offset-4"),
        href=spec.route_path,
        cls="block-face block p-5",
    )


_SHORT_NAMES = {
    "etsy": "Etsy", "amazon": "Amazon", "shopify": "Shopify", "stripe": "Stripe",
    "tiktok-shop": "TikTok Shop", "whatnot": "Whatnot", "faire": "Faire", "gumroad": "Gumroad",
    "ebay": "eBay", "walmart": "Walmart", "poshmark": "Poshmark", "depop": "Depop", "mercari": "Mercari",
    "chase": "Chase", "bank-of-america": "Bank of America", "mercury": "Mercury",
    "wells-fargo": "Wells Fargo", "csv-to-invoice": "Invoice", "sales-tax": "Sales tax",
}


def _sample_headers(sample_slug: str) -> list[str]:
    """Column headers of the real sample CSV (empty for PDF samples)."""
    sample = get_sample_file(sample_slug)
    if not sample or sample[2] != ".csv":
        return []
    first = sample[0].decode("utf-8").splitlines()[0]
    return next(csv.reader(io.StringIO(first)), [])


def _steps_for(spec: LandingPageSpec) -> list[str]:
    name = _SHORT_NAMES.get(spec.sample_slug, spec.title)
    if spec.category == "Marketplace":
        return [
            f"Export your {name} payout or settlement report as a CSV for the period you are closing.",
            "Upload it above, or press Try with Sample to see the whole flow first.",
            "Check the normalized preview and the reconciliation panel: debits equal credits, and net matches the deposit.",
            "Choose QuickBooks Online journal, Xero manual journal or Excel, then press Reconcile & Export.",
            "Download the file and import it, picking YYYY-MM-DD as the date format. Your upload is deleted when you download.",
        ]
    if spec.category == "Bank PDF":
        return [
            f"Download your {name} statement as a text-based PDF (or CSV) from online banking.",
            "Upload it above, or press Try with Sample to see a worked example.",
            "Check the extracted transactions and the balance proof: opening balance plus activity equals closing balance.",
            "Choose CSV, Excel, QuickBooks journal or Xero journal, then press Reconcile & Export.",
            "Download the result. Your statement and the output are deleted from the server when you download.",
        ]
    if spec.category == "Sales Tax":
        return [
            "Export your orders as a CSV (Shopify: Orders, Export; other platforms have an equivalent order export).",
            "Upload it above, or press Try with Sample to see the result first.",
            "Check the tie-out panel: state totals must equal the tax column in your file.",
            "Press Build Sales Tax Summary and download the Excel workbook.",
            "Review any 'Unknown / missing state' orders in the Orders sheet. Your upload is deleted when you download.",
        ]
    return [
        "Export your orders or timesheet entries as a CSV.",
        "Upload it above, or press Try with Sample to see an example.",
        "Check the validation preview: invoice count and totals compared with your file.",
        "Choose one PDF per order or per customer, then press Generate PDF Invoices ZIP.",
        "Download the ZIP. Your upload and the PDFs are deleted from the server when you download.",
    ]


_section = seo_section
_table = seo_table


def _related_links(spec: LandingPageSpec):
    siblings = [s for s in LANDING_PAGES if s.category == spec.category and s.route_path != spec.route_path]
    others = [s for s in LANDING_PAGES if s.category != spec.category][:4]
    chips = [
        A(
            s.title,
            href=s.route_path,
            cls="block border border-slate-200 bg-white hover:border-blue-300 rounded-lg px-4 py-3 text-sm font-medium text-slate-800",
        )
        for s in [*siblings, *others]
    ]
    return Div(*chips, cls="grid grid-cols-1 sm:grid-cols-2 gap-3")


def _landing_body(spec: LandingPageSpec):
    """The unique, data-driven sections below the sample/upload area."""
    content = CONTENT[spec.sample_slug]
    parts = []

    headers = _sample_headers(spec.sample_slug)
    if headers:
        parts.append(
            _section(
                f"Columns the {_SHORT_NAMES.get(spec.sample_slug, '')} converter looks for".replace("  ", " "),
                P(
                    "These are the column headers in the sample file. Your export may include more columns; "
                    "extra ones are ignored and matching is not case-sensitive.",
                    cls="text-sm text-slate-500 mb-3",
                ),
                Div(
                    *[Span(h, cls="inline-block bg-slate-100 text-slate-700 text-xs font-mono px-2.5 py-1 rounded") for h in headers],
                    cls="flex flex-wrap gap-2",
                ),
            )
        )

    mapping_title = {
        "Marketplace": "How each column is turned into journal lines",
        "Bank PDF": "What is read from the statement",
        "Billing": "How your columns become the invoice",
        "Sales Tax": "How your columns are used",
    }[spec.category]
    third = {
        "Marketplace": "Journal line (default account)",
        "Bank PDF": "Output",
        "Billing": "Where it appears",
        "Sales Tax": "Where it goes",
    }[spec.category]
    parts.append(
        _section(
            mapping_title,
            P(_JOURNAL_LINE_NOTE, cls="text-sm text-slate-500 mb-3") if spec.category == "Marketplace" else None,
            _table(["Column in your file", "How it is treated", third], content["mapping"]),
        )
    )

    parts.append(
        _section(
            "How to use it",
            Ol(
                *[Li(step, cls="pl-1") for step in _steps_for(spec)],
                cls="list-decimal list-inside space-y-2 text-sm text-slate-700 leading-relaxed",
            ),
        )
    )

    parts.append(
        _section(
            "Common problems and fixes",
            _table(["Problem", "What to do"], content["errors"]),
        )
    )

    parts.append(
        _section(
            "Frequently asked questions",
            Div(
                *[
                    Details(
                        Summary(q, cls="cursor-pointer font-semibold text-slate-900 text-sm"),
                        P(a, cls="mt-2 text-sm text-slate-600 leading-relaxed"),
                        cls="bg-white border border-slate-200 rounded-xl px-5 py-4",
                    )
                    for q, a in content["faqs"]
                ],
                cls="space-y-3",
            ),
        )
    )

    parts.append(
        _section(
            "More converters",
            _related_links(spec),
            Div(
                A("See all templates →", href="/templates", cls="text-sm font-semibold text-blue-600"),
                A("Browse the free toolkit →", href="/tools", cls="text-sm font-semibold text-blue-600"),
                cls="flex flex-wrap gap-6 mt-4",
            ),
        )
    )
    return [p for p in parts]


_JOURNAL_LINE_NOTE = (
    "Each day becomes one balanced journal entry: the net deposit is debited to your bank account, and fees, "
    "refunds, sales, shipping and tax post to the accounts you choose in Settings."
)


def register_routes(rt):

    @rt("/templates", methods=["GET"])
    def templates_directory():
        grouped: dict[str, list[LandingPageSpec]] = {}
        for spec in LANDING_PAGES:
            grouped.setdefault(spec.category, []).append(spec)

        sections = []
        for cat, specs in grouped.items():
            sections.append(
                Div(
                    H2(cat, cls="text-2xl font-bold text-slate-900 mb-4"),
                    Div(*[_landing_card(s) for s in specs], cls="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5"),
                    cls="py-6",
                )
            )

        return Layout(
            Div(
                H1("Marketplace, Bank & Invoice Converters", cls="text-3xl font-bold text-slate-900"),
                P("Pick your platform or bank to download a sample file and test the reconciled converter in one click.", cls="text-slate-500 mt-2"),
                cls="mb-4",
            ),
            *sections,
            title="Payout, Bank PDF, Invoice & Sales Tax Converters",
            description=(
                f"{len(LANDING_PAGES)} converters with sample files: Etsy, eBay, Shopify, Amazon, Walmart, Poshmark, Depop, Mercari, TikTok Shop, Whatnot, "
                "Faire and Gumroad payouts, Chase, Bank of America, Mercury and Wells Fargo statements, invoices and sales tax by state."
            ),
            path="/templates",
            schema=[breadcrumb_schema([("Home", "/"), ("Templates", "/templates")])],
        )

    @rt("/samples/{sample_slug}", methods=["GET"])
    def download_sample(sample_slug: str):
        sample = get_sample_file(sample_slug)
        if sample is None:
            return Response("Sample not found", status_code=404)
        data, filename, ext = sample
        media = "application/pdf" if ext == ".pdf" else "text/csv; charset=utf-8"
        return Response(
            content=data,
            media_type=media,
            headers={"Content-Disposition": f'attachment; filename="{secure_filename(filename)}"'},
        )

    @rt("/try-sample/{sample_slug}", methods=["POST"])
    async def try_sample(sample_slug: str, request):
        spec = _BY_SAMPLE_SLUG.get(sample_slug)
        sample = get_sample_file(sample_slug)
        if spec is None or sample is None:
            return Response("Sample not found", status_code=404)

        tool = registry.get(spec.tool_slug)
        if tool is None:
            return Response("Tool not found", status_code=404)

        data, filename, ext = sample
        record = store.create(data, filename, ext)

        form_hint = {}
        if spec.preset_value:
            if tool.slug == "marketplace-payout-converter":
                form_hint["marketplace"] = spec.preset_value
            elif tool.slug == "bank-statement-converter":
                form_hint["bank"] = spec.preset_value

        if request.headers.get("HX-Request"):
            ctx = load_context_for_record(tool, record, form_hint)
            workspace = build_workspace(
                tool,
                ctx,
                preview_title="Normalized Standard Schema Preview",
            )
            return toast_response(workspace, f"Loaded sample: {filename}", "success")

        preset_q = f"&preset={spec.preset_value}" if spec.preset_value else ""
        return RedirectResponse(f"/tool/{tool.slug}?token={record.token}{preset_q}", status_code=303)

    def _make_landing_handler(spec: LandingPageSpec):
        def page():
            tool = registry.get(spec.tool_slug)
            preview_text = get_sample_preview_text(spec.sample_slug) or ""
            sample_meta = get_sample_file(spec.sample_slug)
            sample_filename = sample_meta[1] if sample_meta else "sample"

            highlights = Ul(
                *[
                    Li(Span("✓", cls="text-emerald-600 font-bold mr-2"), item, cls="text-sm text-slate-700")
                    for item in spec.highlights
                ],
                cls="space-y-1.5 mt-4",
            )

            sample_card = Div(
                Div(
                    Div(
                        H2("Sample Input File", cls="text-lg font-semibold text-slate-900"),
                        P(f"Preview of {sample_filename} — test the full parse → normalize → reconcile → export pipeline immediately.", cls="text-sm text-slate-500 mt-0.5"),
                    ),
                    Div(
                        Form(
                            PrimaryButton("⚡ Try with Sample", type="submit"),
                            method="post",
                            action=f"/try-sample/{spec.sample_slug}",
                            hx_post=f"/try-sample/{spec.sample_slug}",
                            hx_target="#tool-workspace",
                            hx_swap="innerHTML",
                        ),
                        A(
                            "⬇ Download Sample",
                            href=f"/samples/{spec.sample_slug}",
                            cls="inline-flex items-center justify-center bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-sm font-semibold px-4 py-2.5 rounded-lg transition",
                        ),
                        cls="flex flex-wrap items-center gap-3",
                    ),
                    cls="flex flex-col md:flex-row md:items-center md:justify-between gap-4",
                ),
                Pre(
                    preview_text,
                    cls="mt-4 bg-slate-900 text-slate-100 text-xs rounded-lg p-4 overflow-x-auto leading-relaxed",
                ),
                cls="bg-white border border-slate-200 rounded-xl p-6 shadow-sm",
            )

            upload_box = UploadBox(
                accept=tool.accept if tool else ".csv,.xlsx,.pdf",
                action=f"/tool/{spec.tool_slug}",
                target="#tool-workspace",
            )

            content = CONTENT[spec.sample_slug]
            faqs = content["faqs"]
            return Layout(
                Div(
                    Div(
                        A("Home", href="/", cls="text-slate-400 hover:text-slate-600"),
                        Span("/", cls="text-slate-300"),
                        A("Templates", href="/templates", cls="text-slate-400 hover:text-slate-600"),
                        Span("/", cls="text-slate-300"),
                        Span(spec.category, cls="text-slate-500"),
                        cls="flex items-center gap-2 text-sm mb-4",
                    ),
                    Div(
                        Span(spec.icon, cls="text-4xl"),
                        Div(
                            H1(spec.title, cls="text-3xl font-extrabold text-slate-900"),
                            P(content["answer"], cls="text-slate-700 mt-3 max-w-3xl leading-relaxed"),
                            highlights,
                        ),
                        cls="flex items-start gap-4 mb-8",
                    ),
                    Div(
                        sample_card,
                        Div(
                            upload_box,
                            id="tool-workspace",
                        ),
                        cls="space-y-6",
                    ),
                    *_landing_body(spec),
                    cls="max-w-5xl mx-auto",
                ),
                title=spec.title,
                description=content["meta"],
                path=spec.route_path,
                schema=[
                    software_schema(spec.title, content["meta"], spec.route_path),
                    breadcrumb_schema([
                        ("Home", "/"),
                        ("Templates", "/templates"),
                        (spec.title, spec.route_path),
                    ]),
                    howto_schema(spec.title, _steps_for(spec)),
                    faq_schema(faqs),
                ],
            )

        return page

    for spec in LANDING_PAGES:
        rt(spec.route_path, methods=["GET"], name=f"landing_{spec.sample_slug.replace('-', '_')}")(_make_landing_handler(spec))
