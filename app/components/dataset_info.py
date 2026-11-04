from fasthtml.common import *

from app.core.security import format_size


def _badge(label):
    return Span(
        label,
        cls="bg-slate-100 text-slate-700 text-sm px-3 py-1 rounded-full",
    )


def DatasetInfo(filename, rows, columns, size_bytes, duplicate_rows=None):
    badges = [
        _badge(f"Rows: {rows:,}"),
        _badge(f"Columns: {columns:,}"),
        _badge(f"Size: {format_size(size_bytes)}"),
    ]
    if duplicate_rows:
        badges.append(
            Span(
                f"{duplicate_rows:,} duplicate row(s)",
                cls="bg-amber-50 text-amber-700 text-sm px-3 py-1 rounded-full",
            )
        )

    return Div(
        H3(filename, cls="text-lg font-semibold text-slate-900 truncate"),
        Div(*badges, cls="flex flex-wrap gap-2 mt-3"),
        cls="bg-white border border-slate-200 rounded-xl p-5 shadow-sm",
    )
