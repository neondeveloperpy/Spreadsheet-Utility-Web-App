import json

from fasthtml.common import *

from app import config
from app.components.layout.navbar import Navbar
from app.components.layout.footer import SiteFooter
from app.components.shared.toasts import ToastRoot

# Site-wide <head> assets (compiled Tailwind CSS, our small CSS/JS files) are
# registered once via `hdrs=` in `main.py`'s `fast_app(...)` call, so every
# page gets them without repeating tags here.


def absolute_url(path: str = "/") -> str:
    """Build a public absolute URL for `path` using the configured SITE_URL."""
    if not path.startswith("/"):
        path = "/" + path
    return f"{config.SITE_URL}{path}"


def JsonLd(data: dict | list):
    """A <script type="application/ld+json"> block (safe against </script>)."""
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return Script(NotStr(payload), type="application/ld+json")


def Layout(
    *content,
    title=None,
    description=None,
    path=None,
    noindex=False,
    schema=None,
    head=(),
    hero=None,
):
    """Standard page shell.

    title        short page title; the site name is appended automatically
    description  unique meta description (falls back to the site default)
    path         canonical path (no query string). Omit to skip canonical.
    noindex      tell search engines not to index the page
    schema       list of JSON-LD dicts to embed
    head         extra elements for <head> (e.g. page-specific scripts)
    hero         optional full-width block rendered between the header and the page body
    """
    noindex = noindex or config.NOINDEX
    page_title = f"{title} · {config.APP_NAME}" if title else config.APP_NAME
    desc = (description or config.DEFAULT_DESCRIPTION).strip()

    tags = [
        Title(page_title),
        Meta(name="description", content=desc),
        Meta(name="robots", content="noindex, follow" if noindex else "index, follow"),
        Meta(property="og:site_name", content=config.APP_NAME),
        Meta(property="og:type", content="website"),
        Meta(property="og:title", content=page_title),
        Meta(property="og:description", content=desc),
        Meta(property="og:image", content=absolute_url("/static/img/logo.png")),
        Meta(name="twitter:card", content="summary"),
        Meta(name="twitter:image", content=absolute_url("/static/img/logo.png")),
        Meta(name="twitter:title", content=page_title),
        Meta(name="twitter:description", content=desc),
    ]
    if path and not noindex:
        url = absolute_url(path)
        tags.append(Link(rel="canonical", href=url))
        tags.append(Meta(property="og:url", content=url))

    tags.extend(head)
    for block in schema or []:
        tags.append(JsonLd(block))

    return (
        *tags,
        Navbar(),
        *([hero] if hero is not None else []),
        Main(*content, cls="max-w-6xl mx-auto px-6 py-10 min-h-[60vh]"),
        SiteFooter(),
        ToastRoot(),
    )
