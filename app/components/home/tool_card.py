from fasthtml.common import *


def ToolCard(title, description, href, icon="📄", category=None):
    return A(
        Div(
            Span(icon, cls="text-2xl"),
            Span(category, cls="text-[11px] font-semibold uppercase tracking-wide text-blue-600 bg-blue-50 px-2 py-1 rounded-full")
            if category else None,
            cls="flex items-center justify-between",
        ),
        H3(title, cls="text-lg font-semibold text-slate-900 mt-4"),
        P(description, cls="text-sm text-slate-500 mt-1 leading-relaxed"),
        Div(
            "Open tool",
            Span("→", cls="ml-1 transition group-hover:translate-x-0.5"),
            cls="mt-4 inline-flex items-center text-sm font-semibold text-blue-600",
        ),
        href=href,
        cls=(
            "group block border border-slate-200 rounded-xl p-6 bg-white "
            "hover:border-blue-300 hover:shadow-md transition"
        ),
    )
