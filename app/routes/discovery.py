"""Search-engine discovery files: /sitemap.xml and /robots.txt."""
from __future__ import annotations

from xml.sax.saxutils import escape

from starlette.responses import PlainTextResponse, Response
from starlette.routing import Route

from app import config
from app.core.registry import registry
from app.routes.landing import LANDING_PAGES


def sitemap_paths() -> list[tuple[str, str, str]]:
    """Every indexable URL as (path, changefreq, priority)."""
    paths: list[tuple[str, str, str]] = [
        ("/", "weekly", "1.0"),
        ("/templates", "weekly", "0.9"),
        ("/tools", "weekly", "0.8"),
    ]
    paths += [(spec.route_path, "monthly", "0.9") for spec in LANDING_PAGES]
    paths += [(t.href, "monthly", "0.6") for t in registry.all()]
    paths += [
        ("/about", "yearly", "0.3"),
        ("/privacy", "yearly", "0.3"),
        ("/contact", "yearly", "0.3"),
    ]
    return paths


def build_sitemap() -> str:
    rows = "".join(
        f"<url><loc>{escape(config.SITE_URL + path)}</loc>"
        f"<changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        for path, freq, prio in sitemap_paths()
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{rows}</urlset>"
    )


def build_robots() -> str:
    if config.NOINDEX:
        return "User-agent: *\nDisallow: /\n"
    return "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            # Private, per-upload or non-content URLs.
            "Disallow: /download/",
            "Disallow: /try-sample/",
            "Disallow: /settings",
            "Disallow: /*?token=",
            "",
            f"Sitemap: {config.SITE_URL}/sitemap.xml",
            "",
        ]
    )


def register_routes(rt, app):
    """Register /sitemap.xml and /robots.txt.

    FastHTML mounts a catch-all static-file route for common extensions
    (.xml, .txt, ...) that would shadow these paths, so they are inserted at
    the front of the router instead of going through `rt`.
    """

    async def sitemap(request):
        return Response(build_sitemap(), media_type="application/xml")

    async def robots(request):
        return PlainTextResponse(build_robots())

    app.router.routes.insert(0, Route("/robots.txt", robots, methods=["GET"]))
    app.router.routes.insert(0, Route("/sitemap.xml", sitemap, methods=["GET"]))
