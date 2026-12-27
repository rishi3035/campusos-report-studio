import io
import json
import unittest
from pathlib import Path
from pypdf import PdfReader
from campusos_reports import prepare, render_editor, render_pdf

EXAMPLES = Path(__file__).parent / "examples"


class Reports(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((EXAMPLES / "scan.json").read_text())
        self.profile = json.loads((EXAMPLES / "agency.json").read_text())

    def test_branding_cannot_replace_scan(self):
        for key, value in (("score", 100), ("findings", []), ("logo", "https://example.com/a.png"),
                           ("primary", "bad")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare(self.data, client="Example", profile={key: value})

    def test_only_approved_fields(self):
        row = self.data["scan"]["findings"][0]
        row["evidence"] = {"private": "PRIVATE_EVIDENCE"}
        self.data["scan"]["user_id"] = "PRIVATE_USER"
        self.data["scan"]["raw_results"] = {"secret": "PRIVATE_DATA"}
        row["title"] = "</script><script>unsafe</script>"
        html = render_editor(self.data, client="Test")
        self.assertNotIn("PRIVATE_", html)
        self.assertNotIn(row["title"], html)
        self.assertIn(r"\u003c/script>", html)

    def test_unfinished(self):
        self.data["scan"]["status"] = "running"
        with self.assertRaises(ValueError):
            prepare(self.data, client="Example")

    def test_empty_scan(self):
        self.data["scan"]["findings"] = []
        self.data.pop("summary")
        data = prepare(self.data, client="Test")
        self.assertEqual(data["scan"]["highestSeverity"], "NONE")
        self.assertEqual(data["scan"]["totalFindings"], 0)

    def test_brand_isolation_and_pdf(self):
        self.profile["client"] = "Previous Client"
        doc = PdfReader(io.BytesIO(render_pdf(self.data, client="First College", profile=self.profile)))
        text = "".join(p.extract_text() for p in doc.pages)
        self.assertEqual(len(doc.pages), 8)
        self.assertIn("First College", text)
        self.assertIn("Northwind", text)
        self.assertNotIn("Previous Client", text)
        self.assertIn("Missing referrer policy", text)
        self.assertIn("/Annots", doc.pages[1])
        second = render_editor(self.data, client="Second College")
        for name in ["First College", "Previous Client", "Northwind"]:
            self.assertNotIn(name, second)

    def test_more_than_three_findings(self):
        template = self.data["scan"]["findings"][0]
        self.data["scan"]["findings"] = [dict(template, title=f"Item {i}") for i in range(4)]
        doc = PdfReader(io.BytesIO(render_pdf(self.data, client="Sample")))
        self.assertEqual(len(doc.pages), 16)
        self.assertIn("Item 3", doc.pages[2].extract_text())
        self.assertIn("Item 3", doc.pages[-1].extract_text())

    def test_overflow_stops_export(self):
        self.data["scan"]["findings"][0]["description"] = "Long text. " * 2000
        with self.assertRaisesRegex(ValueError, "Too much content"):
            render_pdf(self.data, client="Test")
