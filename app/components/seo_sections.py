"""Reusable content blocks for SEO-rich pages (tool pages and landing pages)."""
from __future__ import annotations

from fasthtml.common import *


def seo_section(title: str, *body, id: str | None = None):
    return Div(
        H2(title, cls="text-2xl font-bold text-slate-900 mb-4"),
        *[b for b in body if b is not None],
        cls="py-6",
        **({"id": id} if id else {}),
    )


def seo_table(headers: list[str], rows: list[tuple]):
    return Div(
        Table(
            Thead(
                Tr(*[Th(h, cls="text-left text-sm font-bold text-night px-4 py-2.5") for h in headers]),
                cls="bg-slate-50",
            ),
            Tbody(
                *[
                    Tr(*[Td(cell, cls="px-4 py-3 text-sm text-slate-700 align-top") for cell in row], cls="border-t border-slate-100")
                    for row in rows
                ]
            ),
            cls="w-full",
        ),
        cls="bg-white border border-slate-200 rounded-xl overflow-x-auto",
    )


def seo_steps(steps: list[str]):
    return Ol(
        *[Li(step, cls="pl-1") for step in steps],
        cls="list-decimal list-inside space-y-2 text-sm text-slate-700 leading-relaxed",
    )


def seo_faqs(faqs: list[tuple[str, str]]):
    return Div(
        *[
            Details(
                Summary(q, cls="cursor-pointer font-semibold text-slate-900 text-sm"),
                P(a, cls="mt-2 text-sm text-slate-600 leading-relaxed"),
                cls="bg-white border border-slate-200 rounded-xl px-5 py-4",
            )
            for q, a in faqs
        ],
        cls="space-y-3",
    )


def seo_link_grid(links: list[tuple[str, str]]):
    """`links` is a list of (label, href)."""
    return Div(
        *[
            A(
                label,
                href=href,
                cls="block border border-slate-200 bg-white hover:border-blue-300 rounded-lg px-4 py-3 text-sm font-medium text-slate-800",
            )
            for label, href in links
        ],
        cls="grid grid-cols-1 sm:grid-cols-2 gap-3",
    )
