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


SVG = ROOT / "diagrams" / "G07.svg"
NOTES = ROOT / "diagrams" / "G07-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def card_fields(root):
    boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
    texts = root.findall("svg:text", NS)
    return [tuple(node.text for node in texts
                  if left < int(node.attrib["x"]) < right
                  and top < int(node.attrib["y"]) < bottom)
            for left, top, right, bottom in boxes]


class TestDiagramsG07(unittest.TestCase):

    def test_BB_G07_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g07_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g07())

    def test_BB_G07_002_same_candidate_block_rejected_atomically(self):
        root = ET.parse(SVG).getroot()
        cards = card_fields(root)
        self.assertEqual(len(cards), 6)
        self.assertEqual(cards[:3], [
            ("Before the block", "X present in UTXO set", "Available to spend"),
            ("Process payment A", "Remove X from working set", "Add A's spendable outputs"),
            ("Check payment B", "X now absent", "Reject entire block"),
        ])
        for token in (
            "Both reference output X (transaction ID + output index)",
            "Case 1 — A and B in the same candidate block",
            "Discard all tentative changes from this candidate block.",
        ):
            self.assertIn(token, SVG.read_text())

    def test_BB_G07_003_successive_blocks_and_independent_enforcement(self):
        root = ET.parse(SVG).getroot()
        cards = card_fields(root)
        self.assertEqual(cards[3:], [
            ("Accept block N with A", "Remove X from UTXO set", "Add A's spendable outputs"),
            ("After block N", "X absent from UTXO set", "A's new outputs recorded"),
            ("Check block N+1 with B", "X still absent", "Reject block N+1"),
        ])
        for token in (
            "Case 2 — Successive blocks on the same chain",
            "Block N remains in this chain; the later block is rejected.",
            "Miners propose blocks, but full nodes enforce the spending rule independently.",
            "Competing branches may each contain one spend",
        ):
            self.assertIn(token, SVG.read_text())

    def test_BB_G07_004_dimensions_and_accessibility(self):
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

    def test_BB_G07_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G07 — The double-spend problem",
            "Part I — I.7 Bitcoin as an alternative",
            "Part II — II.3 Mining and double-spending",
            "Miners propose blocks, but full nodes enforce the spending rule independently.",
            "transaction identifier (TXID) and output index",
            "temporary working view of the UTXO set",
            "entire candidate block invalid, not just B",
            "tentative changes from the invalid block are discarded",
            "That later block is invalid; block N remains connected",
            "each branch is validated against its own predecessor state",
            "reorganization can undo earlier state changes",
            "do not guarantee absolute finality",
            "first payment seen must win",
            "not consensus acceptance of a block",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G07_006_validation_sequence_geometry(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 6)

        def endpoint(x, y):
            matches = [i for i, (left, top, right, bottom) in enumerate(boxes)
                       if ((x in (left, right) and top < y < bottom) or
                           (y in (top, bottom) and left < x < right))]
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        lines = root.findall("svg:line", NS)
        heads = root.findall("svg:polygon", NS)
        self.assertEqual(len(heads), 4)
        self.assertEqual(len(lines), 4)
        edges = []
        for line, head in zip(lines, heads):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            points = [tuple(map(int, point.split(",")))
                      for point in head.attrib["points"].split()]
            self.assertEqual(points[0], (x2, y2))
            edges.append((endpoint(x1, y1), endpoint(x2, y2)))
        self.assertEqual(edges, [(0, 1), (1, 2), (3, 4), (4, 5)])
        for upper, lower in zip(boxes[:3], boxes[3:]):
            self.assertEqual((upper[0], upper[2]), (lower[0], lower[2]))
            self.assertLess(upper[3], lower[1])
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G07_007_corruption_rejected(self):
        for filename in ("G07.svg", "G07-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G07_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G07.svg", "diagrams/G07-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G07_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G07_010_frozen_g06_preserved(self):
        # Digests from the presenter-approved freeze at 9c3a754.
        for filename, expected in (
            ("G06.svg", "50b9d05ddb5fcc01c96fedc1f5bb9a8f715c58384b7662631429382106c04720"),
            ("G06-notes.md", "7231646e4343277f0dee2b29a2bfd92adc78a22c4611b00027b2440c3be3c934"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
