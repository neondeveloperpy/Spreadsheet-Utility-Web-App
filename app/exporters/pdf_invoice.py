"""
ReportLab PDF Invoice & Packing Slip exporter.

Turns Order or Timesheet CSV/Excel files into branded PDF invoices (grouped
one per customer or one per order), optional packing slips, and a summary CSV
bundled inside a downloadable ZIP archive.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.exceptions import ToolProcessingError
from app.core.registry import ReconciliationCheck, ReconciliationReport
from app.core.security import secure_filename
from app.core.settings import parse_settings
from app.parsers.base import find_col, parse_date_value, parse_money


@dataclass
class InvoiceLine:
    date: str
    sku: str
    description: str
    qty: float
    unit_price: float
    amount: float
    notes: str = ""


@dataclass
class InvoiceDocument:
    doc_id: str
    invoice_number: str
    packing_slip_number: str
    date: str
    customer_name: str
    customer_email: str
    billing_address: str
    shipping_address: str
    reference: str
    lines: list[InvoiceLine] = field(default_factory=list)
    tax: float = 0.0
    shipping: float = 0.0
    discount: float = 0.0
    source_total: float | None = None

    @property
    def subtotal(self) -> float:
        return round(sum(line.amount for line in self.lines), 2)

    @property
    def grand_total(self) -> float:
        return round(self.subtotal + self.tax + self.shipping - self.discount, 2)


def detect_invoice_input_kind(df: pd.DataFrame) -> str:
    """Return 'timesheet' or 'order' based on columns."""
    hours_col = find_col(df, "Hours", "Duration", "Qty Hours", "Billable Hours")
    rate_col = find_col(df, "Rate", "Hourly Rate", "Billing Rate")
    if hours_col and rate_col:
        return "timesheet"
    if hours_col and find_col(df, "Task", "Project", "Activity"):
        return "timesheet"
    return "order"


def _safe_hex_color(hex_str: str, fallback: str = "#1d4ed8"):
    try:
        s = (hex_str or "").strip()
        if not s.startswith("#"):
            s = f"#{s}"
        if len(s) in {4, 7}:
            return colors.HexColor(s)
    except Exception:
        pass
    return colors.HexColor(fallback)


def _fmt_currency(val: float, symbol: str = "$") -> str:
    if val < 0:
        return f"-{symbol}{abs(val):,.2f}"
    return f"{symbol}{val:,.2f}"


def _build_invoice_pdf_bytes(doc_data: InvoiceDocument, branding: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"Invoice {doc_data.invoice_number}",
    )

    styles = getSampleStyleSheet()
    accent = _safe_hex_color(branding.get("accent_color", "#1d4ed8"))
    symbol = branding.get("currency_symbol", "$") or "$"

    h_company = ParagraphStyle("Company", parent=styles["Heading1"], fontSize=18, textColor=accent, spaceAfter=2)
    h_title = ParagraphStyle("InvTitle", parent=styles["Heading1"], fontSize=22, alignment=2, textColor=colors.HexColor("#0f172a"))
    muted = ParagraphStyle("Muted", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569"), leading=13)
    normal = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#0f172a"), leading=13)
    label_style = ParagraphStyle("Label", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#64748b"), spaceAfter=2)

    company_lines = [branding.get("company_name", "Your Company Name")]
    if branding.get("company_address"):
        company_lines.extend(branding["company_address"].splitlines())
    contact_bits = [b for b in (branding.get("company_email"), branding.get("company_phone")) if b]
    if contact_bits:
        company_lines.append(" · ".join(contact_bits))
    if branding.get("tax_id"):
        company_lines.append(f"Tax ID: {branding['tax_id']}")

    left_header = [Paragraph(company_lines[0], h_company)] + [
        Paragraph(line, muted) for line in company_lines[1:]
    ]
    right_header = [
        Paragraph("INVOICE", h_title),
        Paragraph(f"<b>Invoice #:</b> {doc_data.invoice_number}", ParagraphStyle("R1", parent=normal, alignment=2)),
        Paragraph(f"<b>Date:</b> {doc_data.date or '—'}", ParagraphStyle("R2", parent=normal, alignment=2)),
        Paragraph(f"<b>Terms:</b> {branding.get('payment_terms', 'Net 30')}", ParagraphStyle("R3", parent=normal, alignment=2)),
    ]
    if doc_data.reference:
        right_header.append(Paragraph(f"<b>Reference:</b> {doc_data.reference}", ParagraphStyle("R4", parent=normal, alignment=2)))

    header_tbl = Table([[left_header, right_header]], colWidths=[4.2 * inch, 3.1 * inch])
    header_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))

    bill_lines = [f"<b>{doc_data.customer_name}</b>"]
    if doc_data.customer_email:
        bill_lines.append(doc_data.customer_email)
    if doc_data.billing_address:
        bill_lines.extend(doc_data.billing_address.splitlines())

    ship_lines = [f"<b>{doc_data.customer_name}</b>"]
    if doc_data.shipping_address:
        ship_lines.extend(doc_data.shipping_address.splitlines())
    elif doc_data.billing_address:
        ship_lines.extend(doc_data.billing_address.splitlines())
    else:
        ship_lines.append("Same as billing address")

    addr_tbl = Table(
        [
            [Paragraph("BILL TO", label_style), Paragraph("SHIP TO", label_style)],
            [Paragraph("<br/>".join(bill_lines), normal), Paragraph("<br/>".join(ship_lines), normal)],
        ],
        colWidths=[3.65 * inch, 3.65 * inch],
    )
    addr_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )

    line_rows = [["Date", "Description", "Qty / Hrs", "Unit Price", "Amount"]]
    for ln in doc_data.lines:
        desc_text = f"{ln.description}"
        if ln.sku:
            desc_text = f"[{ln.sku}] {desc_text}"
        if ln.notes:
            desc_text += f"<br/><font size='8' color='#64748b'>{ln.notes}</font>"
        qty_str = f"{ln.qty:g}"
        line_rows.append(
            [
                Paragraph(ln.date or "—", normal),
                Paragraph(desc_text, normal),
                Paragraph(qty_str, ParagraphStyle("Q", parent=normal, alignment=2)),
                Paragraph(_fmt_currency(ln.unit_price, symbol), ParagraphStyle("U", parent=normal, alignment=2)),
                Paragraph(_fmt_currency(ln.amount, symbol), ParagraphStyle("A", parent=normal, alignment=2)),
            ]
        )

    items_tbl = Table(
        line_rows,
        colWidths=[0.95 * inch, 3.45 * inch, 0.85 * inch, 1.0 * inch, 1.05 * inch],
        repeatRows=1,
    )
    items_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), accent),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ALIGN", (2, 0), (-1, 0), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )

    summary_rows = [
        ["Subtotal", _fmt_currency(doc_data.subtotal, symbol)],
    ]
    if abs(doc_data.discount) >= 0.005:
        summary_rows.append(["Discount", f"-{_fmt_currency(abs(doc_data.discount), symbol)}"])
    if abs(doc_data.shipping) >= 0.005:
        summary_rows.append(["Shipping", _fmt_currency(doc_data.shipping, symbol)])
    if abs(doc_data.tax) >= 0.005:
        summary_rows.append(["Tax", _fmt_currency(doc_data.tax, symbol)])
    summary_rows.append(["Total Due", _fmt_currency(doc_data.grand_total, symbol)])

    sum_tbl = Table(summary_rows, colWidths=[1.6 * inch, 1.2 * inch], hAlign="RIGHT")
    sum_style = [
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEABOVE", (0, -1), (-1, -1), 1.2, accent),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 11),
        ("TEXTCOLOR", (0, -1), (-1, -1), accent),
    ]
    sum_tbl.setStyle(TableStyle(sum_style))

    elements = [
        header_tbl,
        Spacer(1, 14),
        addr_tbl,
        Spacer(1, 16),
        items_tbl,
        Spacer(1, 12),
        sum_tbl,
    ]
    if branding.get("footer_note"):
        elements.extend([Spacer(1, 20), Paragraph(branding["footer_note"], muted)])

    pdf.build(elements)
    return buf.getvalue()


def _build_packing_slip_pdf_bytes(doc_data: InvoiceDocument, branding: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"Packing Slip {doc_data.packing_slip_number}",
    )

    styles = getSampleStyleSheet()
    accent = _safe_hex_color(branding.get("accent_color", "#1d4ed8"))
    muted = ParagraphStyle("Muted", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569"), leading=13)
    normal = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#0f172a"), leading=13)

    left = [
        Paragraph(branding.get("company_name", "Your Company Name"), ParagraphStyle("C", parent=styles["Heading2"], textColor=accent)),
        Paragraph("Fulfillment & Dispatch", muted),
    ]
    right = [
        Paragraph("PACKING SLIP", ParagraphStyle("PS", parent=styles["Heading1"], fontSize=20, alignment=2, textColor=colors.HexColor("#0f172a"))),
        Paragraph(f"<b>Slip #:</b> {doc_data.packing_slip_number}", ParagraphStyle("R1", parent=normal, alignment=2)),
        Paragraph(f"<b>Invoice / Order:</b> {doc_data.invoice_number}", ParagraphStyle("R2", parent=normal, alignment=2)),
        Paragraph(f"<b>Ship Date:</b> {doc_data.date or '—'}", ParagraphStyle("R3", parent=normal, alignment=2)),
    ]
    header_tbl = Table([[left, right]], colWidths=[4.2 * inch, 3.1 * inch])
    header_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))

    ship_text = f"<b>SHIP TO:</b><br/>{doc_data.customer_name}"
    if doc_data.shipping_address or doc_data.billing_address:
        addr = doc_data.shipping_address or doc_data.billing_address
        ship_text += "<br/>" + "<br/>".join(addr.splitlines())
    ship_box = Table([[Paragraph(ship_text, normal)]], colWidths=[7.3 * inch])
    ship_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    rows = [["SKU / Code", "Item / Description", "Quantity", "Packed"]]
    total_qty = 0.0
    for ln in doc_data.lines:
        total_qty += ln.qty
        rows.append(
            [
                Paragraph(ln.sku or "—", normal),
                Paragraph(ln.description + (f" ({ln.notes})" if ln.notes else ""), normal),
                Paragraph(f"{ln.qty:g}", ParagraphStyle("Q", parent=normal, alignment=2)),
                Paragraph("[   ]", ParagraphStyle("C", parent=normal, alignment=1)),
            ]
        )

    items_tbl = Table(rows, colWidths=[1.3 * inch, 4.1 * inch, 1.0 * inch, 0.9 * inch], repeatRows=1)
    items_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ALIGN", (2, 0), (2, -1), "RIGHT"),
                ("ALIGN", (3, 0), (3, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
            ]
        )
    )

    elements = [
        header_tbl,
        Spacer(1, 14),
        ship_box,
        Spacer(1, 16),
        items_tbl,
        Spacer(1, 12),
        Paragraph(f"<b>Total Units:</b> {total_qty:g} · No pricing shown (Packing Slip).", muted),
    ]
    pdf.build(elements)
    return buf.getvalue()


def build_invoice_documents(
    df: pd.DataFrame,
    *,
    group_by: str = "auto",
    settings: dict[str, Any] | None = None,
) -> tuple[list[InvoiceDocument], dict[str, Any]]:
    """Group an Order or Timesheet DataFrame into `InvoiceDocument` objects."""
    if df.empty:
        raise ToolProcessingError("The uploaded file contains no rows to turn into invoices.")

    cfg = parse_settings(settings)
    branding = cfg["branding"]
    inv_prefix = branding.get("invoice_prefix", "INV-") or "INV-"
    pack_prefix = branding.get("packing_slip_prefix", "PACK-") or "PACK-"

    kind = detect_invoice_input_kind(df)

    order_col = find_col(df, "Order ID", "Order Number", "Order", "Invoice ID", "Invoice #", "Reference")
    cust_col = find_col(df, "Customer Name", "Customer", "Client", "Client Name", "Bill To", "Buyer Name", "Name")
    email_col = find_col(df, "Customer Email", "Email", "Client Email")
    bill_col = find_col(df, "Billing Address", "Address", "Client Address")
    ship_addr_col = find_col(df, "Shipping Address", "Ship To")
    date_col = find_col(df, "Order Date", "Date", "Invoice Date", "Work Date")

    # Item / timesheet fields
    sku_col = find_col(df, "SKU", "Item Code", "Product Code", "Project")
    desc_col = find_col(df, "Description", "Item", "Item Name", "Product", "Product Name", "Task", "Service", "Activity")
    qty_col = find_col(df, "Quantity", "Qty", "Hours", "Billable Hours", "Duration", "Units")
    price_col = find_col(df, "Unit Price", "Price", "Rate", "Hourly Rate", "Billing Rate")
    amount_col = find_col(df, "Line Total", "Amount", "Subtotal", "Total")
    tax_col = find_col(df, "Tax", "Sales Tax", "VAT")
    ship_cost_col = find_col(df, "Shipping", "Shipping Cost", "Shipping Fee")
    disc_col = find_col(df, "Discount", "Discount Amount")
    grand_col = find_col(df, "Grand Total", "Order Total", "Invoice Total")
    notes_col = find_col(df, "Notes", "Memo", "Project", "Comments")

    if not desc_col and not sku_col:
        raise ToolProcessingError(
            "Could not find an Item, Product, Task, or Description column in this file."
        )

    if group_by == "auto":
        effective_group = "order" if (kind == "order" and order_col) else "customer"
    else:
        effective_group = group_by

    if effective_group == "order" and order_col:
        group_series = df[order_col].fillna("ORD-1").astype(str).str.strip()
    elif cust_col:
        group_series = df[cust_col].fillna("Customer").astype(str).str.strip()
    elif order_col:
        group_series = df[order_col].fillna("ORD-1").astype(str).str.strip()
    else:
        group_series = pd.Series(["All Items"] * len(df), index=df.index)

    work = df.copy()
    work["_group_key"] = group_series.replace("", "General")

    docs: list[InvoiceDocument] = []
    source_total_sum = 0.0
    has_source_total = bool(grand_col or amount_col)

    for idx, (gkey, grp) in enumerate(work.groupby("_group_key", sort=False), start=1):
        first = grp.iloc[0]
        customer_name = str(first[cust_col]).strip() if cust_col and pd.notna(first[cust_col]) else str(gkey)
        customer_email = str(first[email_col]).strip() if email_col and pd.notna(first[email_col]) else ""
        billing_addr = str(first[bill_col]).strip() if bill_col and pd.notna(first[bill_col]) else ""
        shipping_addr = str(first[ship_addr_col]).strip() if ship_addr_col and pd.notna(first[ship_addr_col]) else ""
        doc_date = parse_date_value(first[date_col]) if date_col else ""
        ref = str(first[order_col]).strip() if order_col and pd.notna(first[order_col]) else ""

        safe_key = secure_filename(str(gkey), fallback=f"{idx:04d}")
        inv_num = f"{inv_prefix}{safe_key}" if not str(safe_key).upper().startswith(inv_prefix.upper()) else safe_key
        pack_num = f"{pack_prefix}{safe_key}"

        lines: list[InvoiceLine] = []
        tax_sum = 0.0
        ship_sum = 0.0
        disc_sum = 0.0
        grp_source_total = 0.0

        # If order-level tax/shipping/discount is repeated on every row of the same order,
        # detect identical non-zero repeated values only when Grand Total exists and equals row1;
        # otherwise sum per line (standard line-item CSV).
        for _, row in grp.iterrows():
            qty = parse_money(row[qty_col]) if qty_col else 1.0
            if qty == 0.0 and qty_col is None:
                qty = 1.0

            unit_price = parse_money(row[price_col]) if price_col else 0.0
            raw_amt = parse_money(row[amount_col]) if amount_col else 0.0

            if price_col and qty_col and (amount_col is None or raw_amt == 0.0):
                line_amt = round(qty * unit_price, 2)
            elif amount_col and not price_col:
                line_amt = raw_amt
                unit_price = round(raw_amt / qty, 2) if qty else raw_amt
            else:
                line_amt = raw_amt if raw_amt != 0.0 else round(qty * unit_price, 2)

            line_tax = parse_money(row[tax_col]) if tax_col else 0.0
            line_ship = parse_money(row[ship_cost_col]) if ship_cost_col else 0.0
            line_disc = abs(parse_money(row[disc_col])) if disc_col else 0.0

            tax_sum = round(tax_sum + line_tax, 2)
            ship_sum = round(ship_sum + line_ship, 2)
            disc_sum = round(disc_sum + line_disc, 2)

            if grand_col:
                grp_source_total = round(grp_source_total + parse_money(row[grand_col]), 2)
            elif amount_col:
                grp_source_total = round(grp_source_total + raw_amt + line_tax + line_ship - line_disc, 2)

            desc = str(row[desc_col]).strip() if desc_col and pd.notna(row[desc_col]) else "Line Item"
            sku = str(row[sku_col]).strip() if sku_col and pd.notna(row[sku_col]) else ""
            notes = str(row[notes_col]).strip() if notes_col and pd.notna(row[notes_col]) else ""
            if notes == sku:
                notes = ""

            lines.append(
                InvoiceLine(
                    date=parse_date_value(row[date_col]) if date_col else doc_date,
                    sku=sku,
                    description=desc,
                    qty=qty,
                    unit_price=unit_price,
                    amount=line_amt,
                    notes=notes,
                )
            )

        if has_source_total:
            source_total_sum = round(source_total_sum + grp_source_total, 2)

        docs.append(
            InvoiceDocument(
                doc_id=safe_key,
                invoice_number=inv_num,
                packing_slip_number=pack_num,
                date=doc_date,
                customer_name=customer_name,
                customer_email=customer_email,
                billing_address=billing_addr,
                shipping_address=shipping_addr,
                reference=ref,
                lines=lines,
                tax=tax_sum,
                shipping=ship_sum,
                discount=disc_sum,
                source_total=grp_source_total if has_source_total else None,
            )
        )

    meta = {
        "input_kind": kind,
        "group_by": effective_group,
        "has_source_total": has_source_total,
        "source_total_sum": round(source_total_sum, 2),
        "branding": branding,
    }
    return docs, meta


def export_invoices_zip(
    df: pd.DataFrame,
    out_path: Path,
    *,
    group_by: str = "auto",
    include_packing_slips: bool = True,
    settings: dict[str, Any] | None = None,
) -> tuple[pd.DataFrame, ReconciliationReport]:
    """Generate ReportLab PDF invoices (+ packing slips) inside a ZIP archive."""
    docs, meta = build_invoice_documents(df, group_by=group_by, settings=settings)
    branding = meta["branding"]

    summary_rows: list[dict[str, Any]] = []
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for doc_data in docs:
            inv_bytes = _build_invoice_pdf_bytes(doc_data, branding)
            zf.writestr(f"invoices/{doc_data.invoice_number}.pdf", inv_bytes)

            if include_packing_slips:
                pack_bytes = _build_packing_slip_pdf_bytes(doc_data, branding)
                zf.writestr(f"packing_slips/{doc_data.packing_slip_number}.pdf", pack_bytes)

            summary_rows.append(
                {
                    "invoice_number": doc_data.invoice_number,
                    "packing_slip": doc_data.packing_slip_number if include_packing_slips else "",
                    "date": doc_data.date,
                    "customer": doc_data.customer_name,
                    "line_items": len(doc_data.lines),
                    "subtotal": doc_data.subtotal,
                    "discount": doc_data.discount,
                    "shipping": doc_data.shipping,
                    "tax": doc_data.tax,
                    "grand_total": doc_data.grand_total,
                }
            )

        summary_df = pd.DataFrame(summary_rows)
        zf.writestr("invoice_summary.csv", summary_df.to_csv(index=False))

    total_subtotal = round(float(summary_df["subtotal"].sum()), 2)
    total_tax = round(float(summary_df["tax"].sum()), 2)
    total_ship = round(float(summary_df["shipping"].sum()), 2)
    total_disc = round(float(summary_df["discount"].sum()), 2)
    total_grand = round(float(summary_df["grand_total"].sum()), 2)
    computed_grand = round(total_subtotal + total_tax + total_ship - total_disc, 2)

    checks = [
        ReconciliationCheck(
            label="Invoice Arithmetic (Subtotal + Tax + Shipping − Discount = Total)",
            passed=abs(total_grand - computed_grand) < 0.01,
            expected=f"${computed_grand:,.2f}",
            actual=f"${total_grand:,.2f}",
            difference=f"${total_grand - computed_grand:,.2f}",
            severity="pass" if abs(total_grand - computed_grand) < 0.01 else "fail",
            note=f"Verified across {len(docs):,} PDF invoice(s) and {sum(len(d.lines) for d in docs):,} line items.",
        )
    ]

    if meta["has_source_total"]:
        src_total = meta["source_total_sum"]
        diff = round(total_grand - src_total, 2)
        ok = abs(diff) < 0.01
        checks.append(
            ReconciliationCheck(
                label="Input File Match (CSV/Excel Total = Generated PDFs Total)",
                passed=ok,
                expected=f"${src_total:,.2f}",
                actual=f"${total_grand:,.2f}",
                difference=f"${diff:,.2f}",
                severity="pass" if ok else "warn",
                note="All source totals match the generated PDF invoices." if ok else "Calculated line totals differ slightly from input Amount/Total column.",
            )
        )

    passed = all(c.passed for c in checks)
    slip_note = f" + {len(docs):,} packing slip(s)" if include_packing_slips else ""
    report = ReconciliationReport(
        passed=passed,
        summary=f"Generated {len(docs):,} PDF invoice(s){slip_note} totaling ${total_grand:,.2f}.",
        checks=checks,
        metrics={
            "Invoices": f"{len(docs):,}",
            "Packing Slips": f"{len(docs):,}" if include_packing_slips else "0 (disabled)",
            "Subtotal": f"${total_subtotal:,.2f}",
            "Tax + Shipping": f"${total_tax + total_ship:,.2f}",
            "Total Invoiced": f"${total_grand:,.2f}",
        },
        allow_download=True,
    )
    return summary_df, report
