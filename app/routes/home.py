from fasthtml.common import *

from app import config
from app.components.home.hero import Hero
from app.components.home.tool_card import ToolCard
from app.components.home.tool_grid import ToolGrid
from app.components.layout.layout import Layout
from app.components.layout.section import Section
from app.core.registry import registry
from app.routes.landing import LANDING_PAGES
from app.seo import software_schema, website_schema

_FEATURE_HIGHLIGHTS = [
    ("🧹", "Tidy a messy file", "Remove duplicates, blank rows and columns, and stray spaces in one click."),
    ("🔁", "Switch formats", "Move between CSV, Excel, TSV and JSON without opening a spreadsheet app."),
    ("📊", "See what is inside", "Every upload gets a quick summary of types, gaps and basic stats."),
    ("📈", "Chart it", "Turn any column into a bar, line, pie, scatter or histogram chart."),
    ("🔒", "Gone when you download", "Your upload and every file made from it are deleted from the server the moment you download."),
    ("🌐", "Nothing to install", "It works in your browser, on any computer. No account, no app."),
]

_STEPS = [
    ("Upload the report", "Drop in the CSV or PDF you downloaded from your marketplace, bank or shop."),
    ("Check the sums", "We split every payout into sales, fees, refunds and tax, then prove that debits equal credits."),
    ("Download it, then it is gone", "Take the QuickBooks, Xero or Excel file. Your upload is deleted the moment you do."),
]


def _step(n, title, body):
    return Div(
        Span(str(n), cls="step-num"),
        Div(H3(title, cls="font-bold text-night text-lg"), P(body, cls="text-sm text-slate-600 mt-1 leading-relaxed")),
        cls="flex items-start gap-4",
    )


def _feature_card(icon, title, body):
    return Div(
        Span(icon, cls="text-2xl"),
        H3(title, cls="font-bold text-night mt-3"),
        P(body, cls="text-sm text-slate-500 mt-1"),
        cls="border-2 border-slate-300 rounded-xl p-6 bg-white",
    )


def _converter_groups():
    from app.routes.landing import _SHORT_NAMES

    groups = {"Marketplaces": [], "Bank statements": [], "Invoices and tax": []}
    for spec in LANDING_PAGES:
        if spec.category == "Marketplace":
            groups["Marketplaces"].append((spec.icon, _SHORT_NAMES[spec.sample_slug], spec.route_path))
        elif spec.category == "Bank PDF":
            groups["Bank statements"].append((spec.icon, _SHORT_NAMES[spec.sample_slug], spec.route_path))
        elif spec.category == "Billing":
            groups["Invoices and tax"].append((spec.icon, "Invoices & packing slips", spec.route_path))
        else:
            groups["Invoices and tax"].append((spec.icon, "Sales tax by state", spec.route_path))
    return list(groups.items())


def _tile_group(name, tiles):
    return Div(
        H3(name, cls="text-sm font-bold text-blue-700 mb-3"),
        Div(
            *[
                A(
                    Span(icon, cls="text-xl"),
                    Span(label, cls="font-bold text-night"),
                    href=href,
                    cls="flex items-center gap-3 bg-white border-2 border-slate-300 hover:border-ink hover:bg-blue-50 rounded-xl px-4 py-3 text-sm",
                )
                for icon, label, href in tiles
            ],
            cls="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3",
        ),
        cls="mb-8",
    )


def register_routes(rt):

    @rt("/", methods=["GET"])
    def home():
        popular_slugs = [
            "marketplace-payout-converter", "csv-to-invoice", "bank-statement-converter",
            "sales-tax-summary", "remove-duplicates", "csv-to-excel",
        ]
        popular = [registry.get(slug) for slug in popular_slugs]
        cards = [
            ToolCard(t.title, t.description, t.href, icon=t.icon, category=t.category)
            for t in popular if t is not None
        ]

        landing_links = [(f"{spec.icon} {spec.title}", spec.route_path) for spec in LANDING_PAGES]

        from app.routes.landing import _SHORT_NAMES

        chips = [(_SHORT_NAMES[s.sample_slug], s.route_path) for s in LANDING_PAGES if s.category == "Marketplace"]

        return Layout(
            Section(
                H2("How it works", cls="text-3xl font-extrabold text-night mb-8"),
                Div(*[_step(i, t, b) for i, (t, b) in enumerate(_STEPS, start=1)], cls="grid grid-cols-1 md:grid-cols-3 gap-8"),
            ),
            Section(
                Div(
                    H2("Start here", cls="text-3xl font-extrabold text-night"),
                    A("See all free tools", href="/tools", cls="text-sm font-bold text-blue-700 underline decoration-2 underline-offset-4"),
                    cls="flex items-end justify-between mb-8",
                ),
                ToolGrid(*cards),
            ),
            Section(
                Div(
                    H2("A converter for your marketplace", cls="text-3xl font-extrabold text-night"),
                    A(f"All {len(LANDING_PAGES)} converters", href="/templates", cls="text-sm font-bold text-blue-700 underline decoration-2 underline-offset-4"),
                    cls="flex items-end justify-between mb-2",
                ),
                P("Each one comes with a sample file, so you can see the result before you upload your own.", cls="text-slate-600 mb-8"),
                *[_tile_group(name, tiles) for name, tiles in _converter_groups()],
            ),
            Section(
                H2("What you get", cls="text-3xl font-extrabold text-night mb-8"),
                Div(
                    *[_feature_card(icon, title, body) for icon, title, body in _FEATURE_HIGHLIGHTS],
                    cls="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6",
                ),
                id="why-tabulaflow",
            ),
            hero=Hero(chips),
            title="Payout CSV, Bank PDF & Order CSV Converters for QuickBooks and Xero",
            description=(
                "Convert Etsy, eBay, Shopify, Amazon, Walmart, Poshmark, Depop, Mercari, TikTok Shop, Whatnot, Faire and "
                "Gumroad payouts and bank statement PDFs into QuickBooks and Xero files. Reconciliation check before download; "
                "files are deleted after you download them."
            ),
            path="/",
            schema=[
                website_schema(),
                software_schema(
                    config.APP_NAME,
                    "Marketplace payout, bank statement and order CSV converters for QuickBooks and Xero.",
                    "/",
                ),
            ],
        )
