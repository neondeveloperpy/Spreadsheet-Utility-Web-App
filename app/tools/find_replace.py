import pandas as pd

from app.components.form_fields import CheckboxField, ColumnSelect, FormGrid, TextField
from app.components.tool_forms import ToolControlsPanel
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.cleaners import find_and_replace


@tool
class FindReplaceTool(BaseTool):
    slug = "find-replace"
    title = "Find & Replace"
    description = "Find and replace text across one column or the whole sheet."
    icon = "🔎"
    category = "Clean"
    apply_button_label = "Replace"

    def render_controls(self, ctx: ToolContext):
        return ToolControlsPanel(
            self,
            "Leave the column blank to search every text column.",
            FormGrid(
                ColumnSelect(
                    ctx.df.columns, "column", "Column (optional)",
                    include_blank=True, blank_label="All text columns",
                ),
                TextField("find", "Find", placeholder="Text to find"),
                TextField("replace", "Replace with", placeholder="Replacement text"),
                cols=3,
            ),
            FormGrid(
                CheckboxField("match_case", "Match case"),
                CheckboxField("whole_cell", "Match whole cell only"),
                cols=2,
            ),
            token=ctx.token,
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        column = form.get("column") or None
        return find_and_replace(
            df,
            column=column,
            find=form.get("find", ""),
            replace=form.get("replace", ""),
            match_case=form.get("match_case") == "on",
            whole_cell=form.get("whole_cell") == "on",
        )
