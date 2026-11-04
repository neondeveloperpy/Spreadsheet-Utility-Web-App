from fasthtml.common import *

from app import config


def Navbar():
    return Nav(
        Div(
            A(
                Span("📊", cls="text-xl"),
                Span(config.APP_NAME, cls="text-lg font-bold tracking-tight text-slate-900"),
                href="/",
                cls="flex items-center gap-2",
            ),
            Div(
                A("Tools", href="/tools", cls="nav-link"),
                A("About", href="/about", cls="nav-link"),
                A("Contact", href="/contact", cls="nav-link"),
                A("Privacy", href="/privacy", cls="nav-link"),
                A(
                    "GitHub",
                    href="https://github.com/neondeveloperpy/Spreadsheet-Utility-Web-App",
                    target="_blank",
                    rel="noopener noreferrer",
                    cls="nav-link",
                ),
                cls="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600",
            ),
            cls="max-w-6xl mx-auto flex items-center justify-between px-6 py-4",
        ),
        cls="border-b border-slate-200 bg-white/80 backdrop-blur sticky top-0 z-40",
    )
