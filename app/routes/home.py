from fasthtml.common import *

from app import config
from app.components.home.hero import Hero
from app.components.home.tool_card import ToolCard
from app.components.home.tool_grid import ToolGrid
from app.components.layout.layout import Layout
from app.components.layout.section import Section
from app.core.registry import registry

_FEATURE_HIGHLIGHTS = [
    ("🧹", "Clean in one click", "Remove duplicates, blank rows/columns, and stray whitespace instantly."),
    ("🔁", "Convert formats", "Move between CSV, Excel, TSV, and JSON without leaving the browser."),
    ("📊", "Instant summaries", "Every upload gets an automatic breakdown of types, gaps, and stats."),
    ("📈", "Lightweight charts", "Turn any column into a bar, line, pie, scatter, or histogram chart."),
    ("🔒", "Nothing kept around", "Uploads and results are auto-deleted after a short time."),
    ("⚡", "No install needed", "Runs entirely server-side with instant, in-place updates via htmx."),
]


def _feature_card(icon, title, body):
    return Div(
        Span(icon, cls="text-2xl"),
        H3(title, cls="font-semibold text-slate-900 mt-3"),
        P(body, cls="text-sm text-slate-500 mt-1"),
        cls="border border-slate-200 rounded-xl p-6 bg-white",
    )


def register_routes(rt):

    @rt("/", methods=["GET"])
    def home():
        popular_slugs = [
            "remove-duplicates", "csv-to-excel", "filter-rows",
            "fill-missing-values", "visualize", "sort-rows",
        ]
        popular = [registry.get(slug) for slug in popular_slugs]
        cards = [
            ToolCard(t.title, t.description, t.href, icon=t.icon, category=t.category)
            for t in popular if t is not None
        ]

        return Layout(
            Hero(),
            Section(
                Div(
                    H2("Popular tools", cls="text-2xl font-bold text-slate-900"),
                    A("View all →", href="/tools", cls="text-sm font-semibold text-blue-600"),
                    cls="flex items-center justify-between mb-6",
                ),
                ToolGrid(*cards),
            ),
            Section(
                H2("Why TabulaFlow", cls="text-2xl font-bold text-slate-900 mb-6"),
                Div(
                    *[_feature_card(icon, title, body) for icon, title, body in _FEATURE_HIGHLIGHTS],
                    cls="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6",
                ),
                id="why-tabulaflow",
            ),
        )
