from fasthtml.common import *


def ToastRoot():
    """An empty, fixed-position container. `static/js/app.js` listens for
    the `toast` event (dispatched by htmx when a response carries an
    `HX-Trigger: {"toast": {...}}` header) and appends toast elements here.
    """
    return Div(
        id="toast-root",
        cls="fixed top-4 right-4 z-50 flex flex-col gap-2 w-80 max-w-[calc(100vw-2rem)]",
    )
