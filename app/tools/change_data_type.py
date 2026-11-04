import pandas as pd

from app.components.form_fields import ColumnSelect, FormGrid, SelectField
from app.components.tool_forms import ToolControlsPanel
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.transformers import change_column_type


@tool
class ChangeDataTypeTool(BaseTool):
    slug = "change-data-type"
    title = "Change Column Type"
    description = "Cast a column to text, integer, decimal, boolean, or date."
    icon = "🔁"
    category = "Transform"
    apply_button_label = "Convert Column"

    def render_controls(self, ctx: ToolContext):
        return ToolControlsPanel(
            self,
            "Values that can't be converted will stop the operation with a clear error.",
            FormGrid(
                ColumnSelect(ctx.df.columns, "column", "Column"),
                SelectField(
                    [
                        ("text", "Text"),
                        ("integer", "Integer"),
                        ("decimal", "Decimal"),
                        ("boolean", "Boolean"),
                        ("date", "Date"),
                    ],
                    "new_type",
                    "Convert to",
                ),
            ),
            token=ctx.token,
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return change_column_type(df, form.get("column", ""), form.get("new_type", "text"))
