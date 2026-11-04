import pandas as pd

from app.core.registry import BaseTool, tool


@tool
class JsonToCsvTool(BaseTool):
    slug = "json-to-csv"
    title = "JSON → CSV"
    description = "Convert a JSON array of records into a CSV file."
    icon = "🗒️"
    category = "Convert"
    accept = ".json"
    apply_button_label = "Convert to CSV"
    forced_output_extension = ".csv"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return df
