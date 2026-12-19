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


SVG = ROOT / "diagrams" / "G12.svg"
NOTES = ROOT / "diagrams" / "G12-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


def inside_text(root, box):
    left, top, right, bottom = box
    return tuple(node.text for node in root.findall("svg:text", NS)
                 if left < int(node.attrib["x"]) < right
                 and top < int(node.attrib["y"]) < bottom)


class TestDiagramsG12(unittest.TestCase):

    def test_BB_G12_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g12_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g12())

    def test_BB_G12_002_previous_outputs_and_new_outputs(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 6)
        self.assertEqual([inside_text(root, box) for box in boxes[:2]], [
            ("Earlier output 1", "60,000 sats"),
            ("Earlier output 2", "40,000 sats"),
        ])
        self.assertEqual([inside_text(root, box) for box in boxes[3:]], [
            ("Payment A", "50,000 sats"),
            ("Payment B", "20,000 sats"),
            ("Spender's change", "29,000 sats"),
        ])
        labels = [node.text for node in root.findall("svg:text", NS)]
        self.assertIn("Both consumed in full.", labels)
        self.assertIn("Change is a new unspent output.", labels)

    def test_BB_G12_003_exact_change_and_fee_conservation(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))

        def satoshis(label):
            self.assertTrue(label.endswith(" sats"))
            return int(label[:-5].replace(",", "").replace("−", "-"))

        total_inputs = sum(satoshis(inside_text(root, box)[-1]) for box in boxes[:2])
        outputs = [satoshis(inside_text(root, box)[-1]) for box in boxes[3:]]
        total_payments = sum(outputs[:2])
        change = outputs[2]
        fee = total_inputs - sum(outputs)
        self.assertEqual((total_inputs, total_payments, fee, change),
                         (100_000, 70_000, 1_000, 29_000))
        self.assertEqual(change, total_inputs - total_payments - fee)
        self.assertEqual(inside_text(root, boxes[2]), (
            "Construct transaction",
            "Total inputs", f"{total_inputs:,} sats",
            "Total payments", f"−{total_payments:,} sats",
            "Fee", f"−{fee:,} sats",
            "Change", f"{change:,} sats",
        ))
        labels = [node.text for node in root.findall("svg:text", NS)]
        self.assertIn("Change = total inputs − total payments − fee", labels)
        self.assertIn(
            f"{total_inputs:,} sats − {total_payments:,} sats − {fee:,} sats = {change:,} sats",
            labels,
        )
        self.assertIn(
            "After accounting for the payments and the miner's fee, the remaining value becomes change.",
            labels,
        )

    def test_BB_G12_004_dimensions_and_accessibility(self):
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

    def test_BB_G12_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G12 — Transaction inputs, outputs, change and fees",
            "Part II — II.6 Transactions and wallets",
            "not paid to the recipients or spent on the fee",
            "not an unspent piece of either old output",
            "input value is allocated among the two payments, the miner's fee and the change",
            "fee to 1,100 sats reduces the change to 28,900 sats",
            "transaction records three new outputs",
            "network can independently calculate the fee",
            "block's separate coinbase transaction",
            "change = total inputs − total payments − fee",
            "fee = total inputs − total new outputs",
            "100,000 = 50,000 + 20,000 + 29,000 + 1,000",
            "active-chain UTXO set",
            "not necessarily confirmed",
            "not observed transactions, exchange rates or fee recommendations",
            "An exact match can avoid creating a change output",
            "No actual keys, addresses or transaction identifiers",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G12_006_transaction_topology_and_layout(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 6)
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for i in (0, 1):
            self.assertLess(boxes[i][2], boxes[2][0])
        for i in (3, 4, 5):
            self.assertLess(boxes[2][2], boxes[i][0])
        self.assertLess(boxes[0][3], boxes[1][1])
        self.assertLess(boxes[3][3], boxes[4][1])
        self.assertLess(boxes[4][3], boxes[5][1])

        def endpoint(x, y):
            matches = [i for i, (l, t, r, b) in enumerate(boxes)
                       if x in (l, r) and t < y < b]
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        arrows = [line for line in root.findall("svg:line", NS)
                  if line.attrib["stroke-width"] == "4"]
        heads = root.findall("svg:polygon", NS)
        self.assertEqual(len(arrows), 5)
        self.assertEqual(len(heads), 5)
        edges = []
        for line, head in zip(arrows, heads):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            self.assertEqual(y1, y2)
            self.assertLess(x1, x2)
            tip, rear1, rear2 = [tuple(map(int, pair.split(",")))
                                 for pair in head.attrib["points"].split()]
            self.assertEqual(tip, (x2, y2))
            self.assertTrue(x1 < rear1[0] == rear2[0] < x2)
            self.assertTrue(rear1[1] < y2 < rear2[1])
            edges.append((endpoint(x1, y1), endpoint(x2, y2)))
        self.assertEqual(edges, [(0, 2), (1, 2), (2, 3), (2, 4), (2, 5)])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G12_007_corruption_rejected(self):
        for filename in ("G12.svg", "G12-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G12_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G12.svg", "diagrams/G12-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G12_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G12_010_frozen_g11_preserved(self):
        # Digests from the presenter-approved freeze at ada5730.
        for filename, expected in (
            ("G11.svg", "98405447317730b623b5c771a30e62a2a8bb961ef5fd1d93893d3b6b16f88331"),
            ("G11-notes.md", "37c489b6cd5cb4489c2caab86243ce321e212c7199bd0036e8c407be1b40e784"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
