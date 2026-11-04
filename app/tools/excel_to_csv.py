import pandas as pd

from app.core.registry import BaseTool, tool


@tool
class ExcelToCsvTool(BaseTool):
    slug = "excel-to-csv"
    title = "Excel → CSV"
    description = "Convert an Excel workbook (.xlsx/.xls) into a plain CSV file."
    icon = "📊"
    category = "Convert"
    accept = ".xlsx,.xls"
    apply_button_label = "Convert to CSV"
    forced_output_extension = ".csv"

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        return df
