from fasthtml.common import *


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
                Span("📤", cls="text-3xl"),
                P("Click to upload or drag & drop a file", cls="font-medium text-slate-700"),
                P(f"Accepted: {accept}", cls="text-xs text-slate-400 mt-1"),
                cls="flex flex-col items-center gap-1 pointer-events-none",
            ),
            fr=input_id,
            cls="dropzone",
        ),
        Div(
            Span(cls="spinner spinner-sm"),
            Span("Uploading & validating…"),
            id=indicator_id,
            cls="htmx-indicator mt-3 text-sm text-blue-600 flex items-center justify-center gap-2",
        ),
        id="upload-dropzone-form",
    )
