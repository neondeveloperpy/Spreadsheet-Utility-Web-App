from __future__ import annotations

import io
import json
import os
import re
import unittest
from pathlib import Path

import openpyxl
import pandas as pd
from starlette.testclient import TestClient

import main
from app import config
from app.exporters.sales_tax import UNKNOWN, NON_US, build_order_table, export_sales_tax_excel, normalize_state
from app.routes.landing import LANDING_PAGES
from app.routes.landing_content import CONTENT
from app.samples import get_sample_file


def _temp_files() -> set[str]:
    return set(os.listdir(config.TEMP_DIR))


class SeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(main.app)

    def test_every_landing_page_has_unique_content_and_schema(self):
        descriptions = set()
        for spec in LANDING_PAGES:
            self.assertIn(spec.sample_slug, CONTENT, spec.route_path)
            html = self.client.get(spec.route_path).text
            self.assertEqual(html.count("<h1"), 1, spec.route_path)
            self.assertIn(f'rel="canonical" href="{config.SITE_URL}{spec.route_path}"', html)
            meta = re.search(r'name="description" content="(.*?)"', html).group(1)
            self.assertNotIn(meta, descriptions, "duplicate meta description")
            descriptions.add(meta)
            blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
            types = {json.loads(b)["@type"] for b in blocks}
            self.assertTrue({"SoftwareApplication", "BreadcrumbList", "FAQPage", "HowTo"} <= types, spec.route_path)

    def test_sitemap_and_robots(self):
        sm = self.client.get("/sitemap.xml")
        self.assertEqual(sm.status_code, 200)
        self.assertIn("xml", sm.headers["content-type"])
        for spec in LANDING_PAGES:
            self.assertIn(f"{config.SITE_URL}{spec.route_path}", sm.text)
        self.assertNotIn("/settings", sm.text)
        robots = self.client.get("/robots.txt").text
        self.assertIn("Sitemap:", robots)
        self.assertIn("Disallow: /download/", robots)

    def test_private_pages_are_noindex_and_no_cdn_tailwind(self):
        self.assertIn("noindex", self.client.get("/settings").text)
        self.assertIn("noindex", self.client.get("/does-not-exist").text)
        home = self.client.get("/").text
        self.assertNotIn("cdn.tailwindcss.com", home)
        self.assertNotIn("vendor/chart", home)
        self.assertIn("vendor/chart", self.client.get("/tool/visualize").text)
        self.assertTrue(Path("static/css/tailwind.css").exists())


class DeleteAfterDownloadTests(unittest.TestCase):
    def test_download_removes_upload_and_all_results(self):
        client = TestClient(main.app)
        before = _temp_files()
        r = client.post("/try-sample/etsy", follow_redirects=False)
        token = re.search(r"token=([0-9a-f]+)", r.headers["location"]).group(1)
        for fmt in ("qbo", "xero"):  # two exports from one upload
            client.post(
                "/tool/marketplace-payout-converter/apply",
                data={"token": token, "export_format": fmt, "marketplace": "etsy"},
                headers={"hx-request": "true"},
            )
        self.assertGreaterEqual(len(_temp_files() - before), 3)
        res = client.post(
            "/tool/marketplace-payout-converter/apply",
            data={"token": token, "export_format": "qbo", "marketplace": "etsy"},
            headers={"hx-request": "true"},
        )
        dl = re.findall(r"/download/([0-9a-f]+)", res.text)[0]
        self.assertEqual(client.get(f"/download/{dl}").status_code, 200)
        self.assertEqual(_temp_files() - before, set(), "files must be deleted after download")
        self.assertIn("noindex", client.get(f"/download/{dl}").text)


class SalesTaxTests(unittest.TestCase):
    def _orders(self):
        df = pd.read_csv(io.BytesIO(get_sample_file("sales-tax")[0]))
        return build_order_table(df)

    def test_state_normalization(self):
        self.assertEqual(normalize_state("California"), "CA")
        self.assertEqual(normalize_state(" ny "), "NY")
        self.assertEqual(normalize_state("D.C."), "DC")
        self.assertEqual(normalize_state(""), "")

    def test_multiline_orders_collapse_and_totals_tie(self):
        orders, info = self._orders()
        self.assertEqual(info["source_rows"], 10)
        self.assertEqual(info["orders"], 9)
        self.assertEqual(round(orders["tax"].sum(), 2), info["source_tax_total"])
        self.assertIn(UNKNOWN, set(orders["state"]))
        self.assertIn(NON_US, set(orders["state"]))

    def test_excel_export_and_report(self):
        import tempfile

        orders, info = self._orders()
        out = Path(tempfile.mkdtemp()) / "t.xlsx"
        summary, report = export_sales_tax_excel(orders, out, info)
        wb = openpyxl.load_workbook(out)
        self.assertEqual(wb.sheetnames, ["Tax by State", "By State and Month", "Orders", "Checks"])
        self.assertTrue(report.allow_download)
        self.assertFalse(report.passed)  # unknown-state warning present
        self.assertAlmostEqual(summary["Tax Collected"].sum(), 70.08, places=2)

    def test_repeated_order_tax_counted_once(self):
        df = pd.DataFrame(
            {
                "Order ID": ["A", "A", "B"],
                "Ship State": ["TX", "TX", "OH"],
                "Tax": [5.0, 5.0, 2.0],
                "Subtotal": [50.0, 50.0, 20.0],
            }
        )
        orders, info = build_order_table(df)
        self.assertEqual(info["repeated_tax_orders"], 1)
        self.assertEqual(round(orders["tax"].sum(), 2), 7.0)

    def test_missing_columns_gives_clear_error(self):
        from app.core.exceptions import ToolProcessingError

        with self.assertRaises(ToolProcessingError):
            build_order_table(pd.DataFrame({"foo": [1]}))


