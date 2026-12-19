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


SVG = ROOT / "diagrams" / "G04.svg"
NOTES = ROOT / "diagrams" / "G04-notes.md"
NS = {"svg": "http://www.w3.org/2000/svg"}


def bounds(rect):
    x, y, width, height = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
    return x, y, x + width, y + height


class TestDiagramsG04(unittest.TestCase):

    def test_BB_G04_001_expected_artifacts(self):
        generate_diagrams.check(ROOT)
        self.assertEqual(SVG.read_bytes(), generate_diagrams.render_g04_svg())
        self.assertEqual(NOTES.read_bytes(), generate_diagrams.notes_g04())

    def test_BB_G04_002_authority_and_independent_validation(self):
        labels = [node.text for node in ET.parse(SVG).getroot().findall("svg:text", NS)]
        for token in (
            "Centralized ledger",
            "Distributed ledger (Bitcoin)",
            "Institution",
            "Authoritative ledger",
            "Shadow DB",
            "Replica",
            "Backup DB",
            "Recovery copy",
            "Copies",
            "Clients rely on the institution's record.",
            "Full nodes independently verify updates",
            "and maintain their own ledger views.",
            "A ledger can have many copies and still be centrally controlled.",
        ):
            self.assertIn(token, labels)
        self.assertEqual(labels.count("Validates updates"), 4)

    def test_WB_G04_003_distinct_network_topologies(self):
        root = ET.parse(SVG).getroot()
        # Ignore background and the two panel borders.
        nodes = list(map(bounds, root.findall("svg:rect", NS)[3:]))
        self.assertEqual(len(nodes), 10)

        def endpoint(x, y):
            matches = []
            for i, (left, top, right, bottom) in enumerate(nodes):
                if ((x in (left, right) and top < y < bottom) or
                        (y in (top, bottom) and left < x < right)):
                    matches.append(i)
            self.assertEqual(len(matches), 1, (x, y))
            return matches[0]

        edges = set()
        copy_edges = set()
        for line in root.findall("svg:line", NS):
            x1, y1, x2, y2 = (int(line.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            edge = tuple(sorted((endpoint(x1, y1), endpoint(x2, y2))))
            if "stroke-dasharray" in line.attrib:
                copy_edges.add(edge)
            else:
                edges.add(edge)
        self.assertEqual(edges, {
            (0, 3), (1, 3), (2, 3),  # Clients connect to the institution.
            (6, 7), (6, 8), (7, 9), (8, 9), (7, 8),  # Illustrative peer links.
        })
        self.assertEqual(copy_edges, {(3, 4), (3, 5)})
        self.assertTrue(edges.isdisjoint(copy_edges))

    def test_BB_G04_004_dimensions_and_accessibility(self):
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

    def test_BB_G04_005_notes_and_caveats(self):
        notes = NOTES.read_text()
        for token in (
            "# G04 — Centralized versus distributed ledgers",
            "Part I — I.6 Trust",
            "Part II — II.2 Blockchain and distributed nodes",
            "one logical authority",
            "shadow database (replica)",
            "backup database",
            "not independent record authorities",
            "recovery/failover",
            "temporarily have different valid views",
            "greatest accumulated proof of work",
            "node count is not a voting mechanism",
            "Pruned full nodes",
            "does not imply zero trust",
            "legal protections",
        ):
            self.assertIn(token, notes)

    def test_WB_G04_006_panel_geometry_and_legibility(self):
        root = ET.parse(SVG).getroot()
        boxes = list(map(bounds, root.findall("svg:rect", NS)))
        self.assertEqual(len(boxes), 13)
        left, right = boxes[1:3]
        self.assertLess(left[2], right[0])
        for panel, group in ((left, boxes[3:9]), (right, boxes[9:])):
            for box in group:
                self.assertLess(panel[0], box[0])
                self.assertLess(panel[1], box[1])
                self.assertGreater(panel[2], box[2])
                self.assertGreater(panel[3], box[3])
        for node in root.findall("svg:text", NS):
            self.assertGreaterEqual(int(node.attrib["font-size"]), 32)
            self.assertTrue(0 < int(node.attrib["x"]) < 1920)
            self.assertTrue(0 < int(node.attrib["y"]) < 1080)

    def test_WB_G04_007_corruption_rejected(self):
        for filename in ("G04.svg", "G04-notes.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate_diagrams.regenerate(root)
                (root / "diagrams" / filename).write_bytes(b"corrupted\n")
                with self.assertRaisesRegex(ValueError, filename.replace(".", r"\.")):
                    generate_diagrams.check(root)

    def test_WB_G04_008_regeneration_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            names = tuple(p.relative_to(root).as_posix() for p in outputs)
            for name in ("diagrams/G04.svg", "diagrams/G04-notes.md"):
                self.assertIn(name, names)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            generate_diagrams.check(root)
            self.assertEqual(generate_diagrams.regenerate(root), outputs)
            generate_diagrams.check(root)

    def test_WB_G04_009_no_external_dependencies_in_svg(self):
        root = ET.parse(SVG).getroot()
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {"image", "script", "foreignObject", "style"})
            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)
                for token in ("http://", "https://", "url("):
                    self.assertNotIn(token, value.lower())

    def test_WB_G04_010_frozen_g03_preserved(self):
        # Digests from the presenter-approved freeze at e64d0f9.
        for filename, expected in (
            ("G03.svg", "e20f965627320d8a5c8062c82770599aa6469640f09947d84efdb9734f16b452"),
            ("G03-notes.md", "dc618dcbb0d35ed0b9e35b95d97ed9eb49250df08cdc0cd0f5e277ea4e048415"),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    hashlib.sha256((ROOT / "diagrams" / filename).read_bytes()).hexdigest(),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
