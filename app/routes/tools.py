"""
The dynamic tool routes.

This module is the entire routing surface for every tool in the
registry: `GET /tools` (directory), `GET /tool/{slug}` (upload page),
`POST /tool/{slug}` (handle upload + show preview/controls),
`POST /tool/{slug}/apply` (run the transformation), and
`GET /download/{token}` (stream the result). Adding a new tool never
requires touching this file -- see `app/tools/` for how tools register
themselves.
"""
from __future__ import annotations

from pathlib import Path

from fasthtml.common import *

from app import config
from app.components.dataset_info import DatasetInfo
from app.components.download_controls import DownloadControls
from app.components.home.tool_card import ToolCard
from app.components.home.tool_grid import ToolGrid
from app.components.layout.data_table import DataTable
from app.components.layout.layout import Layout
from app.components.layout.section import Section
from app.components.shared.alerts import ErrorAlert
from app.components.shared.loading import Loading
from app.components.shared.upload_box import UploadBox
from app.components.summary import SummaryDrawer
from app.components.tool_forms import ToolControlsPanel
from app.components.tool_page import ToolPage
from app.components.workspace import ToolWorkSpace
from app.core.exceptions import (
    DatasetNotFoundError,
    RateLimitExceededError,
    ToolProcessingError,
    ValidationError,
)
from app.core.rate_limit import client_key, limiter
from app.core.registry import ToolContext, registry
from app.core.security import secure_filename, validate_extension, validate_size
from app.core.session_store import store
from app.core.toast import toast_response
from app.core.uploads import read_upload_capped
from app.dataframes.io import load_dataframe, save_dataframe
from app.dataframes.profiling import profile_dataframe


def _not_found_page(slug: str):
    return Layout(
        H1("Tool not found", cls="text-2xl font-bold"),
        P(f'There\'s no tool called "{slug}".', cls="text-slate-500 mt-2"),
        A("← Back to all tools", href="/tools", cls="inline-block mt-6 text-blue-600 font-semibold"),
        title="Not Found",
    )


def _preview_panel(df):
    return Div(
        H3("Preview", cls="text-lg font-semibold text-slate-900 mb-3"),
        DataTable(df),
        cls="bg-white border border-slate-200 rounded-xl p-5 shadow-sm",
    )


def _default_controls(tool, ctx: ToolContext):
    return ToolControlsPanel(
        tool,
        f"This will run \"{tool.title}\" on the whole file.",
        token=ctx.token,
    )


def _build_workspace(tool, ctx: ToolContext, alert=None, trailing=None):
    profile = profile_dataframe(ctx.df)
    controls = tool.render_controls(ctx)

    if tool.produces_dataset and controls is None:
        controls = _default_controls(tool, ctx)

    size_bytes = ctx.record.path.stat().st_size if ctx.record.path.exists() else 0

    parts = [
        alert,
        DatasetInfo(
            ctx.record.display_name,
            len(ctx.df),
            len(ctx.df.columns),
            size_bytes,
            duplicate_rows=profile.duplicate_rows,
        ),
        SummaryDrawer(profile),
        _preview_panel(ctx.df),
        controls,
        *(trailing or []),
    ]
    return ToolWorkSpace(*[p for p in parts if p is not None])


def _upload_page(tool):
    return Layout(
        ToolPage(
            tool.title,
            tool.description,
            Div(
                UploadBox(accept=tool.accept, action=f"/tool/{tool.slug}", target="#tool-workspace"),
                id="tool-workspace",
            ),
            icon=tool.icon,
            category=tool.category,
        ),
        title=tool.title,
    )


