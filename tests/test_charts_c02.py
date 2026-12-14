"""M05/C02: reciprocal CPI basket cost, chart geometry and notes."""
import hashlib
import json
import shutil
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


def model():
    return charts.c02_model(charts.load_cpi(RAW))


def visible(root):
    return ' '.join(''.join(e.itertext()) for e in root.findall('.//s:text', NS))


class BasketChartTests(unittest.TestCase):
    def test_BB_C02_001_frozen_source_and_c01(self):
        manifest = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS01']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), manifest['derived_sha256'])
        charts.check_outputs(ROOT, charts.c01_outputs(ROOT))

    def test_BB_C02_002_exact_endpoints_and_coverage(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C02')
        self.assertEqual(tuple(p.year for p in chart.points), tuple(range(1945, 2026)))
        self.assertEqual(chart.points[0].value, Fraction(100))
        self.assertEqual(chart.points[-1].value, Fraction(3863316, 2159))
        self.assertTrue(all(isinstance(p.value, Fraction) for p in chart.points))

    def test_WB_C02_001_reciprocal_all_years(self):
        cpi = charts.load_cpi(RAW)
        basket = charts.c02_model(cpi)
        self.assertEqual(len(basket.points), len(cpi))
        for cost, power in zip(basket.points, cpi):
            self.assertEqual(cost.year, power.year)
            self.assertEqual(cost.value * power.purchasing_power, Fraction(100))
            self.assertEqual(cost.months, power.months)

    def test_BB_C02_003_incomplete_input_rejected(self):
        with self.assertRaises(ValueError):
            charts.c02_model(charts.load_cpi(RAW)[:-1])

    def test_WB_C02_002_axis_contract(self):
        chart = model()
        self.assertEqual((chart.x_min, chart.x_max), (1945, 2025))
        self.assertEqual(chart.y_min, Fraction(0))
        self.assertEqual(chart.y_max, Fraction(2000))
        self.assertLessEqual(max(p.value for p in chart.points), chart.y_max)
        self.assertIn('USD', chart.y_label)
        self.assertIn('CPI', chart.source)
        self.assertIn('11', chart.caveat)

    def test_BB_C02_004_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c02_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertEqual(root.attrib['role'], 'img')
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C02_003_svg_geometry_all_observations(self):
        root = ET.fromstring(charts.render_c02_svg(model()))
        line = root.find(".//s:polyline[@id='C02-series']", NS)
        self.assertIsNotNone(line)
        pairs = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
        self.assertEqual(len(pairs), 81)
        self.assertTrue(all(a[0] < b[0] for a, b in zip(pairs, pairs[1:])))
        self.assertTrue(all(0 <= x <= 1920 and 0 <= y <= 1080 for x, y in pairs))
        self.assertGreater(pairs[0][1], pairs[-1][1])
        # SVG y increases downwards: all points must use one affine linear scale.
        first, last = model().points[0].value, model().points[-1].value
        for (_, y), p in zip(pairs, model().points):
            expected = pairs[0][1] + (pairs[-1][1] - pairs[0][1]) * float((p.value-first)/(last-first))
            self.assertAlmostEqual(y, expected, delta=0.002)

    def test_BB_C02_005_visible_values_and_caveat(self):
        text = visible(ET.fromstring(charts.render_c02_svg(model())))
        for label in ('1945', '2025', '$100.00', '$1,789.40', '17.89', 'CPI', '11'):
            self.assertIn(label, text)

    def test_BB_C02_006_synchronized_notes(self):
        notes = charts.render_c02_notes(model()).decode('utf-8')
        for label in ('C02', 'C01', 'I.4', '1945', '2025', '$100.00', '$1,789.40',
                      '17.89', '11', 'CPI', 'FRED', 'reciprocal'):
            self.assertIn(label, notes)
        self.assertIn('not', notes.lower())

    def test_WB_C02_004_deterministic_outputs(self):
        outputs = charts.c02_outputs(ROOT)
        self.assertEqual(outputs, charts.c02_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C02.svg', 'charts/C02-notes.md'})
        self.assertEqual(outputs['charts/C02.svg'], charts.render_c02_svg(model()))
        self.assertEqual(outputs['charts/C02-notes.md'], charts.render_c02_notes(model()))

    def test_BB_C02_007_source_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for rel in ('data/MANIFEST.json', 'data/derived/ds01-cpi-u-annual.csv'):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, path)
            charts.c02_outputs(root)
            path = root / 'data/derived/ds01-cpi-u-annual.csv'
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                charts.c02_outputs(root)

    def test_WB_C02_005_inventory_keeps_c01_unchanged(self):
        c01 = charts.c01_outputs(ROOT)
        c02 = charts.c02_outputs(ROOT)
        all_outputs = charts.chart_outputs(ROOT)
        self.assertEqual({name: all_outputs[name] for name in c01 | c02}, c01 | c02)
        charts.check_outputs(ROOT, c01)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outputs = c01 | c02
            for name, contents in outputs.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(contents)
            charts.check_outputs(root, outputs)
            path = root / 'charts/C02.svg'
            path.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                charts.check_outputs(root, outputs)
            self.assertEqual(path.read_bytes(), b'corrupt')


    def test_BB_C02_008_retained_outputs_match_regeneration(self):
        charts.check_outputs(ROOT, charts.chart_outputs(ROOT))


if __name__ == '__main__':
    unittest.main()
