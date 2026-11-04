from fasthtml.common import *

from app import config
from app.components.layout.layout import Layout

_MINUTES = config.SESSION_TTL_SECONDS // 60


def register_routes(rt):

    @rt("/privacy", methods=["GET"])
    def privacy():
        return Layout(
            Div(
                H1("Privacy", cls="text-3xl font-bold text-slate-900"),
                Ul(
                    Li(f"Uploaded files and generated results are kept for up to {_MINUTES} minutes, then automatically deleted."),
                    Li("There are no user accounts, and no file content is logged."),
                    Li("Each uploaded/generated file is tracked by a random, single-use token -- never a predictable or user-supplied path."),
                    Li("A lightweight rate limit tracks request counts per IP in memory only, to reduce abuse; it is not persisted."),
                    Li("No data is shared with or sold to third parties."),
                    cls="mt-4 space-y-2 text-slate-600 list-disc list-inside leading-relaxed",
                ),
                cls="max-w-2xl",
            ),
            title="Privacy",
        )
