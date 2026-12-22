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
                    Li("Your uploaded file and every file generated from it are deleted from the server as soon as you download a result."),
                    Li(f"If you upload a file but never download a result, it is deleted automatically after {_MINUTES} minutes."),
                    Li("While a file exists it is stored temporarily on the server's disk under a random name so it can be processed; it is never copied elsewhere."),
                    Li("Chart-of-accounts and invoice branding settings stay in your own browser (or a JSON file you download). They are not stored on the server."),
                    Li("There are no user accounts, and no file content is logged."),
                    Li("Each uploaded/generated file is tracked by a random, single-use token -- never a predictable or user-supplied path."),
                    Li("A lightweight rate limit tracks request counts per IP in memory only, to reduce abuse; it is not persisted."),
                    Li("No data is shared with or sold to third parties."),
                    cls="mt-4 space-y-2 text-slate-600 list-disc list-inside leading-relaxed",
                ),
                cls="max-w-2xl",
            ),
            title="Privacy",
            description="How TabulaFlow handles your files: no accounts, no file contents logged, and uploads plus results deleted as soon as you download.",
            path="/privacy",
        )
