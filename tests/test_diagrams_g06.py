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


SVG = ROOT / "diagrams" / "G06.svg"
NOTES = ROOT / "diagrams" / "G06-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def block_fields(root):
    boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
    texts = root.findall("svg:text", NS)
    blocks = []
    for left, top, right, bottom in boxes:
        blocks.append(tuple(node.text for node in texts
                            if left < int(node.attrib["x"]) < right
                            and top < int(node.attrib["y"]) < bottom))
    return blocks


class TestDiagramsG06(unittest.TestCase):

    def test_BB_G06_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g06_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g06())

    def test_BB_G06_002_intact_chain_hash_matching(self):
        root = ET.parse(SVG).getroot()
        blocks = block_fields(root)
        self.assertEqual(len(blocks), 6)
        self.assertEqual(tuple(block[0] for block in blocks[:3]),
                         ("Block A", "Block B", "Block C"))
        self.assertEqual(blocks[0][1], "Previous hash: not shown")
        for earlier, later in zip(blocks[:2], blocks[1:3]):
            self.assertEqual(earlier[3].removeprefix("Block hash: "),
                             later[1].removeprefix("Previous hash: "))
        self.assertIn("Illustrative hashes.", SVG.read_text())

    def test_BB_G06_003_changed_block_and_broken_link(self):
        root = ET.parse(SVG).getroot()
        original_a, original_b, original_c, altered_a, altered_b, altered_c = block_fields(root)
        self.assertEqual(original_a, altered_a)
        self.assertEqual(original_c, altered_c)
        self.assertEqual(original_b[:2], altered_b[:2])
        self.assertEqual(altered_b[2], "Transactions changed")
        self.assertNotEqual(original_b[3], altered_b[3])
        self.assertEqual(altered_a[3].removeprefix("Block hash: "),
                         altered_b[1].removeprefix("Previous hash: "))
        self.assertNotEqual(altered_b[3].removeprefix("Block hash: "),
                            altered_c[1].removeprefix("Previous hash: "))
        self.assertIn("Mismatch: Block C still records Block B's old hash.", SVG.read_text())
        self.assertIn("Rewriting a valid chain also requires new proof of work.", SVG.read_text())

    def test_BB_G06_004_dimensions_and_accessibility(self):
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

    def test_BB_G06_005_notes_and_caveats(self):
        notes = NOTES.read_text()
        for token in (
            "# G06 — Blocks and cryptographic hash linkage",
            "Part II — II.2 Blockchain and distributed nodes",
            "computed from its block header",
            "Merkle root",
            "not calculated",
            "256-bit values",
            "actual stored",
            "hashing alone does not",
            "proof-of-work requirements",
            "broken candidate chain",
            "No claim of absolute immutability",
        ):
            self.assertIn(token, notes)

    def test_WB_G06_006_link_geometry_and_legibility(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 6)
        for upper, lower in zip(boxes[:3], boxes[3:]):
            self.assertEqual((upper[0], upper[2]), (lower[0], lower[2]))
            self.assertLess(upper[3], lower[1])
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        heads = root.findall("svg:polygon", NS)
        actual_tips = {tuple(map(int, head.attrib["points"].split()[0].split(",")))
                       for head in heads}
        # Three matching links, but no arrowhead at the stale reference.
        self.assertEqual(actual_tips, {(720, 350), (1340, 350), (720, 715)})
        labels = [node.text for node in root.findall("svg:text", NS)]
        self.assertEqual(labels.count("×"), 1)
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G06_007_corruption_rejected(self):
        for filename in ("G06.svg", "G06-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G06_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G06.svg", "diagrams/G06-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G06_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G06_010_frozen_g05_preserved(self):
        # Digests from the presenter-approved freeze at dbd3aba.
        for filename, expected in (
            ("G05.svg", "bf3ae0f5d9e697e5099dc387c0e2d24657a2cc80d3f8fcb02747fb86d30f13a1"),
            ("G05-notes.md", "9d8fb904b857274bbb3b4fe3fb07641bc55b9c57c2dfaef78ddcb1fbd818daef"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
