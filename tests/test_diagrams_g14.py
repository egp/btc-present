from __future__ import annotations

import hashlib
from itertools import combinations
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_diagrams  # noqa: E402


SVG = ROOT / "diagrams" / "G14.svg"
NOTES = ROOT / "diagrams" / "G14-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def inside_text(root, box):
    left, top, right, bottom = box
    return tuple(node.text for node in root.findall("svg:text", NS)
                 if left < int(node.attrib["x"]) < right
                 and top < int(node.attrib["y"]) < bottom)


class TestDiagramsG14(unittest.TestCase):

    def test_BB_G14_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g14_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g14())

    def test_BB_G14_002_all_distinct_authorized_pairs(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 10)
        key_cards = [inside_text(root, box) for box in boxes[1:4]]
        self.assertEqual(key_cards, [("Key A",), ("Key B",), ("Key C",)])
        keys = [card[0].split()[-1] for card in key_cards]
        self.assertEqual(len(set(keys)), 3)
        pair_cards = [inside_text(root, box) for box in boxes[4:7]]
        self.assertEqual(pair_cards,
                         [(" + ".join(pair),) for pair in combinations(keys, 2)])
        labels = [node.text for node in root.findall("svg:text", NS)]
        self.assertIn("2-of-3 spending condition", labels)
        self.assertIn("Any two can authorize a spend", labels)
        self.assertIn("One key alone is insufficient.", labels)

    def test_BB_G14_003_recovery_threshold_and_compromise(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(inside_text(root, boxes[8]), (
            "One key unavailable", "Two usable keys remain", "Threshold met",
        ))
        self.assertEqual(inside_text(root, boxes[9]), (
            "Two keys unavailable", "One usable key remains", "Not enough keys",
        ))
        labels = [node.text for node in root.findall("svg:text", NS)]
        for label in (
            "If unavailable keys cannot be recovered",
            "Recovery also requires the wallet configuration and spending policy.",
            "A lost device is not a lost key if a usable backup can restore it.",
            "Anyone controlling two authorized keys can authorize spending.",
        ):
            self.assertIn(label, labels)

    def test_BB_G14_004_dimensions_and_accessibility(self):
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

    def test_BB_G14_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G14 — Multisignature authorization and recovery",
            "Part II — II.8 Multisignature and inheritance",
            "copies of the same key do not satisfy this distinct-key threshold",
            "other two usable signing keys can still meet the threshold",
            "required wallet configuration",
            "required passphrase",
            "Someone who compromises two can meet the spending threshold",
            "all cosigner public key information and derivation paths",
            "Cryptographic authority to spend is distinct from legal entitlement",
            "no alternative recovery branch, timelock path or other spending condition",
            "Three devices containing the same key are not three distinct keys",
            "Changing a spending policy does not rewrite already-created outputs",
            "No recovery service or particular custody arrangement is recommended",
            "No actual key material",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G14_006_threshold_card_layout(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 10)
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)

        def contained(child, parent):
            l, t, r, b = boxes[child]
            L, T, R, B = boxes[parent]
            self.assertTrue(L < l < r < R)
            self.assertTrue(T < t < b < B)

        for i in range(1, 7):
            contained(i, 0)
        for i in (8, 9):
            contained(i, 7)
        self.assertLess(boxes[0][2], boxes[7][0])
        self.assertEqual((boxes[0][1], boxes[0][3]), (boxes[7][1], boxes[7][3]))
        for row in ((1, 2, 3), (4, 5, 6)):
            for a, b in zip(row, row[1:]):
                self.assertLess(boxes[a][2], boxes[b][0])
                self.assertEqual((boxes[a][1], boxes[a][3]), (boxes[b][1], boxes[b][3]))
        for a, b in zip((1, 2, 3), (4, 5, 6)):
            self.assertEqual((boxes[a][0], boxes[a][2]), (boxes[b][0], boxes[b][2]))
            self.assertLess(boxes[a][3], boxes[b][1])
        self.assertLess(boxes[8][3], boxes[9][1])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G14_007_corruption_rejected(self):
        for filename in ("G14.svg", "G14-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G14_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G14.svg", "diagrams/G14-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G14_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G14_010_frozen_g13_preserved(self):
        # Digests from the presenter-approved freeze at f06c675.
        for filename, expected in (
            ("G13.svg", "e3620d5719ca30a89ccce89e891f396b4f8646ff3fb40aca051d3cc2b4733340"),
            ("G13-notes.md", "622df1938975f6351ef8f35869b22531758efc97842f0a7103fac45871d82bf2"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
