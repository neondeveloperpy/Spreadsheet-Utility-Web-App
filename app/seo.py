"""Small helpers that build schema.org JSON-LD dictionaries.

Pages pass the results to `Layout(schema=[...])`.
"""
from __future__ import annotations

from app import config


def _abs(path: str) -> str:
    return f"{config.SITE_URL}{path if path.startswith('/') else '/' + path}"


def website_schema() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": config.APP_NAME,
        "url": _abs("/"),
        "description": config.DEFAULT_DESCRIPTION,
    }


def software_schema(name: str, description: str, path: str, category: str = "BusinessApplication") -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": name,
        "description": description,
        "url": _abs(path),
        "applicationCategory": category,
        "operatingSystem": "Any (web browser)",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }


def breadcrumb_schema(items: list[tuple[str, str]]) -> dict:
    """`items` is an ordered list of (name, path) from the home page down."""
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": _abs(path)}
            for i, (name, path) in enumerate(items, start=1)
        ],
    }


def faq_schema(faqs: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }


def howto_schema(name: str, steps: list[str]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": name,
        "step": [
            {"@type": "HowToStep", "position": i, "text": text}
            for i, text in enumerate(steps, start=1)
        ],
    }
