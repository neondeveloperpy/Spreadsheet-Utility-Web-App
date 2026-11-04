"""
The Tool Registry.

Every spreadsheet operation in TabulaFlow is a `BaseTool` subclass
registered here. The dynamic routes in `app.routes.tools` know nothing
about individual tools -- they only call into this interface, which is
what lets adding a new tool be a matter of writing one small file instead
of copy-pasting a whole route module (as the previous version of this app
did nine times over).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Optional

import pandas as pd

from app.core.exceptions import ToolProcessingError
from app.core.session_store import DatasetRecord


@dataclass
class ToolContext:
    """Everything a tool needs to render controls or process data."""
    token: str
    record: DatasetRecord
    df: pd.DataFrame


class BaseTool(ABC):
    """Base class for every TabulaFlow tool.

    Subclasses must set the metadata class attributes and implement
    `process`. `render_controls` is optional -- tools that need no extra
    input (e.g. "Remove Duplicates") can skip it entirely and the
    workspace will render a plain "Apply" button.
    """

    slug: str
    title: str
    description: str
    icon: str
    category: str
    accept: str = ".csv,.xlsx,.xls,.tsv"
    apply_button_label: str = "Apply"

    # Set to an extension like ".xlsx" for tools that always convert to a
    # fixed output format (e.g. CSV -> Excel). Otherwise the input's
    # extension is preserved.
    forced_output_extension: Optional[str] = None

    # Analysis-only tools (e.g. Visualize) don't produce a downloadable
    # dataset -- they render a result view instead. See `render_analysis`.
    produces_dataset: bool = True

    def render_controls(self, ctx: ToolContext):
        """Return extra FastHTML form fields for the apply form, or None."""
        return None

    def process(self, df: pd.DataFrame, form: dict) -> pd.DataFrame:
        """Perform the transformation. Implementations should raise
        `ToolProcessingError` (with a friendly message) on invalid input
        rather than letting a raw exception escape.
        """
        raise NotImplementedError

    def render_analysis(self, ctx: ToolContext, form: dict):
        """For `produces_dataset = False` tools: render the result view
        (e.g. a chart) instead of a transformed dataframe.
        """
        raise NotImplementedError

    def output_extension(self, ctx: ToolContext) -> str:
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
        for tool in self._tools.values():
            if tool.category not in seen:
                seen.append(tool.category)
        return seen

    def by_category(self) -> dict[str, list[BaseTool]]:
        grouped: dict[str, list[BaseTool]] = {}
        for tool in self._tools.values():
            grouped.setdefault(tool.category, []).append(tool)
        return grouped


registry = ToolRegistry()


def tool(cls: Callable[[], BaseTool]):
    """Class decorator: instantiate and register a BaseTool subclass.

    Usage:
        @tool
        class RemoveDuplicatesTool(BaseTool):
            slug = "remove-duplicates"
            ...
    """
    instance = cls()
    registry.register(instance)
    return cls
