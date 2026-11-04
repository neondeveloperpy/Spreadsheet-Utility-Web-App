from fasthtml.common import *

from app.core.security import format_size
from app.dataframes.profiling import DatasetProfile


def _stat_card(label, value):
    return Div(
        P(label, cls="text-xs uppercase tracking-wide text-slate-400"),
        P(value, cls="text-lg font-semibold text-slate-900 mt-0.5"),
        cls="bg-slate-50 rounded-lg px-4 py-3",
    )


def _column_row(col):
    numeric_bits = None
    if col.mean is not None:
        numeric_bits = (
            f"mean {col.mean:,.2f} · median {col.median:,.2f} · "
            f"min {col.min:,.2f} · max {col.max:,.2f}"
        )
    elif col.top_value is not None:
        numeric_bits = f"top: \"{col.top_value}\" ({col.top_freq:,}×)"

    return Tr(
        Td(col.name, cls="px-3 py-2 font-medium text-slate-800 whitespace-nowrap"),
        Td(col.dtype_label, cls="px-3 py-2 text-slate-500"),
        Td(f"{col.missing_pct:.1f}%", cls="px-3 py-2 text-slate-500"),
        Td(f"{col.distinct_count:,}", cls="px-3 py-2 text-slate-500"),
        Td(numeric_bits or "—", cls="px-3 py-2 text-slate-500 whitespace-nowrap"),
        cls="border-t border-slate-100",
    )


def SummaryDrawer(profile: DatasetProfile, open: bool = False):
    stats = Div(
        _stat_card("Rows", f"{profile.rows:,}"),
        _stat_card("Columns", f"{profile.columns:,}"),
        _stat_card("Memory", format_size(profile.memory_bytes)),
        _stat_card("Duplicate rows", f"{profile.duplicate_rows:,}"),
        cls="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4",
    )

    table = Div(
        Table(
            Thead(
                Tr(
                    Th("Column", cls="px-3 py-2 text-left text-xs font-semibold text-slate-500"),
                    Th("Type", cls="px-3 py-2 text-left text-xs font-semibold text-slate-500"),
                    Th("Missing", cls="px-3 py-2 text-left text-xs font-semibold text-slate-500"),
                    Th("Distinct", cls="px-3 py-2 text-left text-xs font-semibold text-slate-500"),
                    Th("Details", cls="px-3 py-2 text-left text-xs font-semibold text-slate-500"),
                )
            ),
            Tbody(*[_column_row(c) for c in profile.columns_profile]),
            cls="w-full text-sm",
        ),
        cls="overflow-auto max-h-72 border border-slate-100 rounded-lg",
    )

    return Details(
        Summary(
            "📊 Data Summary",
            cls="cursor-pointer font-semibold text-slate-900 select-none",
        ),
        Div(stats, table, cls="mt-4"),
        open=open,
        cls="bg-white border border-slate-200 rounded-xl p-5 shadow-sm",
    )
