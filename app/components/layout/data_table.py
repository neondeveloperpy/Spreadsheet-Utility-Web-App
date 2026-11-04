from fasthtml.common import *

from app import config
from app.dataframes.profiling import dtype_label

_BADGE_STYLES = {
    "INT": "bg-blue-50 text-blue-700",
    "FLOAT": "bg-cyan-50 text-cyan-700",
    "TEXT": "bg-slate-100 text-slate-600",
    "DATE": "bg-purple-50 text-purple-700",
    "BOOL": "bg-amber-50 text-amber-700",
}


def _type_badge(label: str):
    style = _BADGE_STYLES.get(label, "bg-slate-100 text-slate-600")
    return Span(label, cls=f"text-[10px] font-semibold px-1.5 py-0.5 rounded {style}")


def DataTable(df, max_rows: int = None, table_id: str = "datatable-preview"):
    max_rows = max_rows or config.PREVIEW_ROWS

    header_cells = []
    for column in df.columns:
        label = dtype_label(df[column])
        header_cells.append(
            Th(
                Div(
                    Span(str(column), cls="truncate max-w-[180px]"),
                    _type_badge(label),
                    cls="flex items-center gap-2",
                ),
                cls="px-4 py-2 text-left font-semibold text-slate-700 bg-slate-50 sticky top-0 whitespace-nowrap",
            )
        )

    body_rows = []
    for _, row in df.head(max_rows).iterrows():
        cells = []
        for value in row:
            is_null = value is None or (isinstance(value, float) and value != value)
            cells.append(
                Td(
                    "—" if is_null else str(value),
                    cls=(
                        "px-4 py-2 border-t border-slate-100 whitespace-nowrap "
                        + ("text-slate-300 italic" if is_null else "text-slate-700")
                    ),
                )
            )
        body_rows.append(Tr(*cells, cls="hover:bg-slate-50/60"))

    footer_note = None
    if len(df) > max_rows:
        footer_note = P(
            f"Showing {max_rows:,} of {len(df):,} rows.",
            cls="text-xs text-slate-400 px-4 py-2 border-t border-slate-100",
        )

    return Div(
        Div(
            Table(
                Thead(Tr(*header_cells)),
                Tbody(*body_rows),
                cls="w-full text-sm",
            ),
            cls="overflow-auto max-h-[420px]",
        ),
        footer_note,
        cls="overflow-hidden border border-slate-200 rounded-xl",
        id=table_id,
    )
