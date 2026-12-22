"""
Built-in sample files for every marketplace, bank, and invoice workflow.

Bank statement samples are generated as real text-based PDFs via ReportLab so
`pdfplumber` extracts genuine tables and statement balances when the user
clicks "Try with sample".
"""
from __future__ import annotations

import io
from dataclasses import dataclass

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

_MARKETPLACE_CSV_SAMPLES: dict[str, tuple[str, str]] = {
    "etsy": (
        "etsy_payout_sample.csv",
        """Date,Type,Title,Info,Currency,Amount,Fees & Taxes,Net
2026-11-01,Sale,Order #3401829104,Handmade Ceramic Mug Set,USD,128.00,-10.24,117.76
2026-11-01,Shipping,Order #3401829104,Shipping label credit,USD,14.50,0.00,14.50
2026-11-01,Tax,Order #3401829104,Sales tax collected,USD,10.88,0.00,10.88
2026-11-02,Sale,Order #3401829211,Linen Table Runner,USD,64.00,-5.38,58.62
2026-11-02,Fee,Listing fee,Auto-renew listing,USD,-0.80,0.00,-0.80
2026-11-03,Refund,Order #3401828801,Partial refund,USD,-24.00,1.56,-22.44
""",
    ),
    "amazon": (
        "amazon_payout_sample.csv",
        """date/time,settlement id,type,order id,product sales,shipping credits,promotional rebates,sales tax collected,Marketplace Facilitator Tax,selling fees,fba fees,other transaction fees,other,total
2026-11-01 10:14:00,20988411021,Order,114-9283712-8821001,249.95,12.00,-10.00,20.16,0.00,-37.49,-18.40,0.00,0.00,216.22
2026-11-02 14:22:00,20988411021,Order,114-7712390-1120442,89.00,0.00,0.00,7.12,0.00,-13.35,-6.20,0.00,0.00,76.57
2026-11-03 09:05:00,20988411021,Refund,114-6620193-4421900,-45.00,0.00,0.00,0.00,0.00,5.40,0.00,0.00,0.00,-39.60
""",
    ),
    "shopify": (
        "shopify_payout_sample.csv",
        """Transaction Date,Type,Order,Card Brand,Card Source,Payout ID,Payout Date,Amount,Fee,Net
2026-11-01,charge,#1042,visa,online,po_99210,2026-11-03,185.00,5.67,179.33
2026-11-01,charge,#1043,mastercard,online,po_99210,2026-11-03,320.00,9.58,310.42
2026-11-02,refund,#1038,visa,online,po_99210,2026-11-03,-65.00,0.00,-65.00
2026-11-02,charge,#1044,amex,online,po_99210,2026-11-03,142.50,4.43,138.07
""",
    ),
    "stripe": (
        "stripe_payout_sample.csv",
        """id,Type,Created (UTC),Available On (UTC),Amount,Fee,Net,Currency,Description,Automatic Payout ID
txn_3Qx901,charge,2026-11-01 08:15:00,2026-11-03 00:00:00,499.00,14.77,484.23,usd,Pro Plan Annual,po_1Qx880
txn_3Qx902,charge,2026-11-01 12:40:00,2026-11-03 00:00:00,149.00,4.62,144.38,usd,Team Seat Add-on,po_1Qx880
txn_3Qx903,refund,2026-11-02 16:05:00,2026-11-03 00:00:00,-49.00,0.00,-49.00,usd,Refund for duplicate seat,po_1Qx880
txn_3Qx904,charge,2026-11-03 09:30:00,2026-11-05 00:00:00,299.00,8.97,290.03,usd,Pro Plan Renewal,po_1Qx880
""",
    ),
    "tiktok-shop": (
        "tiktok_shop_payout_sample.csv",
        """Statement Date,Statement ID,Order/adjustment ID,Gross Sales,Shipping Fee,Sales Tax,Total Fees,Customer Refund,Total Settlement Amount
2026-11-01,TT-ST-901,TT-ORD-55101,156.00,8.50,12.48,14.04,0.00,162.94
2026-11-02,TT-ST-901,TT-ORD-55109,94.00,6.00,7.52,8.46,0.00,99.06
2026-11-03,TT-ST-901,TT-ORD-55084,0.00,0.00,0.00,0.00,28.00,-28.00
""",
    ),
    "whatnot": (
        "whatnot_payout_sample.csv",
        """Transaction Date,Order ID,Listing Title,Sale Price,Shipping,Sales Tax,Commission Fee,Processing Fee,Refund,Net Earnings
2026-11-01,WN-8821,Vintage Trading Card Lot,210.00,9.50,16.80,16.80,6.40,0.00,213.10
2026-11-01,WN-8822,Graded Foil Promo,85.00,5.00,6.80,6.80,2.77,0.00,87.23
2026-11-02,WN-8810,Order Cancellation,0.00,0.00,0.00,0.00,0.00,35.00,-35.00
""",
    ),
    "faire": (
        "faire_payout_sample.csv",
        """Payout Date,Order Number,Order Total,Shipping,Tax,Faire Commission,Payout Fee,Refunds,Net Payout
2026-11-01,FR-40192,640.00,28.00,0.00,96.00,12.80,0.00,559.20
2026-11-02,FR-40218,415.00,18.00,0.00,62.25,8.30,0.00,362.45
2026-11-03,FR-40140,0.00,0.00,0.00,0.00,0.00,48.00,-48.00
""",
    ),
    "gumroad": (
        "gumroad_payout_sample.csv",
        """Purchase Date,Product Name,Price,Shipping,Sales Tax,Gumroad Fee,Affiliate Fee,Refunded,Creator Earnings
2026-11-01,Notion Bookkeeping OS,79.00,0.00,6.32,7.90,0.00,No,77.42
2026-11-02,Excel Pivot Pack,39.00,0.00,3.12,3.90,5.85,No,32.37
2026-11-03,Notion Bookkeeping OS,79.00,0.00,0.00,0.00,0.00,Yes,-79.00
""",
    ),
    "ebay": (
        "ebay_transactions_sample.csv",
        """Transaction creation date,Type,Order number,Buyer username,Item title,Item subtotal,Shipping and handling,Seller collected tax,eBay collected tax,Gross transaction amount,Final Value Fee - fixed,Final Value Fee - variable,International fee,Net amount,Payout date,Payout ID
"Nov 2, 2026",Order,12-11111-22222,buyer_a,Vintage Camera Strap,45.00,6.50,0.00,3.80,55.30,0.30,7.33,0.00,43.87,"Nov 6, 2026",P-7781
"Nov 4, 2026",Order,12-11111-33333,buyer_b,Film Camera Body,120.00,0.00,0.00,9.90,129.90,0.30,17.21,0.00,102.49,"Nov 6, 2026",P-7781
"Nov 5, 2026",Shipping label,,,Shipping label - USPS Ground Advantage,,,,,,,,,-8.45,,
"Nov 7, 2026",Refund,12-11111-22222,buyer_a,Refund: Vintage Camera Strap,,,,,-55.30,0.30,7.33,0.00,-43.87,,
"Nov 9, 2026",Other fee,,,Promoted Listings fee,,,,,,,,,-3.12,,
"Nov 10, 2026",Order,12-11111-44444,buyer_c,Leather Camera Case,38.00,5.00,0.00,3.17,46.17,0.30,6.12,0.00,36.58,"Nov 13, 2026",P-7802
"Nov 12, 2026",Payout,,,Payout to bank account,,,,,,,,,-182.51,"Nov 13, 2026",P-7802
""",
    ),
    "walmart": (
        "walmart_reconciliation_sample.csv",
        """Period Start Date,Period End Date,Total Payable,Transaction Posted Timestamp,Transaction Type,Purchase Order Number,Amount,Amount Type,Commission Rate,Partner Item Name
2026-11-01,2026-11-14,125.37,2026-11-03 10:15:00,SALE,PO-100245,39.99,Product Price,15,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-03 10:15:00,SALE,PO-100245,5.99,Shipping Price,,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-03 10:15:00,SALE,PO-100245,-6.00,Commission on Product,15,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-03 10:15:00,SALE,PO-100245,-0.90,Commission on Shipping,15,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-03 10:15:00,SALE,PO-100245,3.20,Product Tax,,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-05 14:02:00,SALE,PO-100288,64.50,Product Price,15,Cast Iron Skillet
2026-11-01,2026-11-14,125.37,2026-11-05 14:02:00,SALE,PO-100288,-9.68,Commission on Product,15,Cast Iron Skillet
2026-11-01,2026-11-14,125.37,2026-11-08 09:30:00,SALE,PO-100301,88.00,Product Price,15,Ceramic Dutch Oven
2026-11-01,2026-11-14,125.37,2026-11-08 09:30:00,SALE,PO-100301,-13.20,Commission on Product,15,Ceramic Dutch Oven
2026-11-01,2026-11-14,125.37,2026-11-10 16:44:00,REFUND,PO-100245,-39.99,Product Price,15,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-10 16:44:00,REFUND,PO-100245,-5.99,Shipping Price,,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-10 16:44:00,REFUND,PO-100245,6.00,Commission on Product,15,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-10 16:44:00,REFUND,PO-100245,0.90,Commission on Shipping,15,Bamboo Cutting Board
2026-11-01,2026-11-14,125.37,2026-11-12 08:00:00,FEE,,-4.25,Fulfillment Fee,,WFS fulfillment
""",
    ),
    "poshmark": (
        "poshmark_sales_sample.csv",
        """Order ID,Order Date,Listing Title,Item Price,Buyer Shipping,Sales Tax,Poshmark Fee,Net Earnings,Status
PM-48211,2026-11-02,Lululemon Align Leggings,58.00,7.97,5.15,11.60,46.40,Completed
PM-48235,2026-11-04,Madewell Denim Jacket,32.00,7.97,2.84,6.40,25.60,Completed
PM-48260,2026-11-06,Zara Knit Top,12.00,7.97,1.07,2.95,9.05,Completed
PM-48271,2026-11-08,Coach Crossbody,95.00,7.97,8.43,19.00,76.00,Completed
PM-48290,2026-11-10,Nike Pullover Hoodie,40.00,7.97,3.55,0.00,0.00,Returned
""",
    ),
    "depop": (
        "depop_sales_sample.csv",
        """Date of sale,Item,Item price,Shipping charged,Depop fee,Payment processing fee,Shipping label cost,Sales tax,Net payout,Status
2026-11-01,Vintage Band Tee,40.00,5.00,0.00,1.94,4.50,0.00,38.56,Completed
2026-11-03,Y2K Mini Skirt,28.00,4.50,0.00,1.52,4.50,0.00,26.48,Completed
2026-11-05,Carhartt Beanie,22.00,4.00,0.00,1.31,4.00,0.00,20.69,Completed
2026-11-09,Levi 501 Jeans,55.00,6.00,0.00,2.46,6.00,0.00,52.54,Completed
2026-11-11,Denim Jacket,60.00,6.00,0.00,0.00,0.00,0.00,0.00,Refunded
""",
    ),
    "mercari": (
        "mercari_sales_sample.csv",
        """Order ID,Date Sold,Item Title,Sale Price,Selling Fee,Payment Processing Fee,Shipping Label Cost,Net Proceeds,Status
M-71001,2026-11-02,Nintendo Switch Dock,45.00,4.50,1.81,0.00,38.69,Completed
M-71014,2026-11-04,LEGO Star Wars Set,80.00,8.00,2.82,0.00,69.18,Completed
M-71032,2026-11-06,Vintage Pyrex Bowl,30.00,3.00,1.37,0.00,25.63,Completed
M-71040,2026-11-08,Kids Winter Coat,25.00,2.50,1.23,6.50,14.77,Completed
M-71055,2026-11-12,Board Game Lot,35.00,0.00,0.00,0.00,0.00,Refunded
""",
    ),
    "csv-to-invoice": (
        "orders_invoice_sample.csv",
        """Order ID,Order Date,Customer Name,Customer Email,Billing Address,Shipping Address,SKU,Description,Quantity,Unit Price,Tax,Shipping,Discount
ORD-1001,2026-11-01,Acme Retail Co,ap@acmeretail.example,"410 Pine St, Seattle, WA 98101","410 Pine St, Seattle, WA 98101",MUG-01,Stoneware Coffee Mug (Case of 12),2,144.00,23.04,18.00,0.00
ORD-1001,2026-11-01,Acme Retail Co,ap@acmeretail.example,"410 Pine St, Seattle, WA 98101","410 Pine St, Seattle, WA 98101",PLT-04,Ceramic Serving Platter,3,48.00,11.52,0.00,15.00
ORD-1002,2026-11-02,Northwind Goods,billing@northwind.example,"880 Congress Ave, Austin, TX 78701","880 Congress Ave, Austin, TX 78701",RUN-09,Woven Linen Table Runner,5,36.00,14.85,12.50,0.00
ORD-1003,2026-11-03,Beacon Boutique,finance@beacon.example,"215 Newbury St, Boston, MA 02116","215 Newbury St, Boston, MA 02116",CND-02,Soy Amber Jar Candle (24-pack),1,264.00,16.50,22.00,20.00
""",
    ),
    "timesheet-to-invoice": (
        "timesheet_invoice_sample.csv",
        """Date,Client,Customer Email,Billing Address,Project,Task,Hours,Rate,Tax
2026-11-01,Harbor FinTech,ap@harborfintech.example,"500 Market St, San Francisco, CA",Q4 Audit,QuickBooks COA Cleanup,4.5,150.00,0.00
2026-11-02,Harbor FinTech,ap@harborfintech.example,"500 Market St, San Francisco, CA",Q4 Audit,Stripe & Shopify Reconciliation,3.0,150.00,0.00
2026-11-03,Oakridge Design,billing@oakridge.example,"90 Spring St, New York, NY",Monthly Retainer,Monthly Close & Reporting,6.0,135.00,0.00
""",
    ),
    "sales-tax": (
        "orders_sales_tax_sample.csv",
        """Name,Created at,Email,Subtotal,Shipping,Taxes,Total,Shipping Province Code,Shipping Country Code,Lineitem name,Lineitem quantity,Lineitem price
#1001,2026-11-02 09:14:00 -0500,mia@example.com,84.00,6.50,7.46,97.96,CA,US,Linen Tote,1,60.00
#1001,,,,,,,,,Enamel Pin,2,12.00
#1002,2026-11-03 13:40:00 -0600,jon@example.com,120.00,8.00,9.90,137.90,TX,US,Ceramic Planter,2,60.00
#1003,2026-11-05 18:05:00 -0500,ava@example.com,56.00,5.00,4.97,65.97,NY,US,Beeswax Candle Set,1,56.00
#1004,2026-11-09 11:22:00 -0800,lee@example.com,210.00,0.00,18.64,228.64,CA,US,Wool Throw,2,105.00
#1005,2026-11-12 08:51:00 -0800,kim@example.com,75.00,6.00,7.88,88.88,WA,US,Leather Journal,3,25.00
#1006,2026-11-18 16:30:00 -0500,sam@example.com,49.00,4.50,3.43,56.93,FL,US,Linen Napkins,1,49.00
#1007,2026-12-01 10:02:00 -0500,zoe@example.com,142.00,7.00,12.60,161.60,NY,US,Brass Desk Lamp,1,142.00
#1008,2026-12-03 14:18:00 -0500,eli@example.com,90.00,12.00,0.00,102.00,ON,CA,Stoneware Mug Set,2,45.00
#1009,2026-12-05 09:47:00 -0500,ray@example.com,60.00,0.00,5.20,65.20,,US,Gift Hamper,1,60.00
""",
    ),
}

