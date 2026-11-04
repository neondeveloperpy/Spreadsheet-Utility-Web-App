from fasthtml.common import *

from app import config
from app.components.layout.navbar import Navbar
from app.components.layout.footer import SiteFooter
from app.components.shared.toasts import ToastRoot

# Site-wide <head> assets (Tailwind, Chart.js, our tiny CSS/JS files) are
# registered once via `hdrs=` in `main.py`'s `fast_app(...)` call, so every
# page gets them without repeating tags here.


def Layout(*content, title=None):
    page_title = f"{title} · {config.APP_NAME}" if title else config.APP_NAME

    return Titled(
        page_title,
        Navbar(),
        Main(*content, cls="max-w-6xl mx-auto px-6 py-10 min-h-[60vh]"),
        SiteFooter(),
        ToastRoot(),
    )
