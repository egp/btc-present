from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_diagrams  # noqa: E402


class TestDiagramsG01(unittest.TestCase):

    def test_BB_G01_001_check_passes(self):
        generate_diagrams.check(ROOT)

    def test_BB_G01_002_svg_is_exact_expected_bytes(self):
        expected = generate_diagrams.render_g01_svg()
        actual = (ROOT / "diagrams" / "G01.svg").read_bytes()
        self.assertEqual(actual, expected)

    def test_BB_G01_003_title_and_core_labels_present(self):
        svg = (ROOT / "diagrams" / "G01.svg").read_text()
        for token in (
            "G01 — Three functions of money",
            "Money",
            "Medium of Exchange",
            "Unit of Account",
            "Store of Value",
        ):
            self.assertIn(token, svg)

    def test_BB_G01_004_examples_present(self):
        svg = (ROOT / "diagrams" / "G01.svg").read_text()
        for token in (
            "Used to buy and sell",
            "Prices are quoted in it",
            "Can carry purchasing power over time",
            "pay a grocery bill",
            "bread costs 3 dollars",
            "save for next month",
        ):
            self.assertIn(token, svg)

    def test_BB_G01_005_dimensions_correct(self):
        svg = (ROOT / "diagrams" / "G01.svg").read_text()
        self.assertIn('width="1920"', svg)
        self.assertIn('height="1080"', svg)
        self.assertIn('viewBox="0 0 1920 1080"', svg)

    def test_BB_G01_006_notes_present_and_synchronized(self):
        notes = (ROOT / "diagrams" / "G01-notes.md").read_text()
        for token in (
            "# G01 — Three functions of money",
            "Part I — I.2 Money versus wealth",
            "medium of exchange",
            "unit of account",
            "store of value",
        ):
            self.assertIn(token, notes)

    def test_WB_G01_007_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "diagrams").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "diagrams" / "G01.svg", root / "diagrams" / "G01.svg")
            shutil.copyfile(ROOT / "diagrams" / "G01-notes.md", root / "diagrams" / "G01-notes.md")
            (root / "diagrams" / "G01.svg").write_text("corrupted\n")
            with self.assertRaises(ValueError):
                generate_diagrams.check(root)

    def test_WB_G01_008_regenerate_writes_expected_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = generate_diagrams.regenerate(root)
            self.assertEqual(
                tuple(p.relative_to(root).as_posix() for p in outputs),
                ("diagrams/G01.svg", "diagrams/G01-notes.md"),
            )
            generate_diagrams.check(root)

    def test_WB_G01_009_no_external_dependencies_in_svg(self):
        import xml.etree.ElementTree as ET

        root = ET.parse(ROOT / "diagrams" / "G01.svg").getroot()
        self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")

        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(tag, {
                "image", "script", "foreignObject", "style"
            })

            for name, value in element.attrib.items():
                if name.rsplit("}", 1)[-1] in {"href", "src"}:
                    self.assertTrue(value.startswith("#"), value)

                self.assertNotIn("http://", value.lower())
                self.assertNotIn("https://", value.lower())
                self.assertNotIn("url(", value.lower())

    def test_WB_G01_010_prior_chart_artifacts_preserved(self):
        completed = subprocess.run(
            [sys.executable, "scripts/generate_charts.py", "--check"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            completed.returncode, 0,
            msg=completed.stdout + completed.stderr
        )


if __name__ == "__main__":
    unittest.main()