_BANK_PDF_CONFIGS: dict[str, dict] = {
    "chase": {
        "filename": "chase_statement_sample.pdf",
        "banner": "JPMORGAN CHASE BANK, N.A. — CHASE BUSINESS COMPLETE CHECKING",
        "account": "Account # ****4821 · Statement Period: 11/01/2026 - 11/30/2026",
        "beginning_balance": 12500.00,
        "rows": [
            ("11/02/2026", "STRIPE TRANSFER ST-99210", "4,280.50", "16,780.50"),
            ("11/04/2026", "SHOPIFY PAYOUTS 882104", "1,845.20", "18,625.70"),
            ("11/07/2026", "ACH DEBIT GUSTO PAYROLL", "-2,150.00", "16,475.70"),
            ("11/12/2026", "ETSY INC DEPOSIT 340182", "912.40", "17,388.10"),
            ("11/15/2026", "MONTHLY SERVICE FEE", "-15.00", "17,373.10"),
            ("11/20/2026", "CARD PURCHASE AWS CLOUD", "-184.60", "17,188.50"),
        ],
    },
    "bank-of-america": {
        "filename": "bofa_statement_sample.pdf",
        "banner": "BANK OF AMERICA, N.A. — BUSINESS ADVANTAGE CHECKING",
        "account": "Account # ****7104 · Statement Period: 11/01/2026 - 11/30/2026",
        "beginning_balance": 9400.00,
        "rows": [
            ("11/01/2026", "AMAZON PAYMENTS SETTLEMENT", "3,120.75", "12,520.75"),
            ("11/05/2026", "ACH DEBIT UPS SHIPPING", "-342.10", "12,178.65"),
            ("11/10/2026", "FAIRE WHOLESALE PAYOUT", "1,490.00", "13,668.65"),
            ("11/14/2026", "WIRE TRANSFER FEE", "-30.00", "13,638.65"),
            ("11/19/2026", "CHECKCARD ULINE PACKAGING", "-265.40", "13,373.25"),
        ],
    },
    "mercury": {
        "filename": "mercury_statement_sample.pdf",
        "banner": "MERCURY BANK (CHOICE FINANCIAL GROUP) — STARTUP CHECKING",
        "account": "Account # ****9032 · Statement Period: 11/01/2026 - 11/30/2026",
        "beginning_balance": 24000.00,
        "rows": [
            ("11/02/2026", "STRIPE PAYOUT #PO_881", "6,420.00", "30,420.00"),
            ("11/06/2026", "MERCURY CARD FIGMA PRO", "-45.00", "30,375.00"),
            ("11/11/2026", "GUMROAD CREATOR PAYOUT", "842.30", "31,217.30"),
            ("11/15/2026", "ACH CLOUDFLARE ENTERPRISE", "-220.00", "30,997.30"),
            ("11/22/2026", "INTERNATIONAL WIRE FEE", "-25.00", "30,972.30"),
        ],
    },
    "wells-fargo": {
        "filename": "wells_fargo_statement_sample.pdf",
        "banner": "WELLS FARGO BANK, N.A. — INITIATE BUSINESS CHECKING",
        "account": "Account # ****3319 · Statement Period: 11/01/2026 - 11/30/2026",
        "beginning_balance": 8200.00,
        "rows": [
            ("11/03/2026", "TIKTOK SHOP SETTLEMENT", "1,640.80", "9,840.80"),
            ("11/08/2026", "WHATNOT SELLER PAYOUT", "785.40", "10,626.20"),
            ("11/12/2026", "DEBIT CARD FEDEX OFFICE", "-129.90", "10,496.30"),
            ("11/18/2026", "MONTHLY MAINTENANCE FEE", "-10.00", "10,486.30"),
            ("11/25/2026", "ACH SUPPLIER INVENTORY", "-1,450.00", "9,036.30"),
        ],
    },
}


