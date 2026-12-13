import tempfile
import unittest
from pathlib import Path

from signal_engine.analytics import detect_anomalies
from signal_engine.gtm import audit_container
from signal_engine.report import save_report
from signal_engine.tracking import compare_events, detect_tags, ga4_events
from signal_engine.web import inspect_html, normalize_url


class WebTests(unittest.TestCase):
    def test_html(self):
        data = inspect_html('<title>Home</title><h1>Home</h1><img src="a.png"><a href="/about">About</a><a href="/private?token=abc">Private</a>',
                            'https://example.com/')
        self.assertEqual(data["internal_links"], ["https://example.com/about"])
        self.assertEqual(data["images_without_alt"], 1)
        self.assertIn("description_missing", {f["code"] for f in data["findings"]})

    def test_url(self):
        self.assertEqual(normalize_url("example.com"), "https://example.com")
        with self.assertRaises(ValueError):
            normalize_url("ftp://example.com")


class TrackingTests(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(detect_tags("GTM-ABC123 G-ABCD1234")["gtm"], ["GTM-ABC123"])

    def test_network(self):
        events = ga4_events("https://www.google-analytics.com/g/collect?tid=G-ABCD1234",
                            "en=page_view\nen=page_view")
        self.assertEqual(len(events), 2)
        self.assertEqual(compare_events(events, [{"event": "page_view", "max": 1}])[0]["status"], "excess")
        self.assertEqual(ga4_events("https://evil.example/g/collect?en=page_view"), [])

    def test_missing(self):
        self.assertEqual(compare_events([], [{"event": "generate_lead"}])[0]["status"], "missing")


class OtherTests(unittest.TestCase):
    def test_gtm(self):
        data = audit_container({"containerVersion": {"tag": [{"name": "Example"}]}})
        self.assertEqual(data["findings"][0]["code"], "no_firing_trigger")

    def test_anomaly(self):
        rows = [("2026-01-01", 100), ("2026-01-02", 100), ("2026-01-03", 20)]
        self.assertEqual(detect_anomalies(rows, 2)[0]["change_pct"], -80)

    def test_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.html"
            save_report({"test": "<script>alert(1)</script>"}, path)
            self.assertNotIn("<script>", path.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                save_report({}, path)


if __name__ == "__main__":
    unittest.main()
