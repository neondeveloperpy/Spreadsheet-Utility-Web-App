import pandas as pd
from fasthtml.common import *

from app.components.shared.buttons import PrimaryButton
from app.components.tool_controls import ToolControls
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.transformers import rename_columns


@tool
class RenameColumnsTool(BaseTool):
    slug = "rename-columns"
    title = "Rename Columns"
    description = "Rename one or more columns in your spreadsheet."
    icon = "🏷️"
    category = "Transform"
    apply_button_label = "Rename Columns"

    def render_controls(self, ctx: ToolContext):
        rows = []
        for column in ctx.df.columns:
            col_str = str(column)
            rows.append(
                Div(
                    Div(
                        Label("Current name", cls="text-xs text-slate-400"),
                        P(col_str, cls="font-medium text-slate-900 truncate"),
                    ),
                    Div(
                        Label("New name", cls="text-xs text-slate-400"),
                        Input(
                            type="text",
                            name=f"column::{col_str}",
                            value=col_str,
                            cls="form-input",
                        ),
                    ),
                    cls="grid grid-cols-1 md:grid-cols-2 gap-3 items-center",
                )
            )

        return ToolControls(
            H3("Rename Columns", cls="text-lg font-semibold text-slate-900"),
            Form(
                Div(*rows, cls="space-y-4 max-h-96 overflow-auto pr-1"),
                Input(type="hidden", name="token", value=ctx.token),
                Div(PrimaryButton(self.apply_button_label), cls="pt-4"),
                method="post",
                action=f"/tool/{self.slug}/apply",
                hx_post=f"/tool/{self.slug}/apply",
                hx_target="#tool-workspace",
                hx_swap="innerHTML",
                hx_indicator="#apply-indicator",
            ),
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        mapping = {}
        for column in df.columns:
            new_name = form.get(f"column::{column}")
            if new_name is not None:
                mapping[str(column)] = new_name
        return rename_columns(df, mapping)