def _generate_bank_pdf_bytes(cfg: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.55 * inch)
    styles = getSampleStyleSheet()

    begin = cfg["beginning_balance"]
    end = float(cfg["rows"][-1][3].replace(",", ""))

    elements = [
        Paragraph(f"<b>{cfg['banner']}</b>", styles["Heading3"]),
        Paragraph(cfg["account"], styles["Normal"]),
        Spacer(1, 10),
        Paragraph(
            f"Beginning Balance: ${begin:,.2f} &nbsp;&nbsp;&nbsp; Ending Balance: ${end:,.2f}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    table_data = [["Date", "Description", "Amount", "Balance"]] + [list(r) for r in cfg["rows"]]
    tbl = Table(table_data, colWidths=[1.1 * inch, 3.6 * inch, 1.2 * inch, 1.3 * inch], repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(tbl)
    doc.build(elements)
    return buf.getvalue()


def get_sample_file(sample_slug: str) -> tuple[bytes, str, str] | None:
    """Return `(bytes, filename, extension)` for a sample slug, or None."""
    key = (sample_slug or "").strip().lower()
    if key in _MARKETPLACE_CSV_SAMPLES:
        fname, csv_text = _MARKETPLACE_CSV_SAMPLES[key]
        return csv_text.encode("utf-8"), fname, ".csv"
    if key in _BANK_PDF_CONFIGS:
        cfg = _BANK_PDF_CONFIGS[key]
        return _generate_bank_pdf_bytes(cfg), cfg["filename"], ".pdf"
    return None


def get_sample_preview_text(sample_slug: str) -> str | None:
    key = (sample_slug or "").strip().lower()
    if key in _MARKETPLACE_CSV_SAMPLES:
        return _MARKETPLACE_CSV_SAMPLES[key][1].strip()
    if key in _BANK_PDF_CONFIGS:
        cfg = _BANK_PDF_CONFIGS[key]
        lines = [f"{cfg['banner']}", f"{cfg['account']}", f"Beginning Balance: ${cfg['beginning_balance']:,.2f}", ""]
        lines.append("Date        Description                       Amount      Balance")
        for d, desc, amt, bal in cfg["rows"]:
            lines.append(f"{d}  {desc:<32}  {amt:>10}  {bal:>10}")
        return "\n".join(lines)
    return None
