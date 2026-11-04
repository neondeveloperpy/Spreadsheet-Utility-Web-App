from fasthtml.common import *


def Section(*content, cls="", **attrs):
    return Div(*content, cls=f"max-w-6xl mx-auto py-12 {cls}".strip(), **attrs)
