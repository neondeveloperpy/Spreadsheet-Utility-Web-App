import pandas as pd

from app.core.registry import BaseTool, tool
from app.dataframes.cleaners import trim_whitespace


@tool
class TrimWhitespaceTool(BaseTool):
    slug = "trim-whitespace"
    title = "Trim Whitespace"
    description = "Remove leading and trailing spaces from every text cell."
    icon = "✂️"
    category = "Clean"
    apply_button_label = "Trim Whitespace"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return trim_whitespace(df)
