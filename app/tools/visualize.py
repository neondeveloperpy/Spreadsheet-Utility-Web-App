from fasthtml.common import *

from app.components.charts import ChartWidget
from app.components.form_fields import ColumnSelect, FormGrid, SelectField
from app.components.tool_forms import ToolApplyForm
from app.components.tool_controls import ToolControls
from app.core.registry import BaseTool, ToolContext, tool
from app.dataframes.charting import AGGREGATIONS, CHART_TYPES, build_chart_data

_CHART_TYPE_LABELS = {
    "bar": "Bar chart",
    "line": "Line chart",
    "pie": "Pie chart",
    "doughnut": "Doughnut chart",
    "scatter": "Scatter plot",
    "histogram": "Histogram",
}
_AGG_LABELS = {
    "sum": "Sum",
    "average": "Average",
    "count": "Count",
    "min": "Minimum",
    "max": "Maximum",
}


@tool
class VisualizeTool(BaseTool):
    slug = "visualize"
    title = "Visualize"
    description = "Turn a column (or two) into a bar, line, pie, scatter, or histogram chart."
    icon = "📈"
    category = "Analyze"
    apply_button_label = "Build Chart"
    produces_dataset = False

    def render_controls(self, ctx: ToolContext, selected: dict | None = None):
        selected = selected or {}
        columns = list(ctx.df.columns)

        return ToolControls(
            H3("Chart settings", cls="text-lg font-semibold text-slate-900"),
            ToolApplyForm(
                self,
                ctx.token,
                FormGrid(
                    SelectField(
                        [(k, _CHART_TYPE_LABELS[k]) for k in CHART_TYPES],
                        "chart_type",
                        "Chart type",
                        selected=selected.get("chart_type", "bar"),
                    ),
                    ColumnSelect(columns, "x_column", "X axis / category", selected=selected.get("x_column")),
                    ColumnSelect(
                        columns, "y_column", "Y axis / value (optional for histogram)",
                        selected=selected.get("y_column"), include_blank=True,
                    ),
                    SelectField(
                        [(k, _AGG_LABELS[k]) for k in AGGREGATIONS],
                        "aggregation",
                        "Aggregation",
                        selected=selected.get("aggregation", "sum"),
                    ),
                    cols=4,
                ),
            ),
        )

    def render_analysis(self, ctx: ToolContext, form: dict):
        chart_type = form.get("chart_type", "bar")
        x_column = form.get("x_column", "")
        y_column = form.get("y_column") or None
        aggregation = form.get("aggregation", "sum")

        chart_data = build_chart_data(ctx.df, chart_type, x_column, y_column, aggregation)

        return Div(
            self.render_controls(
                ctx,
                selected={
                    "chart_type": chart_type,
                    "x_column": x_column,
                    "y_column": y_column,
                    "aggregation": aggregation,
                },
            ),
            ChartWidget(chart_data),
            cls="space-y-6",
        )
