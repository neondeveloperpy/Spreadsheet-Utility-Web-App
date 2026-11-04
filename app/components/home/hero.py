from fasthtml.common import *

from app.components.shared.buttons import LinkButton


def Hero():
    return Div(
        Div(
            Span("No login required · Files auto-deleted", cls="badge-pill"),
            H1(
                "Clean, transform & understand your spreadsheets — instantly.",
                cls="text-4xl md:text-6xl font-extrabold tracking-tight text-slate-900 mt-6 max-w-3xl",
            ),
            P(
                "TabulaFlow is a fast, browser-based toolkit for CSV, Excel, TSV, and "
                "JSON files: clean messy data, transform columns, get instant "
                "statistics, and build charts — no spreadsheet software required.",
                cls="mt-4 text-lg text-slate-500 max-w-2xl",
            ),
            Div(
                LinkButton("Browse all tools", "/tools", cls="px-6 py-3 text-base"),
                A(
                    "How it works",
                    href="#why-tabulaflow",
                    cls="inline-flex items-center px-6 py-3 text-base font-semibold text-slate-700 hover:text-slate-900",
                ),
                cls="mt-8 flex flex-wrap items-center gap-4",
            ),
            cls="flex flex-col items-start",
        ),
        cls="py-16 md:py-24",
    )
