from fasthtml.common import *

from app.components.layout.layout import Layout
from app.components.shared.buttons import LinkButton


def not_found_handler(request, exc):
    return Layout(
        Div(
            H1("That page isn't in the ledger.", cls="text-4xl md:text-5xl font-extrabold text-night"),
            P("We checked every column. The link may be old, or the page may have moved.", cls="text-slate-600 mt-3"),
            Div(
                LinkButton("Back to home", "/", variant="primary"),
                LinkButton("Browse converters", "/templates", variant="secondary"),
                cls="mt-8 flex flex-wrap justify-center gap-4",
            ),
            cls="text-center py-20",
        ),
        title="Not Found",
        noindex=True,
    )
