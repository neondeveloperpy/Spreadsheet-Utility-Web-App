import pandas as pd

from app.core.registry import BaseTool, tool


@tool
class CsvToJsonTool(BaseTool):
    slug = "csv-to-json"
    title = "CSV → JSON"
    description = "Convert a CSV or TSV file into a JSON array of records."
    icon = "🧾"
    category = "Convert"
    accept = ".csv,.tsv"
    apply_button_label = "Convert to JSON"
    forced_output_extension = ".json"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return df
