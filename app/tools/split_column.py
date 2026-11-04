import pandas as pd

from app.components.form_fields import ColumnSelect, FormGrid, TextField
from app.components.tool_forms import ToolControlsPanel
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.transformers import split_column


@tool
class SplitColumnTool(BaseTool):
    slug = "split-column"
    title = "Split Column"
    description = "Split a text column into multiple columns using a delimiter."
    icon = "🔀"
    category = "Transform"
    apply_button_label = "Split Column"

    def render_controls(self, ctx: ToolContext):
        return ToolControlsPanel(
            self,
            "Example: splitting \"City, State\" on \", \" gives two new columns.",
            FormGrid(
                ColumnSelect(ctx.df.columns, "column", "Column"),
                TextField("delimiter", "Delimiter", placeholder=","),
            ),
            token=ctx.token,
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return split_column(df, form.get("column", ""), form.get("delimiter", ""))
