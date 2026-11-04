from fasthtml.common import *


def _alert(message, icon, cls):
    return Div(
        Span(icon, cls="text-lg leading-none"),
        Span(message, cls="text-sm font-medium"),
        cls=f"flex items-start gap-3 rounded-lg p-4 {cls}",
    )


def SuccessAlert(message):
    return _alert(message, "✅", "bg-emerald-50 text-emerald-800")


def ErrorAlert(message):
    return _alert(message, "⚠️", "bg-red-50 text-red-700")


def InfoAlert(message):
    return _alert(message, "ℹ️", "bg-blue-50 text-blue-700")