def register_routes(rt):

    @rt("/tools", methods=["GET"])
    def tools_directory():
        sections = []
        for category, tools in registry.by_category().items():
            cards = [
                ToolCard(t.title, t.description, t.href, icon=t.icon, category=t.category)
                for t in tools
            ]
            sections.append(
                Section(
                    H2(category, cls="text-2xl font-bold text-slate-900 mb-6"),
                    ToolGrid(*cards),
                    cls="py-8",
                )
            )

        return Layout(
            Div(
                H1("All Tools", cls="text-3xl font-bold text-slate-900"),
                P(
                    f"{len(registry.all())} spreadsheet utilities, grouped by what they do.",
                    cls="text-slate-500 mt-2",
                ),
                cls="pt-4",
            ),
            *sections,
            title="All Tools",
        )

    @rt("/tool/{slug}", methods=["GET"])
    def tool_get(slug: str):
        tool = registry.get(slug)
        if tool is None:
            return _not_found_page(slug)
        return _upload_page(tool)

    @rt("/tool/{slug}", methods=["POST"])
    async def tool_upload(slug: str, request):
        tool = registry.get(slug)
        if tool is None:
            return _not_found_page(slug)

        try:
            limiter.check(client_key(request), config.RATE_LIMIT_UPLOADS_PER_MINUTE)

            form = await request.form()
            upload = form.get("file")
            if upload is None or not getattr(upload, "filename", None):
                raise ValidationError("Please choose a file to upload.")

            display_name = secure_filename(upload.filename)
            extension = validate_extension(upload.filename, accept=tool.accept)

            data = await read_upload_capped(upload)
            validate_size(len(data))

            record = store.create(data, display_name, extension)

            try:
                df = load_dataframe(record.path, extension)
            except ValidationError:
                store.discard(record.token)
                raise

        except (ValidationError, RateLimitExceededError) as exc:
            return toast_response(
                Div(
                    ErrorAlert(str(exc)),
                    Div(
                        UploadBox(accept=tool.accept, action=f"/tool/{tool.slug}", target="#tool-workspace"),
                        cls="mt-4",
                    ),
                    id="tool-workspace",
                ),
                str(exc),
                "error",
            )

        ctx = ToolContext(token=record.token, record=record, df=df)
        workspace = _build_workspace(tool, ctx)
        return toast_response(workspace, f"Loaded {display_name}.", "success")

    @rt("/tool/{slug}/apply", methods=["POST"])
    async def tool_apply(slug: str, request):
        tool = registry.get(slug)
        if tool is None:
            return _not_found_page(slug)

        form_data = await request.form()
        form = dict(form_data)
        token = form.get("token", "")

        try:
            limiter.check(client_key(request), config.RATE_LIMIT_APPLY_PER_MINUTE)
            record = store.get(token)
            df = load_dataframe(record.path, record.extension)
            ctx = ToolContext(token=record.token, record=record, df=df)

            if tool.produces_dataset:
                result_df = tool.process(df, form)

                output_extension = tool.output_extension(ctx)
                new_token, new_path = store.path_for_new_token(output_extension)
                save_dataframe(result_df, new_path, output_extension)

                new_record = store.register_result(
                    new_path,
                    record.display_name,
                    output_extension,
                    history=record.history + (tool.slug,),
                )
                new_ctx = ToolContext(token=new_record.token, record=new_record, df=result_df)

                stem = Path(record.display_name).stem
                download_name = secure_filename(f"{stem}_{tool.operation_name}{output_extension}")

                workspace = _build_workspace(
                    tool,
                    new_ctx,
                    trailing=[DownloadControls(new_record.token, download_name, tool_href=tool.href)],
                )
                return toast_response(workspace, "Done! Your file is ready to download.", "success")

            # Analysis-only tools (e.g. Visualize) don't produce a file.
            analysis = tool.render_analysis(ctx, form)
            profile = profile_dataframe(df)
            size_bytes = record.path.stat().st_size if record.path.exists() else 0
            workspace = ToolWorkSpace(
                DatasetInfo(record.display_name, len(df), len(df.columns), size_bytes, duplicate_rows=profile.duplicate_rows),
                SummaryDrawer(profile),
                _preview_panel(df),
                analysis,
            )
            return toast_response(workspace, "Chart updated.", "success")

        except DatasetNotFoundError as exc:
            fresh_upload = Div(
                ErrorAlert(str(exc)),
                Div(
                    UploadBox(accept=tool.accept, action=f"/tool/{tool.slug}", target="#tool-workspace"),
                    cls="mt-4",
                ),
                id="tool-workspace",
            )
            return toast_response(fresh_upload, str(exc), "error")

        except (ValidationError, ToolProcessingError, RateLimitExceededError) as exc:
            try:
                record = store.get(token)
                df = load_dataframe(record.path, record.extension)
                ctx = ToolContext(token=record.token, record=record, df=df)
                workspace = _build_workspace(tool, ctx, alert=ErrorAlert(str(exc)))
            except DatasetNotFoundError:
                workspace = Div(
                    ErrorAlert(str(exc)),
                    Div(
                        UploadBox(accept=tool.accept, action=f"/tool/{tool.slug}", target="#tool-workspace"),
                        cls="mt-4",
                    ),
                    id="tool-workspace",
                )
            return toast_response(workspace, str(exc), "error")

    @rt("/download/{token}", methods=["GET"])
    def download(token: str):
        try:
            record = store.get(token)
        except DatasetNotFoundError:
            return Layout(
                H1("Link expired", cls="text-2xl font-bold"),
                P(
                    "This download link has expired or the file was already cleaned up. "
                    "Please re-run the tool.",
                    cls="text-slate-500 mt-2",
                ),
                A("← Back to tools", href="/tools", cls="inline-block mt-6 text-blue-600 font-semibold"),
                title="Link Expired",
            )

        stem = Path(record.display_name).stem or "tabulaflow"
        filename = secure_filename(f"{stem}{record.extension}")
        return FileResponse(record.path, filename=filename)
