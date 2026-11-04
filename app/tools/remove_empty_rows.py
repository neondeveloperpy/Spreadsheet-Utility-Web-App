import pandas as pd

from app.core.registry import BaseTool, tool
from app.dataframes.cleaners import remove_empty_rows


@tool
class RemoveEmptyRowsTool(BaseTool):
    slug = "remove-empty-rows"
    title = "Remove Empty Rows"
    description = "Delete rows that are completely empty."
    icon = "📑"
    category = "Clean"
    apply_button_label = "Remove Empty Rows"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return remove_empty_rows(df)
