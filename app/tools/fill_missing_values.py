import pandas as pd

from app.components.form_fields import ColumnSelect, FormGrid, SelectField, TextField
from app.components.tool_forms import ToolControlsPanel
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.cleaners import fill_missing_values


@tool
class FillMissingValuesTool(BaseTool):
    slug = "fill-missing-values"
    title = "Fill Missing Values"
    description = "Fill or drop missing (blank) values in a column."
    icon = "🩹"
    category = "Clean"
    apply_button_label = "Fill Missing Values"

    def render_controls(self, ctx: ToolContext):
        return ToolControlsPanel(
            self,
            "Choose a column and how to fill its missing values.",
            FormGrid(
                ColumnSelect(ctx.df.columns, "column", "Column"),
                SelectField(
                    [
                        ("mean", "Fill with mean"),
                        ("median", "Fill with median"),
                        ("mode", "Fill with most common value"),
                        ("custom", "Fill with a custom value"),
                        ("drop_rows", "Drop rows with missing values"),
                    ],
                    "strategy",
                    "Strategy",
                ),
                TextField("custom_value", "Custom value (if selected)", placeholder="e.g. Unknown"),
                cols=3,
            ),
            token=ctx.token,
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return fill_missing_values(
            df,
            column=form.get("column", ""),
            strategy=form.get("strategy", "custom"),
            custom_value=form.get("custom_value"),
        )
