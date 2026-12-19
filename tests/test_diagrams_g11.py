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


SVG = ROOT / "diagrams" / "G11.svg"
NOTES = ROOT / "diagrams" / "G11-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def inside_text(root, box):
    left, top, right, bottom = box
    return tuple(node.text for node in root.findall("svg:text", NS)
                 if left < int(node.attrib["x"]) < right
                 and top < int(node.attrib["y"]) < bottom)


class TestDiagramsG11(unittest.TestCase):

    def test_BB_G11_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g11_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g11())

    def test_BB_G11_002_signing_inputs_and_public_payload(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(inside_text(root, boxes[0]), (
            "Signer", "Private key", "Secret", "Transaction", "details",
            "Create signature", "using transaction data", "Private key stays secret.",
        ))
        self.assertEqual(inside_text(root, boxes[4]), (
            "Signed transaction", "Transaction details", "Public key",
            "Digital signature", "No private key",
        ))

    def test_BB_G11_003_independent_authorization_checks_and_failure(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(inside_text(root, boxes[5]), (
            "Independent full node",
            "Public key matches", "the spending condition",
            "Signature verifies", "against transaction data",
            "Both checks must pass.",
        ))
        labels = [node.text for node in root.findall("svg:text", NS)]
        for label in (
            "Single-key native SegWit example (continuing G10)",
            "If either check fails, the node rejects the transaction.",
            "Changing a signed payment amount or recipient invalidates the signature.",
            "A valid signature is necessary but not sufficient: all other transaction rules must also pass.",
        ):
            self.assertIn(label, labels)

    def test_BB_G11_004_dimensions_and_accessibility(self):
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

    def test_BB_G11_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G11 — Digital signing and signature verification",
            "Part II — II.5 Public and private keys",
            "(P2WPKH)",
            "earlier unspent transaction output",
            "hash of the provided public key matches that output's spending condition",
            "does not need the private key",
            "Each full node independently checks",
            "SIGHASH_ALL without SIGHASH_ANYONECANPAY",
            "including their amounts and spending conditions",
            "does not sign every serialized byte",
            "not the signer's identity, legal title, informed consent or absence of theft",
            "successful authorization does not guarantee inclusion or confirmation",
            "No actual key material or transaction data",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G11_006_data_flow_and_layout(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 8)

        def contained(child, parent):
            l, t, r, b = boxes[child]
            L, T, R, B = boxes[parent]
            self.assertTrue(L < l < r < R)
            self.assertTrue(T < t < b < B)

        for child in (1, 2, 3):
            contained(child, 0)
        for child in (6, 7):
            contained(child, 5)
        self.assertLess(boxes[0][2], boxes[4][0])
        self.assertLess(boxes[4][2], boxes[5][0])
        self.assertLess(boxes[1][2], boxes[2][0])
        self.assertLess(boxes[6][3], boxes[7][1])
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)

        def on_boundary(x, y, box):
            l, t, r, b = box
            return ((x in (l, r) and t < y < b) or
                    (y in (t, b) and l < x < r))

        arrows = [line for line in root.findall("svg:line", NS)
                  if line.attrib["stroke-width"] == "4"]
        heads = root.findall("svg:polygon", NS)
        expected_edges = [(0, 4), (4, 5), (1, 3), (2, 3)]
        self.assertEqual(len(arrows), len(expected_edges))
        self.assertEqual(len(heads), len(expected_edges))
        for line, head, (source, destination) in zip(arrows, heads, expected_edges):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            self.assertTrue(on_boundary(x1, y1, boxes[source]))
            self.assertTrue(on_boundary(x2, y2, boxes[destination]))
            tip, rear1, rear2 = [tuple(map(int, pair.split(",")))
                                 for pair in head.attrib["points"].split()]
            self.assertEqual(tip, (x2, y2))
            if x1 == x2:
                self.assertTrue(y1 < rear1[1] == rear2[1] < y2)
                self.assertTrue(rear1[0] < x2 < rear2[0])
            else:
                self.assertEqual(y1, y2)
                self.assertTrue(x1 < rear1[0] == rear2[0] < x2)
                self.assertTrue(rear1[1] < y2 < rear2[1])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G11_007_corruption_rejected(self):
        for filename in ("G11.svg", "G11-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G11_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G11.svg", "diagrams/G11-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G11_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G11_010_frozen_g10_preserved(self):
        # Digests from the presenter-approved freeze at 08634da.
        for filename, expected in (
            ("G10.svg", "29ed73b832aeaf58fe98a80ff57b9373a54a117f9bd90b8c26eb328f1bbcb4b9"),
            ("G10-notes.md", "63221fc5d59e5df6bc6ea90697bb80759b146a9e5fc9d4f131fa883c41268c8b"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
