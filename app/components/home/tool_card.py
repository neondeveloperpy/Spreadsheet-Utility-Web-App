from fasthtml.common import *


def ToolCard(title, description, href, icon="📄", category=None):
    return A(
        Div(
            Span(icon, cls="text-3xl"),
            Span(
                category,
                cls="text-xs font-bold text-blue-800 bg-marker border-2 border-night px-2 py-0.5 rounded-full",
            )
            if category
            else None,
            cls="flex items-center justify-between",
        ),
        H3(title, cls="text-lg font-bold text-night mt-4"),
        P(description, cls="text-sm text-slate-600 mt-1 leading-relaxed"),
        Div("Open tool", cls="mt-4 text-sm font-bold text-blue-700 underline decoration-2 underline-offset-4"),
        href=href,
        cls="block-face group block p-6",
    )
