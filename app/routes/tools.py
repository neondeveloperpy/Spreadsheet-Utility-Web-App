"""
The dynamic tool routes.

This module is the entire routing surface for every tool in the
registry: `GET /tools` (directory), `GET /tool/{slug}` (upload page),
`POST /tool/{slug}` (handle upload + show preview/controls),
`POST /tool/{slug}/apply` (run the transformation or parse->normalize->export),
and `GET /download/{token}` (stream the result).
"""
from __future__ import annotations

from pathlib import Path

from fasthtml.common import *
from starlette.background import BackgroundTask

from app import config
from app.components.dataset_info import DatasetInfo
from app.components.download_controls import DownloadControls
from app.components.home.tool_card import ToolCard
from app.components.home.tool_grid import ToolGrid
from app.components.layout.data_table import DataTable
from app.components.layout.layout import Layout
from app.components.layout.section import Section
from app.components.reconciliation_panel import ReconciliationPanel
from app.components.shared.alerts import ErrorAlert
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
from app.components.seo_sections import seo_faqs, seo_link_grid, seo_section, seo_steps, seo_table
from app.routes.tool_content import TOOL_CONTENT
from app.seo import breadcrumb_schema, faq_schema, howto_schema, software_schema
from app.core.uploads import read_upload_capped
from app.dataframes.io import load_dataframe, save_dataframe
from app.dataframes.profiling import profile_dataframe


def _not_found_page(slug: str):
    return Layout(
        H1("Tool not found", cls="text-2xl font-bold"),
        P(f'There\'s no tool called "{slug}".', cls="text-slate-500 mt-2"),
        A("← Back to all tools", href="/tools", cls="inline-block mt-6 text-blue-600 font-semibold"),
        title="Not Found",
        noindex=True,
    )


def _preview_panel(df, title: str = "Preview"):
    return Div(
        H3(title, cls="text-lg font-semibold text-slate-900 mb-3"),
        DataTable(df),
        cls="bg-white border border-slate-200 rounded-xl p-5 shadow-sm",
    )


def _default_controls(tool, ctx: ToolContext):
    return ToolControlsPanel(
        tool,
        f"This will run \"{tool.title}\" on the whole file.",
        token=ctx.token,
    )


def build_workspace(
    tool,
    ctx: ToolContext,
    alert=None,
    trailing=None,
    *,
    show_live_reconciliation: bool = True,
    preview_title: str = "Preview",
):
    profile = profile_dataframe(ctx.df)
    controls = tool.render_controls(ctx)

    if tool.produces_dataset and controls is None:
        controls = _default_controls(tool, ctx)

    reconciliation_card = (
        tool.render_reconciliation(ctx)
        if show_live_reconciliation and tool.is_service_tool
        else None
    )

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
        _preview_panel(ctx.df, title=preview_title),
        reconciliation_card,
        controls,
        *(trailing or []),
    ]
    return ToolWorkSpace(*[p for p in parts if p is not None])


def _tool_meta_description(tool) -> str:
    desc = tool.description.strip()
    if not desc.endswith("."):
        desc += "."
    if tool.is_service_tool:
        return f"{desc} Preview the result and see the reconciliation check before you download; your file is deleted after download."
    return f"{desc} Free online tool: upload a CSV, Excel, TSV or JSON file, preview the result and download it. Your file is deleted after download."


# Chart.js is only needed by the Visualize tool, so it is loaded on that page
# alone (served locally -- no third-party CDN).
_CHART_JS = Script(src=f"/static/js/vendor/chart.umd.min.js?v={config.APP_VERSION}")


