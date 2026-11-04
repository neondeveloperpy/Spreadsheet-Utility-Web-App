from fasthtml.common import *


def ColumnSelect(columns, name, label, selected=None, include_blank=False, blank_label="— choose a column —"):
    options = []
    if include_blank:
        options.append(Option(blank_label, value="", selected=selected in (None, "")))

    for column in columns:
        col_str = str(column)
        options.append(Option(col_str, value=col_str, selected=(col_str == str(selected))))

    return Div(
        Label(label, cls="text-sm font-medium text-slate-700"),
        Select(*options, name=name, cls="form-select"),
        cls="space-y-1.5",
    )


def SelectField(options: list[tuple], name, label, selected=None):
    rendered = [
        Option(opt_label, value=value, selected=(value == selected))
        for value, opt_label in options
    ]
    return Div(
        Label(label, cls="text-sm font-medium text-slate-700"),
        Select(*rendered, name=name, cls="form-select"),
        cls="space-y-1.5",
    )


def TextField(name, label, placeholder="", value="", type="text"):
    return Div(
        Label(label, cls="text-sm font-medium text-slate-700"),
        Input(type=type, name=name, placeholder=placeholder, value=value, cls="form-input"),
        cls="space-y-1.5",
    )


def CheckboxField(name, label, checked=False):
    return Label(
        Input(type="checkbox", name=name, checked=checked, value="on", cls="form-checkbox"),
        Span(label, cls="text-sm text-slate-700"),
        cls="flex items-center gap-2",
    )


def FormGrid(*fields, cols=2):
    col_cls = {1: "md:grid-cols-1", 2: "md:grid-cols-2", 3: "md:grid-cols-3", 4: "md:grid-cols-4"}
    return Div(*fields, cls=f"grid grid-cols-1 {col_cls.get(cols, 'md:grid-cols-2')} gap-4")
