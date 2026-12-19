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


SVG = ROOT / "diagrams" / "G09.svg"
NOTES = ROOT / "diagrams" / "G09-notes.md"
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


class TestDiagramsG09(unittest.TestCase):

    def test_BB_G09_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g09_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g09())

    def test_BB_G09_002_proposal_review_and_voluntary_adoption(self):
        root = ET.parse(SVG).getroot()
        self.assertEqual(cards(root)[:3], [
            ("Propose a change", "New consensus rule", "Open for review"),
            ("Review and test", "Publish optional software", "No forced adoption"),
            ("Node operators choose", "Run existing or", "changed rules"),
        ])
        self.assertIn("Publishing software does not automatically change the rules other nodes enforce.",
                      SVG.read_text())

    def test_BB_G09_003_same_candidate_distinct_rule_outcomes(self):
        root = ET.parse(SVG).getroot()
        self.assertEqual(cards(root)[3:], [
            ("Miner proposes block", "Subsidy above", "existing limit", "Valid proof of work"),
            ("Full node: existing rules", "Checks existing subsidy limit", "Block exceeds limit"),
            ("Full node: changed rules", "Checks changed subsidy limit", "Block meets new limit"),
            ("Block rejected", "Even with valid proof of work"),
            ("May accept block", "Only if all other rules pass"),
        ])
        for token in (
            "Hypothetical change",
            "Developers cannot force other nodes to change their rules.",
            "Incompatible rules can lead to separate chains.",
        ):
            self.assertIn(token, SVG.read_text())

    def test_BB_G09_004_dimensions_and_accessibility(self):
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

    def test_BB_G09_005_notes_and_caveats(self):
        notes = " ".join(NOTES.read_text().split())
        for token in (
            "# G09 — Consensus rules and software changes",
            "Part II — II.4 Consensus and software changes",
            "Software maintenance can improve",
            "without changing which blocks and transactions are valid",
            "consensus changes may also have activation conditions",
            "hard-fork-type change",
            "permitted subsidy plus fees",
            "soft fork instead tightens validity rules",
            "Not every upgrade causes a chain split",
            "cannot force another node to accept",
            "cumulative work",
            "not a guarantee that any particular monetary rule will never change",
            "Technical references",
        ):
            self.assertIn(token, notes)

    def test_WB_G09_006_independent_validation_topology(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)[1:]))
        self.assertEqual(len(boxes), 8)

        def endpoint(x, y):
            matches = [i for i, (left, top, right, bottom) in enumerate(boxes)
                       if ((x in (left, right) and top < y < bottom) or
                           (y in (top, bottom) and left < x < right))]
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        lines = root.findall("svg:line", NS)
        heads = root.findall("svg:polygon", NS)
        self.assertEqual(len(lines), 6)
        self.assertEqual(len(heads), 6)
        edges = []
        for line, head in zip(lines, heads):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            self.assertEqual(tuple(map(int, head.attrib["points"].split()[0].split(","))),
                             (x2, y2))
            edges.append((endpoint(x1, y1), endpoint(x2, y2)))
        self.assertEqual(edges, [(0, 1), (1, 2), (3, 4), (3, 5), (4, 6), (5, 7)])
        for left, top, right, bottom in boxes:
            self.assertTrue(0 < left < right < 1920)
            self.assertTrue(0 < top < bottom < 1080)
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G09_007_corruption_rejected(self):
        for filename in ("G09.svg", "G09-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G09_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G09.svg", "diagrams/G09-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G09_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G09_010_frozen_g08_preserved(self):
        # Digests from the presenter-approved freeze at e3fbdf2.
        for filename, expected in (
            ("G08.svg", "48b1dd2262858ea5b8024fb3f4f261c4bc6f5f0ed3e4475dd40986680c0e1d98"),
            ("G08-notes.md", "1d5c9ee6d1c807f028d1faef6bd6724450f5f9fe2abd9652dcd724728cdf955c"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
