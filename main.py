"""
TabulaFlow entrypoint.

Run with:
    python main.py
or, for development with auto-reload:
    uvicorn main:app --reload
"""
from fasthtml.common import *

from app.core.cleanup import start_cleanup_thread
from app.routes.not_found import not_found_handler

# Importing this registers every tool with the ToolRegistry as a side effect.
import app.tools  # noqa: F401

from app.routes import about, contact, home, privacy, tools as tools_routes

app, rt = fast_app(
    pico=False,
    default_hdrs=True,
    hdrs=(
        Script(src="https://cdn.tailwindcss.com"),
        Script(src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"),
        Link(rel="stylesheet", href="/static/css/app.css"),
        Script(src="/static/js/app.js", defer=True),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
    ),
    exception_handlers={404: not_found_handler},
)

home.register_routes(rt)
tools_routes.register_routes(rt)
about.register_routes(rt)
contact.register_routes(rt)
privacy.register_routes(rt)

# Background janitor: purges expired uploads/results from the temp store.
start_cleanup_thread()

if __name__ == "__main__":
    serve()
