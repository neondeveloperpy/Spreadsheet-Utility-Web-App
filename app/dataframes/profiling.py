"""Compute the statistics shown in the automatic Data Summary drawer."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype


@dataclass
class ColumnProfile:
    name: str
    dtype_label: str
    missing_count: int
    missing_pct: float
    distinct_count: int
    # numeric-only
    mean: float | None = None
    median: float | None = None
    min: float | None = None
    max: float | None = None
    std: float | None = None
    # categorical-only
    top_value: str | None = None
    top_freq: int | None = None


@dataclass
class DatasetProfile:
    rows: int
    columns: int
    memory_bytes: int
    duplicate_rows: int
    columns_profile: list[ColumnProfile]


def dtype_label(series: pd.Series) -> str:
    if is_bool_dtype(series):
        return "BOOL"
    if is_datetime64_any_dtype(series):
        return "DATE"
    if is_numeric_dtype(series):
        return "FLOAT" if str(series.dtype).startswith("float") else "INT"
    return "TEXT"


def profile_dataframe(df: pd.DataFrame) -> DatasetProfile:
    total_rows = len(df)
    columns_profile: list[ColumnProfile] = []

    for name in df.columns:
        series = df[name]
        missing = int(series.isna().sum())
        label = dtype_label(series)

        profile = ColumnProfile(
            name=str(name),
            dtype_label=label,
            missing_count=missing,
            missing_pct=(missing / total_rows * 100) if total_rows else 0.0,
            distinct_count=int(series.nunique(dropna=True)),
        )

        if label in {"INT", "FLOAT"}:
            numeric = pd.to_numeric(series, errors="coerce")
            if numeric.notna().any():
                profile.mean = float(numeric.mean())
                profile.median = float(numeric.median())
                profile.min = float(numeric.min())
                profile.max = float(numeric.max())
                profile.std = float(numeric.std()) if total_rows > 1 else 0.0
        else:
            non_null = series.dropna()
            if not non_null.empty:
                counts = non_null.astype(str).value_counts()
                if not counts.empty:
                    profile.top_value = str(counts.index[0])
                    profile.top_freq = int(counts.iloc[0])

        columns_profile.append(profile)

    return DatasetProfile(
        rows=total_rows,
        columns=len(df.columns),
        memory_bytes=int(df.memory_usage(deep=True).sum()),
        duplicate_rows=int(df.duplicated().sum()),
        columns_profile=columns_profile,
    )
