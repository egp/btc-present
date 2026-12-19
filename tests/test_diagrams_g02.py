from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_diagrams  # noqa: E402


SVG = ROOT / "diagrams" / "G02.svg"
NOTES = ROOT / "diagrams" / "G02-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


class TestDiagramsG02(unittest.TestCase):

    def test_BB_G02_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g02_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g02())

    def test_BB_G02_002_core_concepts(self):
        svg = SVG.read_text()
        for token in (
            "G02 — Money versus wealth",
            "Money is one kind of asset, not the whole of wealth.",
            "Assets with economic value",
            "Money",
            "Other assets",
            "Net wealth = total value of assets − debts.",
        ):
            self.assertIn(token, svg)

    def test_BB_G02_003_examples(self):
        svg = SVG.read_text()
        for token in (
            "Generally accepted for payment",
            "Currency (notes and coins)",
            "Spendable bank deposits",
            "Homes and real estate",
            "Shares in businesses",
            "Gift cards (restricted use)",
        ):
            self.assertIn(token, svg)

    def test_BB_G02_004_dimensions_and_accessibility(self):
        root = ET.parse(SVG).getroot()
        self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
        for name, expected in (
            ("width", "1920"), ("height", "1080"),
            ("viewBox", "0 0 1920 1080"), ("role", "img"),
            ("aria-labelledby", "title desc"),
        ):
            self.assertEqual(root.attrib[name], expected)
        self.assertEqual(root.find("svg:title", NS).attrib["id"], "title")
        self.assertEqual(root.find("svg:desc", NS).attrib["id"], "desc")

    def test_BB_G02_005_notes_and_limitations(self):
        notes = NOTES.read_text()
        for token in (
            "# G02 — Money versus wealth",
            "Part I — I.2 Money versus wealth",
            "not every asset is money",
            "restricted claim on the issuer",
            "subtract debts",
            "areas do not represent quantities",
            "Asset values can change",
        ):
            self.assertIn(token, notes)

    def test_WB_G02_006_nested_assets_geometry(self):
        root = ET.parse(SVG).getroot()
        boxes = root.findall("svg:rect", NS)
        self.assertEqual(len(boxes), 4)

        def bounds(rect):
            x, y, w, h = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
            return x, y, x + w, y + h

        outer, money, other = map(bounds, boxes[1:])
        for inner in (money, other):
            self.assertLess(outer[0], inner[0])
            self.assertLess(outer[1], inner[1])
            self.assertGreater(outer[2], inner[2])
            self.assertGreater(outer[3], inner[3])
        self.assertLess(money[2], other[0])
        self.assertEqual(money[1], other[1])
        self.assertEqual(money[3], other[3])

    def test_WB_G02_007_corruption_rejected(self):
        for filename in ("G02.svg", "G02-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G02_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G02.svg", "diagrams/G02-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G02_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G02_010_frozen_g01_preserved(self):
        # Digests from the presenter-approved freeze at 7303252.
        for filename, expected in (
            ("G01.svg", "e9a5208671d4c7a52439b27e318e34d6897f82763326549d29e739e5239b3bf5"),
            ("G01-notes.md", "c220acb9b106741c840ed3c70424d52a6ad62a9775f99db34ea9edcb666c4d42"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
