"""
TabulaFlow entrypoint.

Run with:
    python main.py
or, for development with auto-reload:
    uvicorn main:app --reload
"""
from fasthtml.common import *

from app import config
from app.core.cleanup import start_cleanup_thread
from app.routes.not_found import not_found_handler

# Importing this registers every tool with the ToolRegistry as a side effect.
import app.tools  # noqa: F401

from app.routes import about, contact, discovery, home, landing, privacy, settings, tools as tools_routes

app, rt = fast_app(
    pico=False,
    default_hdrs=True,
    canonical=False,  # canonical tags are set per page in Layout (no query strings)
    hdrs=(
        Link(rel="icon", type="image/svg+xml", href="/static/img/logo.svg"),
        Link(rel="preload", href="/static/fonts/bricolage-grotesque-latin.woff2", **{"as": "font"}, type="font/woff2", crossorigin=""),
        # Compiled Tailwind build (see tailwind.config.js) -- no runtime CDN script.
        Link(rel="stylesheet", href=f"/static/css/tailwind.css?v={config.APP_VERSION}"),
        Link(rel="stylesheet", href=f"/static/css/app.css?v={config.APP_VERSION}"),
        Script(src=f"/static/js/app.js?v={config.APP_VERSION}", defer=True),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
    ),
    exception_handlers={404: not_found_handler},
)

home.register_routes(rt)
tools_routes.register_routes(rt)
landing.register_routes(rt)
settings.register_routes(rt)
about.register_routes(rt)
contact.register_routes(rt)
privacy.register_routes(rt)
discovery.register_routes(rt, app)

# Background janitor: purges expired uploads/results from the temp store.
start_cleanup_thread()

if __name__ == "__main__":
    serve()
