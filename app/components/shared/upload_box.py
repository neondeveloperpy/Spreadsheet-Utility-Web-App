from fasthtml.common import *


_BARS_ICON = (
    '<svg class="dropzone-bars" viewBox="60 30 440 450" aria-hidden="true">'
    '<rect x="155" y="226" width="30" height="167" fill="#C4C4D6"/>'
    '<rect x="249" y="50" width="97" height="373" fill="#C4C4D6"/>'
    '<rect x="380" y="85" width="100" height="379" fill="#C4C4D6"/>'
    '<polygon points="79,250 155,226 155,393 79,368" fill="#fff" stroke="#17019E" stroke-width="14"/>'
    '<polygon points="173,75 249,50 249,423 173,398" fill="#fff" stroke="#17019E" stroke-width="14"/>'
    '<polygon points="277,118 380,85 380,464 277,431" fill="#fff" stroke="#17019E" stroke-width="14"/>'
    "</svg>"
)


def UploadBox(
    *,
    accept: str,
    action: str,
    target: str,
    input_id: str = "file-upload-input",
    indicator_id: str = "upload-indicator",
):
    """A drag-and-drop capable upload dropzone.

    Selecting (or dropping) a file auto-submits via htmx -- no separate
    "Upload" click required. `static/js/app.js` adds the drag-and-drop
    highlighting; the underlying `<input type="file">` does the real work
    and degrades gracefully (a click still opens the native file picker)
    if JavaScript is disabled.
    """
    return Form(
        Label(
            Input(
                type="file",
                name="file",
                accept=accept,
                id=input_id,
                cls="sr-only",
                hx_post=action,
                hx_target=target,
                hx_swap="innerHTML",
                hx_encoding="multipart/form-data",
                hx_trigger="change",
                hx_indicator=f"#{indicator_id}",
            ),
            Div(
                NotStr(_BARS_ICON),
                P("Drop your file here", cls="text-lg font-bold text-night mt-1"),
                P("or click to pick one from your computer", cls="text-sm text-slate-600"),
                P("Accepts " + accept.replace(",", ", "), cls="text-xs text-slate-500 mt-1"),
                cls="flex flex-col items-center gap-1 pointer-events-none",
            ),
            fr=input_id,
            cls="dropzone",
        ),
        Div(
            Span(cls="spinner spinner-sm"),
            Span("Reading your file…"),
            id=indicator_id,
            cls="htmx-indicator mt-3 text-sm text-blue-600 flex items-center justify-center gap-2",
        ),
        id="upload-dropzone-form",
    )
