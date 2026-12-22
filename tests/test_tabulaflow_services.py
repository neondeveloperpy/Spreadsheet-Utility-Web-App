from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd
from starlette.testclient import TestClient

import main
from app.core.settings import parse_settings
from app.exporters import (
    export_invoices_zip,
    export_payout_excel,
    export_qbo_journal,
    export_xero_journal,
    reconcile_bank_statement,
    reconcile_payout,
)
from app.parsers import BANK_PARSERS, MARKETPLACE_PARSERS, detect_parser
from app.parsers.base import STANDARD_SCHEMA
from app.parsers.pdf_bank import extract_bank_pdf
from app.routes.landing import LANDING_PAGES
from app.samples import get_sample_file


def tearDownModule():
    """Remove any temp files the route tests left in data/temp."""
    from app import config
    for name in os.listdir(config.TEMP_DIR):
        try:
            (config.TEMP_DIR / name).unlink()
        except OSError:
            pass


class ParserTests(unittest.TestCase):
    def test_all_marketplace_parsers_detect_and_normalize(self):
        for parser in MARKETPLACE_PARSERS:
            slug = parser.PARSER_INFO.slug
            sample = get_sample_file(slug)
            self.assertIsNotNone(sample, f"Missing sample for {slug}")
            raw_bytes, _, _ = sample
            df = pd.read_csv(io.BytesIO(raw_bytes))

            self.assertTrue(parser.detect(df.columns), f"{slug}.detect() failed on own sample")
            detected = detect_parser(df, kind="marketplace")
            self.assertIsNotNone(detected, f"detect_parser returned None for {slug}")
            self.assertEqual(detected.PARSER_INFO.slug, slug)

            norm = parser.normalize(df)
            self.assertEqual(list(norm.columns), STANDARD_SCHEMA)
            self.assertGreater(len(norm), 0)
            # Numeric check
            for col in ("gross", "fees", "refunds", "shipping", "tax", "net"):
                self.assertTrue(pd.api.types.is_numeric_dtype(norm[col]))

    def test_all_bank_pdf_parsers_extract_and_normalize(self):
        for parser in BANK_PARSERS:
            slug = parser.PARSER_INFO.slug
            sample = get_sample_file(slug)
            self.assertIsNotNone(sample, f"Missing PDF sample for {slug}")
            pdf_bytes, _, ext = sample
            self.assertEqual(ext, ".pdf")

            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(pdf_bytes)
                tmp_path = Path(tmp.name)
            try:
                raw_df, meta = extract_bank_pdf(tmp_path)
                self.assertEqual(meta.get("bank_hint"), slug)
                self.assertIn("beginning_balance", meta)
                self.assertIn("ending_balance", meta)

                norm = parser.normalize(raw_df)
                self.assertEqual(list(norm.columns), STANDARD_SCHEMA)
                self.assertGreater(len(norm), 0)

                report = reconcile_bank_statement(norm, meta)
                self.assertTrue(report.passed, f"Bank reconciliation failed for {slug}: {report.checks}")
            finally:
                tmp_path.unlink(missing_ok=True)


class ExporterAndReconciliationTests(unittest.TestCase):
    def test_qbo_xero_excel_and_reconciliation(self):
        etsy_bytes, _, _ = get_sample_file("etsy")
        raw_df = pd.read_csv(io.BytesIO(etsy_bytes))
        norm_df = detect_parser(raw_df, kind="marketplace").normalize(raw_df)

        custom_settings = parse_settings(
            json.dumps(
                {
                    "coa": {
                        "bank_account": "Mercury Checking 9032",
                        "gross_sales_account": "Etsy Revenue",
                        "fees_account": "Etsy Seller Fees",
                    }
                }
            )
        )

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            qbo_path = td_path / "qbo.csv"
            xero_path = td_path / "xero.csv"
            xlsx_path = td_path / "payout.xlsx"

            qbo_df, qbo_report = export_qbo_journal(norm_df, qbo_path, "Etsy", custom_settings)
            self.assertTrue(qbo_report.passed)
            self.assertIn("Mercury Checking 9032", set(qbo_df["*AccountName"]))
            debits = pd.to_numeric(qbo_df["Debits"], errors="coerce").fillna(0).sum()
            credits = pd.to_numeric(qbo_df["Credits"], errors="coerce").fillna(0).sum()
            self.assertAlmostEqual(debits, credits, places=2)

            xero_df, xero_report = export_xero_journal(norm_df, xero_path, "Etsy", custom_settings)
            self.assertTrue(xero_report.passed)
            xero_sum = pd.to_numeric(xero_df["*Amount"], errors="coerce").fillna(0).sum()
            self.assertAlmostEqual(xero_sum, 0.0, places=2)

            _, xlsx_report = export_payout_excel(norm_df, xlsx_path, "Etsy", custom_settings)
            self.assertTrue(xlsx_report.passed)
            wb = openpyxl.load_workbook(xlsx_path)
            self.assertEqual(wb.sheetnames, ["Reconciliation", "Normalized Data", "QBO Journal", "Xero Journal"])

            # Verify bank deposit mismatch triggers failure
            _, mismatch_report = reconcile_payout(norm_df, "Etsy", custom_settings, expected_bank_deposit=9999.99)
            self.assertFalse(mismatch_report.passed)

    def test_order_and_timesheet_pdf_invoices_zip(self):
        orders_bytes, _, _ = get_sample_file("csv-to-invoice")
        orders_df = pd.read_csv(io.BytesIO(orders_bytes))

        ts_bytes, _, _ = get_sample_file("timesheet-to-invoice")
        ts_df = pd.read_csv(io.BytesIO(ts_bytes))

        custom_settings = parse_settings(
            json.dumps({"branding": {"company_name": "Northstar Books LLC", "accent_color": "#0f766e"}})
        )

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            zip1 = td_path / "orders.zip"
            sum1, rep1 = export_invoices_zip(
                orders_df, zip1, group_by="order", include_packing_slips=True, settings=custom_settings
            )
            self.assertTrue(rep1.passed)
            self.assertEqual(len(sum1), 3)  # ORD-1001, ORD-1002, ORD-1003
            with zipfile.ZipFile(zip1, "r") as zf:
                names = zf.namelist()
                self.assertIn("invoice_summary.csv", names)
                inv_pdfs = [n for n in names if n.startswith("invoices/") and n.endswith(".pdf")]
                pack_pdfs = [n for n in names if n.startswith("packing_slips/") and n.endswith(".pdf")]
                self.assertEqual(len(inv_pdfs), 3)
                self.assertEqual(len(pack_pdfs), 3)
                self.assertTrue(zf.read(inv_pdfs[0]).startswith(b"%PDF-"))

            zip2 = td_path / "timesheet.zip"
            sum2, rep2 = export_invoices_zip(
                ts_df, zip2, group_by="customer", include_packing_slips=False, settings=custom_settings
            )
            self.assertTrue(rep2.passed)
            self.assertEqual(len(sum2), 2)  # Harbor FinTech, Oakridge Design


class WebRouteIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(main.app)

    def test_core_and_landing_pages(self):
        for path in ("/", "/tools", "/templates", "/settings"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200, f"GET {path} returned {resp.status_code}")

        for spec in LANDING_PAGES:
            resp = self.client.get(spec.route_path)
            self.assertEqual(resp.status_code, 200, f"GET {spec.route_path} failed")
            self.assertIn("Try with Sample", resp.text)

            sample_resp = self.client.get(f"/samples/{spec.sample_slug}")
            self.assertEqual(sample_resp.status_code, 200)

    def test_try_sample_and_export_flows(self):
        # 1. Marketplace payout (Etsy) via landing Try with Sample -> Apply QBO
        resp = self.client.post("/try-sample/etsy", headers={"HX-Request": "true"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Pre-Download Reconciliation", resp.text)
        # Extract token from hidden input
        import re
        m = re.search(r'name="token"\s+value="([a-f0-9]+)"', resp.text)
        self.assertIsNotNone(m)
        token = m.group(1)

        apply_resp = self.client.post(
            "/tool/marketplace-payout-converter/apply",
            data={"token": token, "marketplace": "etsy", "export_format": "qbo", "group_by_date": "on"},
        )
        self.assertEqual(apply_resp.status_code, 200)
        self.assertIn("Reconciliation Verification", apply_resp.text)
        dl_match = re.search(r'href="/download/([a-f0-9]+)"', apply_resp.text)
        self.assertIsNotNone(dl_match)
        dl_resp = self.client.get(f"/download/{dl_match.group(1)}")
        self.assertEqual(dl_resp.status_code, 200)
        self.assertIn("*JournalNo", dl_resp.text)

        # 2. Chase bank PDF via Try with Sample -> Apply CSV
        chase_resp = self.client.post("/try-sample/chase", headers={"HX-Request": "true"})
        self.assertEqual(chase_resp.status_code, 200)
        self.assertIn("Statement Reconciliation", chase_resp.text)
        m2 = re.search(r'name="token"\s+value="([a-f0-9]+)"', chase_resp.text)
        self.assertIsNotNone(m2)

        chase_apply = self.client.post(
            "/tool/bank-statement-converter/apply",
            data={"token": m2.group(1), "bank": "chase", "export_format": "csv"},
        )
        self.assertEqual(chase_apply.status_code, 200)
        dl2 = re.search(r'href="/download/([a-f0-9]+)"', chase_apply.text)
        self.assertIsNotNone(dl2)
        dl2_resp = self.client.get(f"/download/{dl2.group(1)}")
        self.assertEqual(dl2_resp.status_code, 200)
        self.assertIn("STRIPE TRANSFER", dl2_resp.text)

        # 3. CSV to PDF invoices ZIP
        inv_resp = self.client.post("/try-sample/csv-to-invoice", headers={"HX-Request": "true"})
        self.assertEqual(inv_resp.status_code, 200)
        m3 = re.search(r'name="token"\s+value="([a-f0-9]+)"', inv_resp.text)
        self.assertIsNotNone(m3)

        inv_apply = self.client.post(
            "/tool/csv-to-invoice/apply",
            data={"token": m3.group(1), "group_by": "order", "include_packing_slips": "on"},
        )
        self.assertEqual(inv_apply.status_code, 200)
        dl3 = re.search(r'href="/download/([a-f0-9]+)"', inv_apply.text)
        self.assertIsNotNone(dl3)
        dl3_resp = self.client.get(f"/download/{dl3.group(1)}")
        self.assertEqual(dl3_resp.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(dl3_resp.content), "r") as zf:
            self.assertTrue(any(n.startswith("invoices/") for n in zf.namelist()))
            self.assertTrue(any(n.startswith("packing_slips/") for n in zf.namelist()))


if __name__ == "__main__":
    unittest.main()
