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


SVG = ROOT / "diagrams" / "G13.svg"
NOTES = ROOT / "diagrams" / "G13-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def inside_text(root, box):
    left, top, right, bottom = box
    return tuple(node.text for node in root.findall("svg:text", NS)
                 if left < int(node.attrib["x"]) < right
                 and top < int(node.attrib["y"]) < bottom)


class TestDiagramsG13(unittest.TestCase):

    def test_BB_G13_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g13_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g13())

    def test_BB_G13_002_ledger_wallet_and_signer_roles(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 5)
        self.assertEqual(inside_text(root, boxes[0]), (
            "Bitcoin network", "Full node", "Blockchain", "Transaction history",
            "UTXO set", "Tracks unspent outputs", "Ledger and validation",
        ))
        self.assertEqual(inside_text(root, boxes[3]), (
            "Wallet software", "Watch-only example", "Public keys and metadata",
            "Calculates balance", "Builds transactions", "Broadcasts after signing",
            "No private signing keys",
        ))
        self.assertEqual(inside_text(root, boxes[4]), (
            "Hardware signer", "Signing device", "Protects private keys",
            "Review recipient, amount", "and fee on the device",
            "Sign after approval", "Private keys stay here",
        ))

    def test_BB_G13_003_public_data_and_authorization_flows(self):
        root = ET.parse(SVG).getroot()
        texts = root.findall("svg:text", NS)
        labels = [node.text for node in texts]
        for label in (
            "Example: wallet software with a separate hardware signing device.",
            "The ledger records spendable outputs. The signer holds keys, not bitcoin.",
            "The wallet can monitor funds even when the signer is disconnected.",
            "Observation does not require private keys. Spending requires authorization.",
        ):
            self.assertIn(label, labels)

        # Associate flow labels with their own horizontal gap and arrow height.
        arrows = [line for line in root.findall("svg:line", NS)
                  if line.attrib["stroke-width"] == "4"]
        expected = (("Transaction", "data"), ("Signed", "transaction"),
                    ("Unsigned", "transaction"), ("Signatures",))
        self.assertEqual(len(arrows), len(expected))
        for arrow, wanted in zip(arrows, expected):
            x1, y, x2 = (int(arrow.attrib[k]) for k in ("x1", "y1", "x2"))
            lo, hi = sorted((x1, x2))
            above = sorted((node for node in texts
                            if lo < int(node.attrib["x"]) < hi
                            and y - 100 < int(node.attrib["y"]) < y),
                           key=lambda n: int(n.attrib["y"]))
            self.assertEqual(tuple(node.text for node in above), wanted)

    def test_BB_G13_004_dimensions_and_accessibility(self):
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

    def test_BB_G13_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G13 — Blockchain, wallet software and hardware signer",
            "Part II — II.6 Transactions and wallets; II.7",
            "screenshots deferred under D56",
            "independently validates its active chain",
            "Those displays are not themselves the funds",
            "Disconnecting the hardware signer does not remove the outputs from the ledger",
            "Review the destination, amount and fee",
            "returns signatures, not the private keys themselves",
            "all required authorizations",
            "full-service software wallet may also manage private signing keys",
            "trust and privacy implications differ",
            "partially signed Bitcoin transaction (PSBT)",
            "not necessarily air-gapped",
            "not confirmation of the transaction",
            "No actual keys, recovery phrases",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G13_006_bidirectional_topology_and_layout(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 5)

        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for child in (1, 2):
            l, t, r, b = boxes[child]
            L, T, R, B = boxes[0]
            self.assertTrue(L < l < r < R)
            self.assertTrue(T < t < b < B)
        self.assertLess(boxes[1][3], boxes[2][1])
        self.assertLess(boxes[0][2], boxes[3][0])
        self.assertLess(boxes[3][2], boxes[4][0])
        for i in (3, 4):
            self.assertEqual((boxes[0][1], boxes[0][3]), (boxes[i][1], boxes[i][3]))

        def endpoint(x, y):
            matches = [i for i, (l, t, r, b) in enumerate(boxes)
                       if x in (l, r) and t < y < b]
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        arrows = [line for line in root.findall("svg:line", NS)
                  if line.attrib["stroke-width"] == "4"]
        heads = root.findall("svg:polygon", NS)
        self.assertEqual(len(arrows), 4)
        self.assertEqual(len(heads), 4)
        edges = []
        for line, head in zip(arrows, heads):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            self.assertEqual(y1, y2)
            tip, rear1, rear2 = [tuple(map(int, pair.split(",")))
                                 for pair in head.attrib["points"].split()]
            self.assertEqual(tip, (x2, y2))
            if x1 < x2:
                self.assertTrue(x1 < rear1[0] == rear2[0] < x2)
            else:
                self.assertTrue(x2 < rear1[0] == rear2[0] < x1)
            self.assertTrue(rear1[1] < y2 < rear2[1])
            edges.append((endpoint(x1, y1), endpoint(x2, y2)))
        self.assertEqual(edges, [(0, 3), (3, 0), (3, 4), (4, 3)])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G13_007_corruption_rejected(self):
        for filename in ("G13.svg", "G13-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G13_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G13.svg", "diagrams/G13-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G13_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G13_010_frozen_g12_preserved(self):
        # Digests from the presenter-approved freeze at bb45560.
        for filename, expected in (
            ("G12.svg", "87d54c7019ab1378048984164b6e681de05799aaeb36941d4eb0fb59aed1fbf2"),
            ("G12-notes.md", "6711e7640bb3c5ae8107a06cb53253bd1ebebd3794d5df8a49e48977518914f4"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
