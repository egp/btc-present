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


SVG = ROOT / "diagrams" / "G05.svg"
NOTES = ROOT / "diagrams" / "G05-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


class TestDiagramsG05(unittest.TestCase):

    def test_BB_G05_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g05_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g05())

    def test_BB_G05_002_roles_and_distinct_responsibilities(self):
        root = ET.parse(SVG).getroot()
        nodes = root.findall("svg:text", NS)
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        expected = (
            ("Wallets", "Prepare transactions", "Sign with private keys",
             "or use a separate signer"),
            ("Full node network", "Independently validate", "transactions and blocks",
             "Relay eligible data"),
            ("Miners", "Compete using", "proof of work", "Propose blocks"),
            ("Block explorers", "Index and display ledger data", "for people to inspect"),
        )
        self.assertEqual(len(boxes), len(expected))
        for (left, top, right, bottom), labels in zip(boxes, expected):
            actual = [node.text for node in nodes
                      if left < int(node.attrib["x"]) < right
                      and top < int(node.attrib["y"]) < bottom]
            self.assertEqual(tuple(actual), labels)

    def test_WB_G05_003_information_flow_and_arrow_direction(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))

        def endpoint(x, y):
            matches = [i for i, (left, top, right, bottom) in enumerate(boxes)
                       if ((x in (left, right) and top < y < bottom) or
                           (y in (top, bottom) and left < x < right))]
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        lines = root.findall("svg:line", NS)[:4]
        heads = root.findall("svg:polygon", NS)
        self.assertEqual(len(heads), 4)
        edges = []
        for line, head in zip(lines, heads):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            points = [tuple(map(int, point.split(",")))
                      for point in head.attrib["points"].split()]
            self.assertEqual(points[0], (x2, y2))
            # Base lies behind the tip in the direction of flow.
            for x, y in points[1:]:
                self.assertGreater((x2 - x1) * (x2 - x) + (y2 - y1) * (y2 - y), 0)
            edges.append((endpoint(x1, y1), endpoint(x2, y2)))
        self.assertEqual(edges, [(0, 1), (2, 1), (1, 2), (1, 3)])
        labels = [node.text for node in root.findall("svg:text", NS)]
        for token in ("Signed", "transactions", "Proposed", "blocks",
                      "Transactions", "Ledger data"):
            self.assertIn(token, labels)

    def test_BB_G05_004_dimensions_and_accessibility(self):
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

    def test_BB_G05_005_notes_and_caveats(self):
        notes = NOTES.read_text()
        for token in (
            "# G05 — Bitcoin network roles",
            "Part II — II.2 Blockchain and distributed nodes",
            "does not literally hold coins",
            "miners cannot make invalid transactions valid",
            "replacement for independent validation",
            "Watch-only wallets cannot sign",
            "local relay and mempool policies",
            "Mining pool participants",
            "node count is not a vote",
            "functions, not four necessarily separate machines",
        ):
            self.assertIn(token, notes)

    def test_WB_G05_006_geometry_and_legibility(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 4)
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for a, b in zip(boxes[:2], boxes[1:3]):
            self.assertLess(a[2], b[0])
            self.assertEqual((a[1], a[3]), (b[1], b[3]))
        self.assertGreater(boxes[3][1], boxes[1][3])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G05_007_corruption_rejected(self):
        for filename in ("G05.svg", "G05-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G05_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G05.svg", "diagrams/G05-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G05_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G05_010_frozen_g04_preserved(self):
        # Digests from the presenter-approved freeze at ccef846.
        for filename, expected in (
            ("G04.svg", "f26131df7c6671163c74e3dc351397793bbb4e835d7864738b41583afb0db39d"),
            ("G04-notes.md", "5797b34d46d9ac6b2b367d5aa3ffb0950bc62f1bc96c08773be3c172613b9b05"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
