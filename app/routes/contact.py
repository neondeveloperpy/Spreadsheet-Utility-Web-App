from fasthtml.common import *

from app.components.layout.layout import Layout


def register_routes(rt):

    @rt("/contact", methods=["GET"])
    def contact():
        return Layout(
            Div(
                H1("Contact", cls="text-3xl font-bold text-slate-900"),
                P(
                    "Found a bug, hit a confusing error message, or have a tool "
                    "you'd like to see added? Open an issue on GitHub -- that's the "
                    "fastest way to reach the maintainer.",
                    cls="text-slate-600 mt-4 leading-relaxed",
                ),
                A(
                    "Open an issue on GitHub →",
                    href="https://github.com/neondeveloperpy/Spreadsheet-Utility-Web-App/issues",
                    target="_blank",
                    rel="noopener noreferrer",
                    cls="inline-block mt-6 text-blue-600 font-semibold",
                ),
                cls="max-w-2xl",
            ),
            title="Contact",
            description="Report a bug, a failing export or a marketplace format you would like TabulaFlow to support.",
            path="/contact",
        )
