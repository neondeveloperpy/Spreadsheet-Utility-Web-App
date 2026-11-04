from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype

from app import config
from app.core.exceptions import ToolProcessingError

CHART_TYPES = ["bar", "line", "pie", "doughnut", "scatter", "histogram"]
AGGREGATIONS = ["sum", "average", "count", "min", "max"]


@dataclass
class ChartData:
    chart_type: str
    labels: list[str] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    points: list[dict] = field(default_factory=list)  # for scatter: [{"x":..,"y":..}]
    x_label: str = ""
    y_label: str = ""
    truncated: bool = False


def _aggregate(series: pd.Series, method: str) -> float:
    if method == "sum":
        return float(series.sum())
    if method == "average":
        return float(series.mean())
    if method == "count":
        return float(series.count())
    if method == "min":
        return float(series.min())
    if method == "max":
        return float(series.max())
    raise ToolProcessingError("Unknown aggregation method.")


def build_chart_data(
    df: pd.DataFrame,
    chart_type: str,
    x_column: str,
    y_column: str | None,
    aggregation: str,
) -> ChartData:
    if chart_type not in CHART_TYPES:
        raise ToolProcessingError("Unknown chart type.")

    if x_column not in df.columns:
        raise ToolProcessingError(f"Unknown column '{x_column}'.")

    if chart_type == "histogram":
        series = pd.to_numeric(df[x_column], errors="coerce").dropna()
        if series.empty:
            raise ToolProcessingError(f"'{x_column}' has no numeric values to plot.")

        counts, edges = np.histogram(series, bins=min(20, max(5, int(len(series) ** 0.5))))
        labels = [f"{edges[i]:,.2f} – {edges[i + 1]:,.2f}" for i in range(len(edges) - 1)]
        return ChartData(
            chart_type="bar",
            labels=labels,
            values=[int(c) for c in counts],
            x_label=x_column,
            y_label="Count",
        )

    if chart_type == "scatter":
        if not y_column or y_column not in df.columns:
            raise ToolProcessingError("Please choose a Y-axis column for a scatter plot.")

        xs = pd.to_numeric(df[x_column], errors="coerce")
        ys = pd.to_numeric(df[y_column], errors="coerce")
        pairs = pd.DataFrame({"x": xs, "y": ys}).dropna()

        if pairs.empty:
            raise ToolProcessingError("Both columns need numeric values for a scatter plot.")

        truncated = len(pairs) > config.CHART_MAX_POINTS
        if truncated:
            pairs = pairs.sample(config.CHART_MAX_POINTS, random_state=42)

        return ChartData(
            chart_type="scatter",
            points=[{"x": float(r.x), "y": float(r.y)} for r in pairs.itertuples()],
            x_label=x_column,
            y_label=y_column,
            truncated=truncated,
        )

    # bar / line / pie / doughnut: aggregate y by x
    if not y_column or y_column not in df.columns:
        raise ToolProcessingError("Please choose a value column to aggregate.")

    if aggregation not in AGGREGATIONS:
        raise ToolProcessingError("Unknown aggregation method.")

    if aggregation != "count" and not is_numeric_dtype(pd.to_numeric(df[y_column], errors="coerce")):
        raise ToolProcessingError(f"'{y_column}' doesn't look numeric enough for {aggregation}.")

    working = df[[x_column, y_column]].copy()
    if aggregation != "count":
        working[y_column] = pd.to_numeric(working[y_column], errors="coerce")

    grouped = working.groupby(x_column, dropna=False)[y_column]
    aggregated = grouped.agg(
        "sum" if aggregation == "sum" else
        "mean" if aggregation == "average" else
        "count" if aggregation == "count" else
        "min" if aggregation == "min" else
        "max"
    ).sort_values(ascending=False)

    truncated = len(aggregated) > config.CHART_MAX_CATEGORIES
    aggregated = aggregated.head(config.CHART_MAX_CATEGORIES)

    return ChartData(
        chart_type=chart_type,
        labels=[str(i) for i in aggregated.index],
        values=[round(float(v), 4) for v in aggregated.values],
        x_label=x_column,
        y_label=f"{aggregation.title()} of {y_column}",
        truncated=truncated,
    )