def _tool_seo_content(tool):
    """About, uses, how-to, problems, FAQs and quick links shown under a tool."""
    content = TOOL_CONTENT.get(tool.slug)
    if content is None:
        return None, []

    from app.routes.landing import LANDING_PAGES  # local import: landing imports this module

    sections = [
        seo_section(
            f"About {tool.title}",
            *[P(text, cls="text-slate-700 leading-relaxed mb-3 max-w-3xl") for text in content["about"]],
            Div(
                *[
                    Div(
                        H3(title, cls="font-semibold text-slate-900 text-sm"),
                        P(text, cls="text-sm text-slate-600 mt-1"),
                        cls="bg-white border border-slate-200 rounded-xl px-4 py-3",
                    )
                    for title, text in content["uses"]
                ],
                cls="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4",
            ),
        ),
        seo_section("How to use it", seo_steps(content["steps"])),
        seo_section("Common problems and fixes", seo_table(["Problem", "What to do"], content["errors"])),
        seo_section("Frequently asked questions", seo_faqs(content["faqs"])),
    ]

    # Quick links: converters that use this tool first, then related tools.
    quick: list[tuple[str, str]] = [
        (spec.title, spec.route_path) for spec in LANDING_PAGES if spec.tool_slug == tool.slug
    ]
    for slug in content["related"]:
        other = registry.get(slug)
        if other is not None:
            quick.append((f"{other.icon} {other.title}", other.href))
    quick += [("All templates and converters", "/templates"), ("Browse all tools", "/tools")]
    sections.append(seo_section("Quick links", seo_link_grid(quick)))

    schema = [
        howto_schema(f"How to use {tool.title}", content["steps"]),
        faq_schema(content["faqs"]),
    ]
    return Div(*sections, cls="mt-12 border-t-2 border-slate-300 pt-6 max-w-4xl mx-auto"), schema


def _upload_page(tool, initial_workspace=None, head=()):
    if tool.slug == "visualize":
        head = (*head, _CHART_JS)
    seo_block, seo_schema = _tool_seo_content(tool)
    return Layout(
        ToolPage(
            tool.title,
            tool.description,
            initial_workspace
            or Div(
                UploadBox(accept=tool.accept, action=f"/tool/{tool.slug}", target="#tool-workspace"),
                id="tool-workspace",
            ),
            icon=tool.icon,
            category=tool.category,
        ),
        *([seo_block] if seo_block is not None else []),
        title=tool.title,
        description=_tool_meta_description(tool),
        # A loaded workspace (?token=...) is a private, per-upload view: never index it.
        path=tool.href,
        noindex=initial_workspace is not None,
        schema=[
            software_schema(tool.title, tool.description, tool.href),
            breadcrumb_schema([("Home", "/"), ("Tools", "/tools"), (tool.title, tool.href)]),
            *seo_schema,
        ],
        head=head,
    )


