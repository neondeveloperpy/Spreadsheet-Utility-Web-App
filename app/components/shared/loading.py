from fasthtml.common import *


def Loading(message="Processing…"):
    return Div(
        Div(cls="spinner"),
        P(message, cls="text-sm text-slate-500 mt-3"),
        cls="flex flex-col items-center justify-center py-10",
    )
