from fasthtml.common import *

from app import config


def _logo():
    return A(
        Img(src="/static/img/logo.svg", alt="", width="34", height="34", cls="block"),
        Span(config.APP_NAME, cls="text-xl font-extrabold tracking-tight text-night"),
        href="/",
        cls="flex items-center gap-2.5",
        aria_label=f"{config.APP_NAME} home",
    )


def _dropdown(label: str, links: list[tuple[str, str]], *, cols: bool = False, all_link: tuple[str, str] | None = None):
    items = [A(text, href=href) for text, href in links]
    return Div(
        Button(label, Span("▾", cls="ml-1 text-xs"), type="button", cls="nav-trigger", aria_haspopup="true"),
        Div(
            Div(
                Div(*items, cls="dd-cols" if cols else ""),
                A(all_link[0], href=all_link[1], cls="dd-all") if all_link else None,
                cls="dd-box",
            ),
            cls="dd-panel",
        ),
        cls="dd",
    )


def _nav_data():
    # Imported here because the landing module imports the layout.
    from app.core.registry import registry
    from app.routes.landing import LANDING_PAGES, _SHORT_NAMES

    marketplaces = [(_SHORT_NAMES[s.sample_slug], s.route_path) for s in LANDING_PAGES if s.category == "Marketplace"]
    banks = [(_SHORT_NAMES[s.sample_slug], s.route_path) for s in LANDING_PAGES if s.category == "Bank PDF"]
    free_tools = [(t.title, t.href) for t in registry.all() if not t.is_service_tool]
    return marketplaces, banks, free_tools


def Navbar():
    marketplaces, banks, free_tools = _nav_data()

    desktop = Div(
        _dropdown("Marketplaces", marketplaces, cols=True, all_link=("See all converters", "/templates")),
        _dropdown("Bank statements", banks),
        A("Invoices", href="/csv-to-pdf-invoices", cls="nav-link"),
        A("Sales tax", href="/order-csv-to-sales-tax-by-state", cls="nav-link"),
        _dropdown("Free tools", free_tools, cols=True, all_link=("See all free tools", "/tools")),
        A("Settings", href="/settings", cls="nav-link"),
        cls="hidden lg:flex items-center gap-7 text-[15px]",
    )

    def group(title, links):
        return Details(
            Summary(title, cls="cursor-pointer px-4 py-2.5 text-sm font-bold text-night"),
            Div(*[A(t, href=h, cls="block px-8 py-1.5 text-sm font-semibold text-slate-700 hover:bg-marker") for t, h in links], cls="pb-2"),
        )

    mobile = Details(
        Summary("Menu", cls="key key-secondary cursor-pointer select-none"),
        Div(
            group("Marketplaces", marketplaces),
            group("Bank statements", banks),
            A("Invoices", href="/csv-to-pdf-invoices", cls="block px-4 py-2.5 text-sm font-bold text-night"),
            A("Sales tax", href="/order-csv-to-sales-tax-by-state", cls="block px-4 py-2.5 text-sm font-bold text-night"),
            group("Free tools", free_tools),
            A("Settings", href="/settings", cls="block px-4 py-2.5 text-sm font-bold text-night"),
            cls="dd-box absolute right-0 mt-3 w-72 max-h-[75vh] overflow-y-auto z-50 !p-0",
        ),
        cls="mobile-menu lg:hidden relative",
    )

    return Nav(
        Div(_logo(), desktop, mobile, cls="max-w-6xl mx-auto flex items-center justify-between px-6 py-3.5"),
        cls="bg-white border-b-[3px] border-ink sticky top-0 z-40",
    )
