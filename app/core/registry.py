"""
The Tool Registry.

Every operation in TabulaFlow is a `BaseTool` subclass registered here via
`@tool`. Standard spreadsheet utilities override `process(df, form)`.
Document/accounting services follow the `parse -> normalize -> export`
pipeline (with optional reconciliation validation before download).
"""
from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

import pandas as pd

from app.core.exceptions import ToolProcessingError
from app.core.session_store import DatasetRecord
from app.dataframes.io import load_dataframe


@dataclass
class ToolContext:
    """Everything a tool needs to render controls or process data."""
    token: str
    record: DatasetRecord
    df: pd.DataFrame
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ReconciliationCheck:
    """One line in a pre-download validation / reconciliation report."""
    label: str
    passed: bool
    expected: str
    actual: str
    difference: str = "0.00"
    severity: str = "pass"  # "pass" | "warn" | "fail"
    note: str = ""


@dataclass
class ReconciliationReport:
    """Full validation report shown before offering downloads."""
    passed: bool
    summary: str
    checks: list[ReconciliationCheck] = field(default_factory=list)
    metrics: dict[str, str] = field(default_factory=dict)
    allow_download: bool = True


@dataclass
class ExportResult:
    """Result returned by a service tool's `export` step."""
    output_path: Path
    output_extension: str
    download_filename: str
    preview_df: pd.DataFrame
    reconciliation: Optional[ReconciliationReport] = None
    toast_message: str = "Done! Your file is ready to download."
    extra_summary: dict[str, Any] = field(default_factory=dict)


class BaseTool(ABC):
    """Base class for every TabulaFlow tool."""

    slug: str
    title: str
    description: str
    icon: str
    category: str
    accept: str = ".csv,.xlsx,.xls,.tsv"
    apply_button_label: str = "Apply"

    forced_output_extension: Optional[str] = None
    produces_dataset: bool = True
    # Service tools implement parse -> normalize -> export with custom
    # reconciliation/export formats (e.g. QBO CSV, Xero CSV, ZIP of PDFs).
    is_service_tool: bool = False

    def parse(self, record: DatasetRecord, form: dict | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
        """Parse raw uploaded file into a raw DataFrame plus metadata."""
        df = load_dataframe(record.path, record.extension)
        return df, {}

    def normalize(
        self,
        df: pd.DataFrame,
        form: dict | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        """Normalize parsed DataFrame into the tool's working schema."""
        return df, dict(metadata or {})

    def export(
        self,
        df: pd.DataFrame,
        form: dict,
        out_path: Path,
        ctx: ToolContext,
    ) -> ExportResult:
        """Export normalized data to `out_path` and return an ExportResult."""
        raise NotImplementedError

    def render_controls(self, ctx: ToolContext):
        """Return extra FastHTML form fields for the apply form, or None."""
        return None

    def render_reconciliation(self, ctx: ToolContext, form: dict | None = None):
        """Optional live validation card rendered inside the workspace."""
        return None

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        """Perform a standard DataFrame transformation."""
        raise NotImplementedError

    def render_analysis(self, ctx: ToolContext, form: dict):
        """For `produces_dataset = False` tools: render the result view."""
        raise NotImplementedError

    def output_extension(self, ctx: ToolContext, form: dict | None = None) -> str:
        return self.forced_output_extension or ctx.record.extension

    @property
    def operation_name(self) -> str:
        return self.slug.replace("-", "_")

    @property
    def href(self) -> str:
        return f"/tool/{self.slug}"


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> BaseTool:
        if tool.slug in self._tools:
            raise ValueError(f"Duplicate tool slug: {tool.slug}")
        self._tools[tool.slug] = tool
        return tool

    def get(self, slug: str) -> Optional[BaseTool]:
        return self._tools.get(slug)

    def all(self) -> list[BaseTool]:
        return list(self._tools.values())

    def categories(self) -> list[str]:
        seen: list[str] = []
        for t in self._tools.values():
            if t.category not in seen:
                seen.append(t.category)
        return seen

    def by_category(self) -> dict[str, list[BaseTool]]:
        grouped: dict[str, list[BaseTool]] = {}
        for t in self._tools.values():
            grouped.setdefault(t.category, []).append(t)
        return grouped


registry = ToolRegistry()


def tool(cls: Callable[[], BaseTool]):
    """Class decorator: instantiate and register a BaseTool subclass."""
    instance = cls()
    registry.register(instance)
    return cls
