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


SVG = ROOT / "diagrams" / "G03.svg"
NOTES = ROOT / "diagrams" / "G03-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


class TestDiagramsG03(unittest.TestCase):

    def test_BB_G03_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g03_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g03())

    def test_BB_G03_002_distinct_concepts(self):
        root = ET.parse(SVG).getroot()
        labels = [n.text for n in root.findall("svg:text", NS)]
        for concept in ("Ownership", "Custody", "Possession", "Control"):
            self.assertEqual(labels.count(concept), 1)
        self.assertIn("Practical control does not establish legal ownership.", labels)

    def test_BB_G03_003_questions_and_car_examples(self):
        root = ET.parse(SVG).getroot()
        text_nodes = root.findall("svg:text", NS)
        pairs = (
            ("Ownership", "Who has legal ownership", "You own the car."),
            ("Custody", "Who is entrusted with", "The shop looks after"),
            ("Possession", "Who physically holds", "The shop physically"),
            ("Control", "Who can actually use,", "A mechanic with the key"),
        )
        for i, expected in enumerate(pairs):
            with self.subTest(concept=expected[0]):
                y = 260 + i * 165
                row = [n.text for n in text_nodes if y < int(n.attrib["y"]) < y + 145]
                for token in expected:
                    self.assertIn(token, row)

    def test_BB_G03_004_dimensions_and_accessibility(self):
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

    def test_BB_G03_005_notes_and_caveats(self):
        notes = NOTES.read_text()
        for token in (
            "# G03 — Ownership, custody, possession and control",
            "Part I — I.5 Where is wealth stored?",
            "both custody",
            "does not give the mechanic ownership",
            "A bank deposit is normally a claim on a bank",
            "Physical possession does not map literally",
            "authorize a spend is distinct from",
            "legal entitlement to the funds",
        ):
            self.assertIn(token, notes)

    def test_WB_G03_006_row_geometry_and_legibility(self):
        root = ET.parse(SVG).getroot()
        boxes = root.findall("svg:rect", NS)
        self.assertEqual(len(boxes), 5)
        last_bottom = 0
        for rect in boxes[1:]:
            x, y, w, h = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
            self.assertGreater(x, 0)
            self.assertLess(x + w, 1920)
            self.assertGreater(y, last_bottom)
            self.assertLess(y + h, 1080)
            last_bottom = y + h
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertGreater(int(node.attrib["x"]), 0)
            self.assertLess(int(node.attrib["x"]), 1920)
            self.assertGreater(int(node.attrib["y"]), 0)
            self.assertLess(int(node.attrib["y"]), 1080)

    def test_WB_G03_007_corruption_rejected(self):
        for filename in ("G03.svg", "G03-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G03_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G03.svg", "diagrams/G03-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G03_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G03_010_frozen_g02_preserved(self):
        # Digests from the presenter-approved freeze at 89a406e.
        for filename, expected in (
            ("G02.svg", "eb8a88faf63122571d29dc99c9b97ffa31a3220dfff2c722be79026b951b6149"),
            ("G02-notes.md", "6dd418fa83c5bfbc857c90d933c9d4a42cb3109d5d8531930888c075ec8dbc46"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
