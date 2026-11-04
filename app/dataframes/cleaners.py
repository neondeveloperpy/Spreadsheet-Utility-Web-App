"""Pure, validation-first pandas cleaning functions.

Every function here takes a DataFrame (and plain arguments) and returns a
new DataFrame. They raise `ToolProcessingError` with a friendly message on
bad input instead of letting a raw pandas/KeyError bubble up to the user.
"""
from __future__ import annotations

import re

import pandas as pd

from app.core.exceptions import ToolProcessingError


def remove_duplicate_rows(df: pd.DataFrame, subset: list[str] | None = None) -> pd.DataFrame:
    if subset:
        missing = [c for c in subset if c not in df.columns]
        if missing:
            raise ToolProcessingError(f"Unknown column(s): {', '.join(missing)}")
    return df.drop_duplicates(subset=subset)


def remove_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df.dropna(how="all")


def remove_empty_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.dropna(axis=1, how="all")


def trim_whitespace(df: pd.DataFrame) -> pd.DataFrame:
    return df.apply(
        lambda col: col.str.strip() if col.dtype == "object" else col
    )


def fill_missing_values(
    df: pd.DataFrame,
    column: str,
    strategy: str,
    custom_value: str | None = None,
) -> pd.DataFrame:
    if column not in df.columns:
        raise ToolProcessingError(f"Unknown column '{column}'.")

    result = df.copy()
    series = result[column]

    if strategy == "drop_rows":
        return result[series.notna()]

    if strategy == "custom":
        if custom_value is None or custom_value == "":
            raise ToolProcessingError("Please enter a value to fill with.")
        result[column] = series.fillna(custom_value)
        return result

    numeric = pd.to_numeric(series, errors="coerce")
    if strategy == "mean":
        if numeric.notna().sum() == 0:
            raise ToolProcessingError(f"'{column}' has no numeric values to average.")
        result[column] = series.fillna(numeric.mean())
    elif strategy == "median":
        if numeric.notna().sum() == 0:
            raise ToolProcessingError(f"'{column}' has no numeric values to compute a median.")
        result[column] = series.fillna(numeric.median())
    elif strategy == "mode":
        mode = series.mode(dropna=True)
        if mode.empty:
            raise ToolProcessingError(f"'{column}' has no value that appears often enough for a mode.")
        result[column] = series.fillna(mode.iloc[0])
    else:
        raise ToolProcessingError("Unknown fill strategy.")

    return result


def find_and_replace(
    df: pd.DataFrame,
    column: str | None,
    find: str,
    replace: str,
    match_case: bool,
    whole_cell: bool,
) -> pd.DataFrame:
    if not find:
        raise ToolProcessingError("Please enter text to find.")

    result = df.copy()
    targets = [column] if column else [c for c in result.columns if result[c].dtype == "object"]

    for col in targets:
        if col not in result.columns:
            raise ToolProcessingError(f"Unknown column '{col}'.")

        text = result[col].astype("string")

        if whole_cell:
            if match_case:
                mask = text.eq(find) & text.notna()
            else:
                mask = text.str.casefold().eq(find.casefold()) & text.notna()
            result[col] = result[col].mask(mask, replace)
        else:
            if match_case:
                replaced = text.str.replace(find, replace, regex=False)
            else:
                pattern = re.compile(re.escape(find), re.IGNORECASE)
                replaced = text.str.replace(pattern, replace, regex=True)
            result[col] = replaced.where(text.notna(), result[col])

    return result
