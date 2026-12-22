from fasthtml.common import *

from app import config

_LINKS = [
    ("Converters", "/templates"),
    ("Free tools", "/tools"),
    ("Settings", "/settings"),
    ("About", "/about"),
    ("Contact", "/contact"),
    ("Privacy", "/privacy"),
]


def SiteFooter():
    return Footer(
        Div(
            Div(
                Img(src="/static/img/logo.svg", alt="", width="30", height="30", cls="block"),
                Div(
                    P(config.APP_NAME, cls="font-extrabold text-white leading-tight"),
                    P("Deleted when you download. No accounts.", cls="text-sm"),
                ),
                cls="flex items-center gap-3",
            ),
            Nav(*[A(label, href=href) for label, href in _LINKS], cls="flex flex-wrap gap-x-6 gap-y-2", aria_label="Footer"),
            cls="max-w-6xl mx-auto px-6 py-7 flex flex-col md:flex-row md:items-center md:justify-between gap-5",
        ),
        cls="site-footer mt-20",
    )
