from fasthtml.common import *


def PrimaryButton(text, type="submit", cls="", **attrs):
    return Button(
        Span(text, cls="btn-label"),
        Span("Working…", cls="btn-loading htmx-indicator items-center gap-2"),
        type=type,
        cls=f"key key-primary {cls}",
        **attrs,
    )


def SecondaryButton(text, type="button", cls="", **attrs):
    return Button(text, type=type, cls=f"key key-secondary {cls}", **attrs)


def DangerButton(text, type="submit", cls="", **attrs):
    return Button(text, type=type, cls=f"key key-danger {cls}", **attrs)


def LinkButton(text, href, cls="", variant="primary", **attrs):
    """A link styled as a key. variant: primary, secondary, marker or ghost."""
    return A(text, href=href, cls=f"key key-{variant} {cls}", **attrs)
