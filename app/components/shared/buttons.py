from fasthtml.common import *


def PrimaryButton(text, type="submit", cls="", **attrs):
    return Button(
        Span(text, cls="btn-label"),
        Span("Working…", cls="btn-loading htmx-indicator items-center gap-2"),
        type=type,
        cls=(
            "inline-flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 "
            "disabled:opacity-60 text-white text-sm font-semibold px-4 py-2.5 rounded-lg "
            f"transition shadow-sm {cls}"
        ),
        **attrs,
    )


def SecondaryButton(text, type="button", cls="", **attrs):
    return Button(
        text,
        type=type,
        cls=(
            "inline-flex items-center justify-center gap-2 bg-white hover:bg-slate-50 "
            "border border-slate-300 text-slate-700 text-sm font-semibold px-4 py-2.5 "
            f"rounded-lg transition {cls}"
        ),
        **attrs,
    )


def DangerButton(text, type="submit", cls="", **attrs):
    return Button(
        text,
        type=type,
        cls=(
            "inline-flex items-center justify-center gap-2 bg-red-50 hover:bg-red-100 "
            f"text-red-700 text-sm font-semibold px-4 py-2.5 rounded-lg transition {cls}"
        ),
        **attrs,
    )


def LinkButton(text, href, cls="", **attrs):
    return A(
        text,
        href=href,
        cls=(
            "inline-flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 "
            f"text-white text-sm font-semibold px-4 py-2.5 rounded-lg transition shadow-sm {cls}"
        ),
        **attrs,
    )
