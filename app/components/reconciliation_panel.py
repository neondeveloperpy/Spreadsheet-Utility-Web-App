from fasthtml.common import *

from app.core.registry import ReconciliationReport


def _status_badge(severity: str, passed: bool):
    if severity == "pass" or passed:
        return Span("PASS", cls="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800")
    if severity == "warn":
        return Span("NOTE", cls="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800")
    return Span("MISMATCH", cls="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-800")


def ReconciliationPanel(report: ReconciliationReport, *, title: str = "Reconciliation Check"):
    border_cls = "border-emerald-200 bg-emerald-50/40" if report.passed else "border-amber-300 bg-amber-50/40"
    header_badge = (
        Span("✓ Verified & Balanced", cls="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800")
        if report.passed
        else Span("⚠ Review Discrepancy", cls="px-2.5 py-1 rounded-full text-xs font-semibold bg-red-100 text-red-800")
    )

    metric_cards = [
        Div(
            P(k, cls="text-xs font-semibold text-slate-500"),
            P(v, cls="text-base font-bold text-slate-900 mt-0.5"),
            cls="bg-white border border-slate-200 rounded-lg px-3.5 py-2.5",
        )
        for k, v in report.metrics.items()
    ]

    check_rows = []
    for chk in report.checks:
        check_rows.append(
            Tr(
                Td(
                    Div(chk.label, cls="font-medium text-slate-900"),
                    Div(chk.note, cls="text-xs text-slate-500 mt-0.5") if chk.note else None,
                    cls="px-4 py-2.5",
                ),
                Td(chk.expected, cls="px-4 py-2.5 text-right font-mono text-slate-700 whitespace-nowrap"),
                Td(chk.actual, cls="px-4 py-2.5 text-right font-mono text-slate-700 whitespace-nowrap"),
                Td(chk.difference, cls="px-4 py-2.5 text-right font-mono text-slate-700 whitespace-nowrap"),
                Td(_status_badge(chk.severity, chk.passed), cls="px-4 py-2.5 text-right whitespace-nowrap"),
                cls="border-t border-slate-200/80 bg-white",
            )
        )

    return Div(
        Div(
            Div(
                H3(title, cls="text-lg font-semibold text-slate-900"),
                P(report.summary, cls="text-sm text-slate-600 mt-0.5"),
            ),
            header_badge,
            cls="flex flex-wrap items-start justify-between gap-3",
        ),
        Div(*metric_cards, cls="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 mt-4") if metric_cards else None,
        Div(
            Table(
                Thead(
                    Tr(
                        Th("Check", cls="px-4 py-2 text-left text-xs font-semibold text-slate-500 uppercase"),
                        Th("Expected", cls="px-4 py-2 text-right text-xs font-semibold text-slate-500 uppercase"),
                        Th("Actual", cls="px-4 py-2 text-right text-xs font-semibold text-slate-500 uppercase"),
                        Th("Diff", cls="px-4 py-2 text-right text-xs font-semibold text-slate-500 uppercase"),
                        Th("Status", cls="px-4 py-2 text-right text-xs font-semibold text-slate-500 uppercase"),
                        cls="bg-slate-50",
                    )
                ),
                Tbody(*check_rows),
                cls="w-full text-sm",
            ),
            cls="overflow-x-auto border border-slate-200 rounded-lg mt-4",
        ),
        cls=f"border rounded-xl p-5 shadow-sm {border_cls}",
    )
