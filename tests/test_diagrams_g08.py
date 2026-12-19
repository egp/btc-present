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


SVG = ROOT / "diagrams" / "G08.svg"
NOTES = ROOT / "diagrams" / "G08-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def cards(root):
    boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
    texts = root.findall("svg:text", NS)
    return [tuple(node.text for node in texts
                  if left < int(node.attrib["x"]) < right
                  and top < int(node.attrib["y"]) < bottom)
            for left, top, right, bottom in boxes]


class TestDiagramsG08(unittest.TestCase):

    def test_BB_G08_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g08_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g08())

    def test_BB_G08_002_proof_of_work_and_independent_validation(self):
        root = ET.parse(SVG).getroot()
        self.assertEqual(cards(root)[:3], [
            ("Miners search", "Try many header hashes", "until hash ≤ target"),
            ("Miners propose a block", "Successful hash meets target", "Proof is easy to check"),
            ("Full nodes verify", "Check proof of work", "and every consensus rule"),
        ])
        self.assertIn("Full nodes select the valid chain with the greatest cumulative work.",
                      SVG.read_text())

    def test_BB_G08_003_work_totals_selection_and_confirmations(self):
        root = ET.parse(SVG).getroot()
        values = cards(root)
        self.assertEqual(len(values), 11)
        self.assertEqual(values[3], ("Common", "block"))
        a, b = values[4:7], values[8:10]
        self.assertEqual([card[0] for card in a], ["Block A1", "Block A2", "Block A3"])
        self.assertEqual([card[0] for card in b], ["Block B1", "Block B2"])
        work_a = sum(int(card[-1].split()[0]) for card in a)
        work_b = sum(int(card[-1].split()[0]) for card in b)
        self.assertGreater(work_a, work_b)
        self.assertEqual(values[7], (f"{work_a} work units", "Selected"))
        self.assertEqual(values[10], (f"{work_b} work units", "Valid, not selected"))
        self.assertEqual(a[0][1], "Payment here")
        self.assertIn(f"Payment: {len(a)} confirmations (its block + {len(a)-1} following)",
                      SVG.read_text())
        self.assertIn("illustrative work unit", SVG.read_text())
        self.assertIn("do not guarantee finality", SVG.read_text())

    def test_BB_G08_004_dimensions_and_accessibility(self):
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

    def test_BB_G08_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G08 — Proof of work, chain selection and confirmations",
            "Part II — II.3 Mining and double-spending",
            "at or below the target",
            "not a vote by node count",
            "common ancestor's work is shared",
            "containing block counts as one confirmation",
            "derived from its proof-of-work target",
            "More blocks need not mean more cumulative work",
            "Invalid chains are never selected merely because of claimed work",
            "A reorganization can remove or change confirmations",
            "does not quantify probabilities",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G08_006_branch_geometry_and_legibility(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 11)

        def endpoint(x, y):
            matches = [i for i, (left, top, right, bottom) in enumerate(boxes)
                       if ((x in (left, right) and top < y < bottom) or
                           (y in (top, bottom) and left < x < right))]
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        edges = []
        for line in root.findall("svg:line", NS):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            edges.append((endpoint(x1, y1), endpoint(x2, y2)))
        self.assertEqual(edges, [(0, 1), (1, 2), (3, 4), (3, 8), (4, 5), (5, 6), (8, 9)])
        self.assertEqual(len(root.findall("svg:polygon", NS)), 2)
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G08_007_corruption_rejected(self):
        for filename in ("G08.svg", "G08-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G08_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G08.svg", "diagrams/G08-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G08_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G08_010_frozen_g07_preserved(self):
        # Digests from the presenter-approved freeze at f4c6b42.
        for filename, expected in (
            ("G07.svg", "58106e772f2291dc4bc94afc393bc2c27a796dd7ba1976e0a33475ccb6b9fe34"),
            ("G07-notes.md", "72cbee89155f315d38e929ce2dfec3f0a635ba2719ae42f24b4f3917963e9694"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
