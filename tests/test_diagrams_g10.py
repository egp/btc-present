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


SVG = ROOT / "diagrams" / "G10.svg"
NOTES = ROOT / "diagrams" / "G10-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


class TestDiagramsG10(unittest.TestCase):

    def test_BB_G10_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g10_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g10())

    def test_BB_G10_002_distinct_keys_and_address(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        texts = root.findall("svg:text", NS)
        cards = [tuple(node.text for node in texts
                       if left < int(node.attrib["x"]) < right
                       and top < int(node.attrib["y"]) < bottom)
                 for left, top, right, bottom in boxes]
        self.assertEqual(cards, [
            ("Private key", "Secret number", "Used to sign", "spending transactions", "KEEP SECRET"),
            ("Public key", "Derived from private key", "Used to verify", "digital signatures", "NOT SECRET"),
            ("Receiving address", "Encodes a", "public-key hash", "Payment destination", "SHARE TO RECEIVE"),
        ])

    def test_BB_G10_003_derivation_scope_and_security(self):
        root = ET.parse(SVG).getroot()
        labels = [node.text for node in root.findall("svg:text", NS)]
        for token in (
            "Example: a single-key receiving address using native SegWit key-hash.",
            "Elliptic-curve",
            "math",
            "Hash and",
            "encode",
            "Forward derivation is easy.",
            "Recovering the private key from the public key is computationally infeasible",
            "with known classical methods.",
            "Share the receiving address — never the private key or recovery words.",
        ):
            self.assertIn(token, labels)

    def test_BB_G10_004_dimensions_and_accessibility(self):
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

    def test_BB_G10_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G10 — Private keys, public keys and Bitcoin addresses",
            "Part II — II.5 Public and private keys",
            "not a resettable website password",
            "computationally infeasible with known classical methods",
            "(P2WPKH)",
            "HASH160 (RIPEMD-160 of SHA-256)",
            "Bech32",
            "Encoding itself is reversible",
            "not universally hashes of a single public key",
            "sharing or reusing public information can reduce privacy",
            "No actual keys, recovery material, addresses or transaction identifiers",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G10_006_forward_derivation_topology_and_layout(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 3)
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for a, b in zip(boxes, boxes[1:]):
            self.assertLess(a[2], b[0])
            self.assertEqual((a[1], a[3]), (b[1], b[3]))

        # The thicker lines run between the boxes; thin lines are card dividers.
        lines = [line for line in root.findall("svg:line", NS)
                 if line.attrib.get("stroke-width") == "4"]
        heads = root.findall("svg:polygon", NS)
        self.assertEqual(len(lines), 2)
        self.assertEqual(len(heads), 2)
        for index, (line, head) in enumerate(zip(lines, heads)):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            self.assertEqual((x1, x2), (boxes[index][2], boxes[index + 1][0]))
            self.assertEqual(y1, y2)
            self.assertTrue(boxes[index][1] < y1 < boxes[index][3])
            tip, rear1, rear2 = [tuple(map(int, pair.split(",")))
                                 for pair in head.attrib["points"].split()]
            self.assertEqual(tip, (x2, y2))
            self.assertTrue(x1 < rear1[0] == rear2[0] < x2)
            self.assertTrue(rear1[1] < y2 < rear2[1])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G10_007_corruption_rejected(self):
        for filename in ("G10.svg", "G10-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G10_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G10.svg", "diagrams/G10-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G10_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G10_010_frozen_g09_preserved(self):
        # Digests from the presenter-approved freeze at 96bd153.
        for filename, expected in (
            ("G09.svg", "99ed1c4c8998394c82e0231712e97035f8a63db0f79c92e16b9dc19fd9f5414f"),
            ("G09-notes.md", "bdede21696500d0e5b54abcf12081e787134574061425fd8ef31bcde0abb1eee"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