if __name__ == "__main__":
    unittest.main()


class NewMarketplaceTests(unittest.TestCase):
    SLUGS = ["ebay", "walmart", "poshmark", "depop", "mercari"]

    def test_samples_detect_and_balance(self):
        from app.parsers import detect_parser

        for slug in self.SLUGS:
            data, _, _ = get_sample_file(slug)
            df = pd.read_csv(io.BytesIO(data))
            parser = detect_parser(df, kind="marketplace")
            self.assertIsNotNone(parser, slug)
            self.assertEqual(parser.PARSER_INFO.slug, slug)
            out = parser.normalize(df)
            self.assertGreater(len(out), 0, slug)
            gap = (out.gross + out.shipping + out.tax - out.fees - out.refunds - out.net).abs().max()
            self.assertLess(gap, 0.011, f"{slug} sample does not balance")

    def test_existing_samples_still_detected_as_themselves(self):
        from app.parsers import detect_parser

        for slug in ["etsy", "amazon", "shopify", "stripe", "tiktok-shop", "whatnot", "faire", "gumroad"]:
            df = pd.read_csv(io.BytesIO(get_sample_file(slug)[0]))
            self.assertEqual(detect_parser(df, kind="marketplace").PARSER_INFO.slug, slug)

    def test_ebay_payouts_skipped_and_refund_reverses(self):
        from app.parsers import ebay

        df = pd.read_csv(io.BytesIO(get_sample_file("ebay")[0]))
        out = ebay.normalize(df)
        self.assertEqual(len(out), 6)  # 7 rows minus the payout row
        self.assertGreater(out.refunds.sum(), 0)

    def test_walmart_skips_tax_and_groups_components(self):
        from app.parsers import walmart

        df = pd.read_csv(io.BytesIO(get_sample_file("walmart")[0]))
        out = walmart.normalize(df)
        self.assertEqual(round(out.net.sum(), 2), 125.37)
        self.assertEqual(out.tax.sum(), 0)

    def test_new_marketplace_pages_nav_and_footer(self):
        client = TestClient(main.app)
        home = client.get("/").text
        for path in ("/ebay-payout-to-quickbooks", "/walmart-marketplace-payout-to-quickbooks", "/mercari-sales-to-quickbooks"):
            self.assertEqual(client.get(path).status_code, 200)
            self.assertIn(f'href="{path}"', home)  # linked from the footer and home
        self.assertIn("<footer", home)
        self.assertIn("/privacy", home)
        self.assertIn("Menu", home)  # mobile menu present


class ToolPageSeoTests(unittest.TestCase):
    def test_every_tool_page_has_rich_content(self):
        import json as _json

        from app.core.registry import registry

        client = TestClient(main.app)
        for tool in registry.all():
            html = client.get(tool.href).text
            for heading in ("How to use it", "Common problems and fixes", "Frequently asked questions", "Quick links"):
                self.assertIn(heading, html, f"{tool.slug}: {heading}")
            types = {_json.loads(b)["@type"] for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)}
            self.assertTrue({"FAQPage", "HowTo", "SoftwareApplication", "BreadcrumbList"} <= types, tool.slug)


class NoIndexSwitchTests(unittest.TestCase):
    def test_noindex_switch_blocks_everything(self):
        from app.routes.discovery import build_robots

        client = TestClient(main.app)
        original = config.NOINDEX
        try:
            config.NOINDEX = True
            self.assertEqual(build_robots(), "User-agent: *\nDisallow: /\n")
            html = client.get("/etsy-payout-to-quickbooks").text
            self.assertIn('content="noindex, follow"', html)
            self.assertNotIn('rel="canonical"', html)
        finally:
            config.NOINDEX = original
        self.assertIn("Sitemap:", build_robots())
