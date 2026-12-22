from fasthtml.common import *

from app import config
from app.components.layout.layout import Layout
from app.core.registry import registry


def register_routes(rt):

    @rt("/about", methods=["GET"])
    def about():
        return Layout(
            Div(
                H1("About TabulaFlow", cls="text-3xl font-bold text-slate-900"),
                P(
                    f"{config.APP_NAME} is a small, focused toolkit for the spreadsheet "
                    "chores that don't need a full desktop app: converting formats, "
                    "cleaning messy data, and getting a quick read on what's in a file.",
                    cls="text-slate-600 mt-4 leading-relaxed",
                ),
                P(
                    f"It currently ships {len(registry.all())} tools across "
                    f"{len(registry.categories())} categories, all running server-side "
                    "with htmx handling the in-place updates -- no page reloads, no "
                    "client-side spreadsheet library, and no data leaving the request "
                    "that processes it.",
                    cls="text-slate-600 mt-4 leading-relaxed",
                ),
                P(
                    "Uploaded files and generated results are deleted from the server "
                    "as soon as you download them (and automatically after a short "
                    "time if you never do) -- there are no accounts and nothing is retained.",
                    cls="text-slate-600 mt-4 leading-relaxed",
                ),
                cls="max-w-2xl",
            ),
            title="About",
            description="About TabulaFlow: a small toolkit for turning payout CSVs, bank PDFs and order exports into accounting files.",
            path="/about",
        )
