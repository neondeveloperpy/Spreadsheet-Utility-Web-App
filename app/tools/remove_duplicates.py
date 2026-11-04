import pandas as pd

from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.cleaners import remove_duplicate_rows


@tool
class RemoveDuplicatesTool(BaseTool):
    slug = "remove-duplicates"
    title = "Remove Duplicate Rows"
    description = "Remove exact duplicate rows from your spreadsheet."
    icon = "🧹"
    category = "Clean"
    apply_button_label = "Remove Duplicates"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return remove_duplicate_rows(df)
