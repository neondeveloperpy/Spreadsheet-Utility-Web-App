from fasthtml.common import *

from app.components.shared.buttons import PrimaryButton
from app.components.tool_controls import ToolControls


def ToolApplyForm(tool, token, *fields, extra_hidden=None, target="#tool-workspace"):
    """The standard controls form: tool-specific fields + a hidden token +
    an Apply button, wired to POST /tool/{slug}/apply via htmx.
    """
    hidden_inputs = [Input(type="hidden", name="token", value=token)]
    for name, value in (extra_hidden or {}).items():
        hidden_inputs.append(Input(type="hidden", name=name, value=value))

    return Form(
        *fields,
        *hidden_inputs,
        Div(PrimaryButton(tool.apply_button_label), cls="pt-1"),
        method="post",
        action=f"/tool/{tool.slug}/apply",
        hx_post=f"/tool/{tool.slug}/apply",
        hx_target=target,
        hx_swap="innerHTML",
        hx_indicator="#apply-indicator",
        cls="space-y-4 w-full",
    )


def ToolControlsPanel(tool, description, *fields, token=None, extra_hidden=None, target="#tool-workspace"):
    """A ToolControls card with a header and an apply form. If `fields` is
    empty, this renders a plain "confirm and apply" panel (used by tools
    with no configuration, like Remove Duplicates).
    """
    return ToolControls(
        Div(
            H3(tool.title, cls="font-semibold text-slate-900"),
            P(description, cls="text-sm text-slate-500 mt-1"),
        ),
        ToolApplyForm(tool, token, *fields, extra_hidden=extra_hidden, target=target),
    )
