from fasthtml.common import *


def ToolWorkSpace(*content, workspace_id="tool-workspace"):
    return Div(*content, cls="space-y-6", id=workspace_id)
