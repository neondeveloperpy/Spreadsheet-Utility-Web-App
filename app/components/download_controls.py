from fasthtml.common import *

from app.components.shared.buttons import LinkButton, SecondaryButton


def DownloadControls(token: str, filename: str, tool_href: str | None = None):
    return Div(
        Div(
            H3("Your file is ready", cls="font-semibold text-slate-900"),
            P(f"{filename} — processed and ready to download.", cls="text-sm text-slate-500 mt-1"),
            P(
                "Downloading deletes your upload and all generated files from our server. "
                "Need another format? Download this one first, then upload the file again.",
                cls="text-xs text-slate-400 mt-1",
            ),
        ),
        Div(
            LinkButton("⬇ Download File", f"/download/{token}"),
            SecondaryButton("Start Over", type="button", onclick="window.location.reload()")
            if not tool_href else
            A("Start Over", href=tool_href, cls="text-sm font-semibold text-slate-500 hover:text-slate-700 self-center"),
            cls="flex items-center gap-4",
        ),
        cls="bg-white border border-slate-200 rounded-xl px-5 py-4 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4",
    )
