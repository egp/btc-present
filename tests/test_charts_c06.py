"""M05/C06: nominal annual gold prices, exact values and logarithmic display."""
import csv
import hashlib
import io
import json
import math
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import generate_charts as charts

RAW = (ROOT / 'data/derived/ds04-gold-annual.csv').read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}


def changed_csv(row, column, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[row][column] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c06_model(charts.load_gold(RAW))


class GoldChartTests(unittest.TestCase):
    def test_BB_C06_001_source_fingerprint(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS04']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(RAW.splitlines()), 51)

    def test_BB_C06_002_coverage_and_sources(self):
        points = charts.load_gold(RAW)
        self.assertEqual(tuple(p.year for p in points), tuple(range(1975, 2025)))
        self.assertEqual(tuple(p.source for p in points),
                         ('USGS_DS140',) * 48 + ('USGS_MCS2026',) * 2)

    def test_BB_C06_003_exact_prices_including_bread_gap(self):
        points = charts.load_gold(RAW)
        expected = {1975: Fraction(10089190287, 62500000),
                    1978: Fraction(6045738303, 31250000),
                    1979: Fraction(19225836597, 62500000),
                    2023: Fraction(1945), 2024: Fraction(2388)}
        for p in points:
            self.assertIsInstance(p.usd_per_troy_ounce, Fraction)
            self.assertGreater(p.usd_per_troy_ounce, 0)
            if p.year in expected:
                self.assertEqual(p.usd_per_troy_ounce, expected[p.year])

    def test_BB_C06_004_reject_bad_schema_and_coverage(self):
        loader = charts.load_gold
        for raw in (changed_csv(0, 2, 'wrong'), changed_csv(2, 0, '1975'),
                    changed_csv(49, 1, 'USGS_DS140'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                loader(raw)

    def test_WB_C06_001_reject_invalid_prices(self):
        loader = charts.load_gold
        for value in ('0', '-1', '1/0', '', '1.25', 'nan'):
            with self.assertRaises(ValueError):
                loader(changed_csv(50, 2, value))

    def test_WB_C06_002_model_log_axis_and_exact_values(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C06')
        self.assertEqual((chart.x_min, chart.x_max), (1975, 2024))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(100), Fraction(3000)))
        self.assertEqual(tuple((p.year, p.value) for p in chart.points),
                         tuple((p.year, p.usd_per_troy_ounce) for p in charts.load_gold(RAW)))
        self.assertTrue(all(isinstance(p.value, Fraction) for p in chart.points))
        self.assertTrue(all(chart.y_min <= p.value <= chart.y_max for p in chart.points))

    def test_WB_C06_003_model_reject_invalid_points(self):
        points = charts.load_gold(RAW)
        for bad in (points[:-1], tuple(reversed(points)),
                    (replace(points[0], usd_per_troy_ounce=Fraction(0)),) + points[1:],
                    points[:-1] + (replace(points[-1], usd_per_troy_ounce=Fraction(3001)),),
                    points[:-1] + (replace(points[-1], source='USGS_DS140'),)):
            with self.assertRaises(ValueError):
                charts.c06_model(bad)

    def test_BB_C06_005_svg_dimensions_and_accessibility(self):
        root = ET.fromstring(charts.render_c06_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C06_004_complete_logarithmic_series_geometry(self):
        chart = model()
        root = ET.fromstring(charts.render_c06_svg(chart))
        lines = root.findall('.//s:polyline', NS)
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0].attrib['id'], 'C06-series')
        xy = [tuple(map(float, p.split(','))) for p in lines[0].attrib['points'].split()]
        self.assertEqual(len(xy), 50)
        for (x, y), p in zip(xy, chart.points):
            self.assertAlmostEqual(x, 230 + (p.year - 1975) / 49 * 1510, places=2)
            expected_y = 802 - math.log(float(p.value / 100)) / math.log(30) * 564
            self.assertAlmostEqual(y, expected_y, places=2)
        self.assertTrue(any(b[1] > a[1] for a, b in zip(xy, xy[1:])))

    def test_BB_C06_006_visible_labels_and_log_scale(self):
        root = ET.fromstring(charts.render_c06_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS))
        for label in ('1975', '2024', '$161.43', '$2,388.00', 'USGS', 'troy ounce',
                      'logarithmic', '2025', 'nominal'):
            self.assertIn(label.lower(), visible.lower())

    def test_BB_C06_007_notes_sources_and_limitations(self):
        notes = charts.render_c06_notes(model()).decode('utf-8')
        for label in ('C06', 'I.4', '1975', '2024', '2025', '1978', '1979',
                      'USGS', 'Data Series 140', 'Mineral Commodity Summaries',
                      'troy ounce', 'logarithmic', 'nominal', 'rational arithmetic',
                      'retail', 'preliminary', 'purchasing power'):
            self.assertIn(label.lower(), notes.lower())

    def test_WB_C06_005_deterministic_retained_artifacts(self):
        outputs = charts.c06_outputs(ROOT)
        self.assertEqual(outputs, charts.c06_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C06.svg', 'charts/C06-notes.md'})
        self.assertEqual(outputs['charts/C06.svg'], charts.render_c06_svg(model()))
        self.assertEqual(outputs['charts/C06-notes.md'], charts.render_c06_notes(model()))
        prior = (charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | charts.c03_outputs(ROOT)
                 | charts.c04_outputs(ROOT) | charts.c05_outputs(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C06_008_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / 'data/derived/ds04-gold-annual.csv').write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c06_outputs(root)


if __name__ == '__main__':
    unittest.main()