def load_context_for_record(tool, record, form: dict | None = None) -> ToolContext:
    """Run `parse -> normalize` for service tools, or `load_dataframe` for classic tools."""
    if tool.is_service_tool:
        raw_df, meta = tool.parse(record, form)
        norm_df, meta = tool.normalize(raw_df, form, meta)
        return ToolContext(token=record.token, record=record, df=norm_df, metadata=meta)

    df = load_dataframe(record.path, record.extension)
    return ToolContext(token=record.token, record=record, df=df)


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
                    f"{len(registry.all())} spreadsheet, accounting, and document utilities.",
                    cls="text-slate-500 mt-2",
                ),
                cls="pt-4",
            ),
            *sections,
            title="All Tools",
            description=(
                f"{len(registry.all())} free online tools: payout CSV to QuickBooks and Xero, bank statement PDF to CSV, "
                "order CSV to invoices and sales tax, plus CSV, Excel and JSON cleaning and conversion."
            ),
            path="/tools",
            schema=[breadcrumb_schema([("Home", "/"), ("Tools", "/tools")])],
        )

    @rt("/tool/{slug}", methods=["GET"])
    def tool_get(slug: str, token: str = "", preset: str = ""):
        tool = registry.get(slug)
        if tool is None:
            return _not_found_page(slug)
        if token:
            try:
                record = store.get(token)
                form_hint = {}
                if preset:
                    if tool.slug == "marketplace-payout-converter":
                        form_hint["marketplace"] = preset
                    elif tool.slug == "bank-statement-converter":
                        form_hint["bank"] = preset
                ctx = load_context_for_record(tool, record, form_hint)
                preview_title = "Normalized Standard Schema Preview" if tool.is_service_tool else "Preview"
                workspace = build_workspace(tool, ctx, preview_title=preview_title)
                return _upload_page(tool, initial_workspace=workspace)
            except (DatasetNotFoundError, ValidationError, ToolProcessingError):
                pass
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
                ctx = load_context_for_record(tool, record, dict(form))
            except (ValidationError, ToolProcessingError):
                store.discard(record.token)
                raise

        except (ValidationError, ToolProcessingError, RateLimitExceededError) as exc:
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

        preview_title = "Normalized Standard Schema Preview" if tool.is_service_tool else "Preview"
        workspace = build_workspace(tool, ctx, preview_title=preview_title)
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

            if tool.is_service_tool:
                ctx = load_context_for_record(tool, record, form)
                output_extension = tool.output_extension(ctx, form)
                _, new_path = store.path_for_new_token(output_extension)
                export_res = tool.export(ctx.df, form, new_path, ctx)

                new_record = store.register_result(
                    export_res.output_path,
                    record.display_name,
                    export_res.output_extension,
                    history=record.history + (tool.slug,),
                    download_name=export_res.download_filename,
                    root_token=record.root_token,
                )

                # Keep workspace bound to the original source token so user can re-export
                # in multiple formats (e.g. QBO CSV then Xero CSV) without re-uploading!
                trailing = []
                if export_res.reconciliation is not None:
                    trailing.append(
                        ReconciliationPanel(export_res.reconciliation, title="Reconciliation Verification")
                    )
                if export_res.reconciliation is None or export_res.reconciliation.allow_download:
                    trailing.append(
                        DownloadControls(
                            new_record.token,
                            export_res.download_filename,
                            tool_href=tool.href,
                        )
                    )

                export_preview = _preview_panel(
                    export_res.preview_df,
                    title="Export Output Preview",
                )
                controls = tool.render_controls(ctx)
                profile = profile_dataframe(ctx.df)
                size_bytes = record.path.stat().st_size if record.path.exists() else 0
                workspace = ToolWorkSpace(
                    DatasetInfo(
                        record.display_name,
                        len(ctx.df),
                        len(ctx.df.columns),
                        size_bytes,
                        duplicate_rows=profile.duplicate_rows,
                    ),
                    SummaryDrawer(profile),
                    _preview_panel(ctx.df, title="Normalized Standard Schema"),
                    controls,
                    export_preview,
                    *trailing,
                )
                return toast_response(workspace, export_res.toast_message, "success")

            df = load_dataframe(record.path, record.extension)
            ctx = ToolContext(token=record.token, record=record, df=df)

            if tool.produces_dataset:
                result_df = tool.process(df, form)

                output_extension = tool.output_extension(ctx, form)
                _, new_path = store.path_for_new_token(output_extension)
                save_dataframe(result_df, new_path, output_extension)

                new_record = store.register_result(
                    new_path,
                    record.display_name,
                    output_extension,
                    history=record.history + (tool.slug,),
                    root_token=record.root_token,
                )
                new_ctx = ToolContext(token=new_record.token, record=new_record, df=result_df)

                stem = Path(record.display_name).stem
                download_name = secure_filename(f"{stem}_{tool.operation_name}{output_extension}")

                workspace = build_workspace(
                    tool,
                    new_ctx,
                    trailing=[DownloadControls(new_record.token, download_name, tool_href=tool.href)],
                )
                return toast_response(workspace, "Done! Your file is ready to download.", "success")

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
                ctx = load_context_for_record(tool, record, form)
                workspace = build_workspace(tool, ctx, alert=ErrorAlert(str(exc)))
            except (DatasetNotFoundError, ValidationError, ToolProcessingError):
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
                    "Files are deleted as soon as they are downloaded, and automatically if "
                    "they sit unused for a while. Please upload the file again.",
                    cls="text-slate-500 mt-2",
                ),
                A("← Back to tools", href="/tools", cls="inline-block mt-6 text-blue-600 font-semibold"),
                title="Link Expired",
                noindex=True,
            )

        if record.download_name:
            filename = secure_filename(record.download_name)
        else:
            stem = Path(record.display_name).stem or "tabulaflow"
            filename = secure_filename(f"{stem}{record.extension}")
        # Privacy: once the file has been sent, wipe it together with the
        # original upload and every other result generated from that upload.
        return FileResponse(
            record.path,
            filename=filename,
            background=BackgroundTask(store.discard_family, token),
        )
