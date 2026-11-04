import pandas as pd

from app.components.form_fields import ColumnSelect, FormGrid, SelectField, TextField
from app.components.tool_forms import ToolControlsPanel
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.transformers import filter_rows

_OPERATORS = [
    ("equals", "Equals"),
    ("not_equals", "Not equals"),
    ("contains", "Contains"),
    ("not_contains", "Does not contain"),
    ("starts_with", "Starts with"),
    ("ends_with", "Ends with"),
    ("greater_than", "Greater than"),
    ("less_than", "Less than"),
    ("greater_or_equal", "Greater than or equal"),
    ("less_or_equal", "Less than or equal"),
    ("is_empty", "Is empty"),
    ("is_not_empty", "Is not empty"),
]


@tool
class FilterRowsTool(BaseTool):
    slug = "filter-rows"
    title = "Filter Rows"
    description = "Keep only the rows that match a condition."
    icon = "🔍"
    category = "Organize"
    apply_button_label = "Apply Filter"

    def render_controls(self, ctx: ToolContext):
        return ToolControlsPanel(
            self,
            "Filtering replaces the preview with only the matching rows.",
            FormGrid(
                ColumnSelect(ctx.df.columns, "column", "Column"),
                SelectField(_OPERATORS, "operator", "Condition"),
                TextField("value", "Value", placeholder="Enter a value…"),
                cols=3,
            ),
            token=ctx.token,
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return filter_rows(
            df,
            form.get("column", ""),
            form.get("operator", ""),
            form.get("value"),
        )
