from __future__ import annotations

import json
import uuid

from fasthtml.common import *

from app.dataframes.charting import ChartData

_PALETTE = [
    "#2563eb", "#0ea5e9", "#8b5cf6", "#f59e0b", "#10b981",
    "#ef4444", "#ec4899", "#14b8a6", "#f97316", "#6366f1",
]


def _safe_json(data) -> str:
    """json.dumps, hardened against a stray `</script>` in the payload."""
    return json.dumps(data).replace("</", "<\\/")


def ChartWidget(chart: ChartData):
    canvas_id = f"chart-{uuid.uuid4().hex[:8]}"

    if chart.chart_type == "scatter":
        config_dict = {
            "type": "scatter",
            "data": {
                "datasets": [{
                    "label": f"{chart.y_label} vs {chart.x_label}",
                    "data": chart.points,
                    "backgroundColor": _PALETTE[0],
                }]
            },
            "options": {
                "responsive": True,
                "scales": {
                    "x": {"title": {"display": True, "text": chart.x_label}},
                    "y": {"title": {"display": True, "text": chart.y_label}},
                },
            },
        }
    elif chart.chart_type in {"pie", "doughnut"}:
        config_dict = {
            "type": chart.chart_type,
            "data": {
                "labels": chart.labels,
                "datasets": [{
                    "data": chart.values,
                    "backgroundColor": [_PALETTE[i % len(_PALETTE)] for i in range(len(chart.labels))],
                }],
            },
            "options": {"responsive": True},
        }
    else:
        config_dict = {
            "type": chart.chart_type,
            "data": {
                "labels": chart.labels,
                "datasets": [{
                    "label": chart.y_label,
                    "data": chart.values,
                    "backgroundColor": _PALETTE[0],
                    "borderColor": _PALETTE[0],
                    "borderRadius": 6,
                    "tension": 0.3,
                }],
            },
            "options": {
                "responsive": True,
                "plugins": {"legend": {"display": False}},
                "scales": {
                    "x": {"title": {"display": True, "text": chart.x_label}},
                    "y": {"title": {"display": True, "text": chart.y_label}, "beginAtZero": True},
                },
            },
        }

    script = f"""
    (function() {{
        var ctx = document.getElementById("{canvas_id}");
        if (!ctx) return;
        if (ctx._chartInstance) {{ ctx._chartInstance.destroy(); }}
        ctx._chartInstance = new Chart(ctx, {_safe_json(config_dict)});
    }})();
    """

    truncation_note = None
    if chart.truncated:
        truncation_note = P(
            "Showing a subset of the data to keep the chart readable.",
            cls="text-xs text-slate-400 mt-2",
        )

    return Div(
        Div(Canvas(id=canvas_id), cls="relative h-96"),
        truncation_note,
        Script(script),
        cls="bg-white border border-slate-200 rounded-xl p-5 shadow-sm",
        id="chart-container",
    )
