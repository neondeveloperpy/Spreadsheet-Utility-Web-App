from fasthtml.common import *


def ToolControls(*content, cls=""):
    return Div(
        Div(*content, cls="w-full space-y-4"),
        cls=f"bg-white border border-slate-200 rounded-xl px-5 py-4 shadow-sm {cls}",
    )
