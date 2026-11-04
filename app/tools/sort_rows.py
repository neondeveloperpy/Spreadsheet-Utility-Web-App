import pandas as pd

from app.components.form_fields import ColumnSelect, FormGrid, SelectField
from app.components.tool_forms import ToolControlsPanel
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.transformers import sort_rows


@tool
class SortRowsTool(BaseTool):
    slug = "sort-rows"
    title = "Sort Rows"
    description = "Sort your spreadsheet by a column, ascending or descending."
    icon = "↕️"
    category = "Organize"
    apply_button_label = "Sort Rows"

    def render_controls(self, ctx: ToolContext):
        return ToolControlsPanel(
            self,
            "Choose a column and a sort order.",
            FormGrid(
                ColumnSelect(ctx.df.columns, "column", "Column"),
                SelectField(
                    [("ascending", "Ascending"), ("descending", "Descending")],
                    "order",
                    "Order",
                    selected="ascending",
                ),
            ),
            token=ctx.token,
        )

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        ascending = form.get("order", "ascending") == "ascending"
        return sort_rows(df, form.get("column", ""), ascending=ascending)
