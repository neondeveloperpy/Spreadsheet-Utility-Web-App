from fasthtml.common import *


def ToolPage(title, description, *content, icon="🛠️", category=None):
    breadcrumb = Div(
        A("Tools", href="/tools", cls="text-slate-400 hover:text-slate-600"),
        Span("/", cls="text-slate-300"),
        Span(category or title, cls="text-slate-500"),
        cls="flex items-center gap-2 text-sm mb-4",
    )

    return Div(
        breadcrumb,
        Div(
            Span(icon, cls="text-3xl"),
            Div(
                H1(title, cls="text-3xl font-extrabold text-night"),
                P(description, cls="text-slate-600 mt-1"),
            ),
            cls="flex items-start gap-4 mb-8",
        ),
        *content,
        cls="max-w-4xl mx-auto",
    )
