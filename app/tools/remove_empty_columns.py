import pandas as pd

from app.core.registry import BaseTool, tool
from app.dataframes.cleaners import remove_empty_columns


@tool
class RemoveEmptyColumnsTool(BaseTool):
    slug = "remove-empty-columns"
    title = "Remove Empty Columns"
    description = "Delete columns that are completely empty."
    icon = "🗂️"
    category = "Clean"
    apply_button_label = "Remove Empty Columns"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return remove_empty_columns(df)
