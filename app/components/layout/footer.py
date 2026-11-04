from fasthtml.common import *

from app import config


def SiteFooter():
    return Footer(
        Div(
            P(f"© 2026 {config.APP_NAME}", cls="font-medium text-slate-700"),
            P(config.APP_TAGLINE, cls="text-slate-500"),
            P(
                "Files are processed in memory and automatically deleted "
                "after a short time. Nothing is stored permanently.",
                cls="text-slate-400 text-xs mt-2 max-w-md mx-auto",
            ),
            cls="max-w-6xl mx-auto py-10 text-center text-sm space-y-1",
        ),
        cls="border-t border-slate-200 mt-24",
    )
