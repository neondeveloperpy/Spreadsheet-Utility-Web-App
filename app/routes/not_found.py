from fasthtml.common import *

from app.components.layout.layout import Layout


def not_found_handler(request, exc):
    return Layout(
        Div(
            H1("404", cls="text-5xl font-extrabold text-slate-900"),
            P("That page doesn't exist.", cls="text-slate-500 mt-2"),
            A("← Back to home", href="/", cls="inline-block mt-6 text-blue-600 font-semibold"),
            cls="text-center py-20",
        ),
        title="Not Found",
    )
