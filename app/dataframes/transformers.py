from __future__ import annotations

import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

from app.core.exceptions import ToolProcessingError


def rename_columns(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    clean_mapping = {k: v.strip() for k, v in mapping.items() if v and v.strip()}

    new_names = list(clean_mapping.values())
    if len(new_names) != len(set(new_names)):
        raise ToolProcessingError("Column names must be unique.")

    return df.rename(columns=clean_mapping)


def sort_rows(df: pd.DataFrame, column: str, ascending: bool = True) -> pd.DataFrame:
    if column not in df.columns:
        raise ToolProcessingError(f"Unknown column '{column}'.")
    return df.sort_values(by=column, ascending=ascending, kind="stable")


_TEXT_OPERATORS = {"contains", "not_contains", "starts_with", "ends_with"}
_COMPARISON_OPERATORS = {
    "equals", "not_equals", "greater_than", "less_than",
    "greater_or_equal", "less_or_equal",
}
_EMPTY_OPERATORS = {"is_empty", "is_not_empty"}
VALID_FILTER_OPERATORS = _TEXT_OPERATORS | _COMPARISON_OPERATORS | _EMPTY_OPERATORS


def filter_rows(df: pd.DataFrame, column: str, operator: str, value: str | None = None) -> pd.DataFrame:
    if column not in df.columns:
        raise ToolProcessingError(f"Unknown column '{column}'.")

    if operator not in VALID_FILTER_OPERATORS:
        raise ToolProcessingError("Invalid filter condition.")

    series = df[column]

    if operator == "is_empty":
        return df[series.isna() | series.astype("string").str.strip().eq("")]

    if operator == "is_not_empty":
        return df[series.notna() & series.astype("string").str.strip().ne("")]

    if operator in _TEXT_OPERATORS:
        text = series.astype("string")
        value = value or ""

        if operator == "contains":
            mask = text.str.contains(value, case=False, na=False, regex=False)
        elif operator == "not_contains":
            mask = ~text.str.contains(value, case=False, na=False, regex=False)
        elif operator == "starts_with":
            mask = text.str.lower().str.startswith(value.lower(), na=False)
        else:
            mask = text.str.lower().str.endswith(value.lower(), na=False)

        return df[mask]

    # Comparison operators
    if is_numeric_dtype(series):
        try:
            comparison_value = pd.to_numeric(value)
        except (TypeError, ValueError) as exc:
            raise ToolProcessingError("Please enter a valid number.") from exc
    elif is_datetime64_any_dtype(series):
        try:
            comparison_value = pd.to_datetime(value)
        except (TypeError, ValueError) as exc:
            raise ToolProcessingError("Please enter a valid date.") from exc
    else:
        comparison_value = str(value)

    if operator == "equals":
        mask = series == comparison_value
    elif operator == "not_equals":
        mask = series != comparison_value
    elif operator == "greater_than":
        mask = series > comparison_value
    elif operator == "less_than":
        mask = series < comparison_value
    elif operator == "greater_or_equal":
        mask = series >= comparison_value
    else:
        mask = series <= comparison_value

    return df[mask]


_TYPE_CASTERS = {
    "text": lambda s: s.astype("string"),
    "integer": lambda s: pd.to_numeric(s, errors="raise").astype("Int64"),
    "decimal": lambda s: pd.to_numeric(s, errors="raise").astype("float64"),
    "boolean": lambda s: s.astype("string").str.strip().str.lower().map(
        {"true": True, "1": True, "yes": True, "false": False, "0": False, "no": False}
    ),
    "date": lambda s: pd.to_datetime(s, errors="raise"),
}


def change_column_type(df: pd.DataFrame, column: str, new_type: str) -> pd.DataFrame:
    if column not in df.columns:
        raise ToolProcessingError(f"Unknown column '{column}'.")

    caster = _TYPE_CASTERS.get(new_type)
    if caster is None:
        raise ToolProcessingError("Unknown target type.")

    result = df.copy()
    try:
        result[column] = caster(result[column])
    except Exception as exc:  # noqa: BLE001
        raise ToolProcessingError(
            f"Couldn't convert '{column}' to {new_type}. "
            "Some values may not be compatible with that type."
        ) from exc

    if new_type == "boolean" and result[column].isna().any() and not df[column].isna().any():
        raise ToolProcessingError(
            f"Couldn't convert '{column}' to boolean. "
            "Expected values like true/false, yes/no, or 1/0."
        )

    return result


def split_column(
    df: pd.DataFrame,
    column: str,
    delimiter: str,
    max_splits: int = 4,
) -> pd.DataFrame:
    if column not in df.columns:
        raise ToolProcessingError(f"Unknown column '{column}'.")
    if not delimiter:
        raise ToolProcessingError("Please enter a delimiter to split on.")

    result = df.copy()
    parts = result[column].astype("string").str.split(delimiter, n=max_splits, expand=True)
    parts.columns = [f"{column}_{i + 1}" for i in range(parts.shape[1])]

    insert_at = result.columns.get_loc(column) + 1
    for offset, new_col in enumerate(parts.columns):
        result.insert(insert_at + offset, new_col, parts[new_col])

    return result
