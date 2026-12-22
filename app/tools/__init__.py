"""
Importing this package registers every tool with `app.core.registry.registry`.

Each module below defines exactly one `BaseTool` subclass decorated with
`@tool`, which instantiates it and adds it to the registry. `main.py`
only needs to `import app.tools` once at startup for every `/tool/{slug}`
route to become available.
"""
from app.tools import (  # noqa: F401
    marketplace_payout,
    csv_to_invoice,
    bank_statement,
    sales_tax_summary,
    csv_to_excel,
    excel_to_csv,
    csv_to_json,
    json_to_csv,
    remove_duplicates,
    remove_empty_rows,
    remove_empty_columns,
    trim_whitespace,
    fill_missing_values,
    find_replace,
    change_data_type,
    rename_columns,
    split_column,
    sort_rows,
    filter_rows,
    visualize,
)
