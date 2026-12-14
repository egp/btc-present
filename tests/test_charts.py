"""M05/C01: exact model, deterministic SVG, synchronized interpretation."""
import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import generate_charts as charts

RAW = (ROOT / 'data/derived/ds01-cpi-u-annual.csv').read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}


def changed_csv(row, column, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[row][column] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c01_model(charts.load_cpi(RAW))


class ChartTests(unittest.TestCase):
    def test_BB_C01_001_frozen_source(self):
        manifest = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS01']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), manifest['derived_sha256'])
        self.assertEqual(len(RAW.splitlines()), 82)

    def test_BB_C01_002_all_years_and_exact_endpoints(self):
        points = charts.load_cpi(RAW)
        self.assertEqual(tuple(p.year for p in points), tuple(range(1945, 2026)))
        self.assertEqual(points[0].purchasing_power, Fraction(1))
        self.assertEqual(points[-1].purchasing_power, Fraction(53975, 965829))
        self.assertEqual(points[-1].cpi, Fraction(321943, 1000))
        self.assertTrue(all(isinstance(p.purchasing_power, Fraction) for p in points))

    def test_BB_C01_003_partial_year(self):
        points = charts.load_cpi(RAW)
        self.assertEqual([p.months for p in points], [12] * 80 + [11])
        with self.assertRaises(ValueError):
            charts.load_cpi(changed_csv(81, 1, '12'))

    def test_BB_C01_004_reject_bad_schema_or_coverage(self):
        for raw in (changed_csv(0, 2, 'wrong'), changed_csv(2, 0, '1945'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.subTest(raw=raw[:80]), self.assertRaises(ValueError):
                charts.load_cpi(raw)

    def test_WB_C01_001_reject_invalid_or_inconsistent_rationals(self):
        for col, val in ((2, '0'), (2, '1/0'), (3, '-1'), (3, '1'), (4, '100')):
            with self.subTest(col=col, val=val), self.assertRaises(ValueError):
                charts.load_cpi(changed_csv(81, col, val))

    def test_WB_C01_002_model_linear_zero_baseline(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C01')
        self.assertEqual((chart.x_min, chart.x_max), (1945, 2025))
        self.assertEqual(chart.y_min, Fraction(0))
        self.assertGreaterEqual(chart.y_max, max(p.purchasing_power for p in chart.points))
        self.assertEqual(len(chart.points), 81)
        self.assertIn('1945', chart.y_label)
        self.assertIn('CPI', chart.source)
        self.assertIn('11', chart.caveat)
        self.assertIn('2025', chart.caveat)

    def test_BB_C01_005_svg_dimensions_and_accessibility(self):
        root = ET.fromstring(charts.render_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual(root.attrib['width'], '1920')
        self.assertEqual(root.attrib['height'], '1080')
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C01_003_svg_complete_series(self):
        root = ET.fromstring(charts.render_svg(model()))
        line = root.find(".//s:polyline[@id='C01-series']", NS)
        self.assertIsNotNone(line)
        pairs = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
        self.assertEqual(len(pairs), 81)
        self.assertTrue(all(a[0] < b[0] for a, b in zip(pairs, pairs[1:])))
        self.assertLess(pairs[0][1], pairs[-1][1])
        self.assertTrue(all(0 <= x <= 1920 and 0 <= y <= 1080 for x, y in pairs))

    def test_BB_C01_006_svg_visible_labels_and_caveat(self):
        root = ET.fromstring(charts.render_svg(model()))
        visible = ' '.join(''.join(e.itertext()) for e in root.findall('.//s:text', NS))
        for label in ('1945', '2025', '$1.00', '$0.056', '94.4%', 'CPI', '11'):
            self.assertIn(label, visible)

    def test_BB_C01_007_notes_match_chart(self):
        notes = charts.render_notes(model()).decode('utf-8')
        for label in ('C01', 'I.4', '1945', '2025', '$1.00', '$0.056', '94.4%', '11', 'CPI', 'FRED'):
            self.assertIn(label, notes)
        self.assertIn('not', notes.lower())

    def test_WB_C01_004_deterministic_outputs(self):
        first = charts.c01_outputs(ROOT)
        self.assertEqual(first, charts.c01_outputs(ROOT))
        self.assertEqual(set(first), {'charts/C01.svg', 'charts/C01-notes.md'})
        self.assertEqual(first['charts/C01.svg'], charts.render_svg(model()))
        self.assertEqual(first['charts/C01-notes.md'], charts.render_notes(model()))

    def test_BB_C01_008_offline_check_rejects_corruption(self):
        outputs = charts.c01_outputs(ROOT)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, contents in outputs.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(contents)
            charts.check_outputs(root, outputs)
            path = root / 'charts/C01.svg'
            path.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                charts.check_outputs(root, outputs)
            self.assertEqual(path.read_bytes(), b'corrupt')
            path.unlink()
            with self.assertRaises(ValueError):
                charts.check_outputs(root, outputs)
            self.assertFalse(path.exists())


if __name__ == '__main__':
    unittest.main()
