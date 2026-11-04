import pandas as pd

from app.core.registry import BaseTool, ToolContext, tool


@tool
class CsvToExcelTool(BaseTool):
    slug = "csv-to-excel"
    title = "CSV → Excel"
    description = "Convert a CSV or TSV file into an Excel workbook (.xlsx)."
    icon = "📄"
    category = "Convert"
    accept = ".csv,.tsv"
    apply_button_label = "Convert to Excel"
    forced_output_extension = ".xlsx"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return df
