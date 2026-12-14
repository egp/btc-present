"""M05/C04: independent savings balances and exact real-value compounding."""
import hashlib
import json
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

RAW = (ROOT / 'data/derived/ds02-savings-annual.csv').read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}


def model():
    return charts.c04_model(charts.load_savings(RAW))


class BalanceChartTests(unittest.TestCase):
    def test_BB_C04_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS02']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])

    def test_BB_C04_002_separate_baselines_and_coverage(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C04')
        self.assertEqual(tuple(tuple(p.year for p in panel) for panel in chart.panels),
                         (tuple(range(1949, 1971)), tuple(range(2009, 2021)),
                          tuple(range(2021, 2026))))
        for panel in chart.panels:
            self.assertEqual((panel[0].nominal_balance, panel[0].real_balance),
                             (Fraction(100), Fraction(100)))

    def test_BB_C04_003_exact_compounding(self):
        chart = model()
        source = charts.load_savings(RAW)
        for panel in chart.panels:
            nominal = real = Fraction(100)
            for plotted in panel[1:]:
                p = next(p for p in source if p.year == plotted.year)
                nominal *= 1 + p.rate_percent / 100
                real *= (1 + p.rate_percent / 100) / (1 + p.inflation_percent / 100)
                self.assertIsInstance(plotted.nominal_balance, Fraction)
                self.assertIsInstance(plotted.real_balance, Fraction)
                self.assertEqual(plotted.nominal_balance, nominal)
                self.assertEqual(plotted.real_balance, real)
                self.assertEqual(plotted.real_balance, p.real_balance)

    def test_BB_C04_004_endpoints(self):
        chart = model()
        self.assertEqual([(f'{float(p[-1].nominal_balance):.2f}',
                           f'{float(p[-1].real_balance):.2f}') for p in chart.panels],
                         [('174.75', '107.16'), ('100.97', '83.69'), ('101.40', '85.34')])

    def test_WB_C04_001_reject_invalid_coverage_and_balance(self):
        points = charts.load_savings(RAW)
        for bad in (points[:-1], tuple(reversed(points)),
                    (replace(points[0], nominal_balance=Fraction(999)),) + points[1:],
                    points[:-1] + (replace(points[-1], real_balance=Fraction(999)),)):
            with self.assertRaises(ValueError):
                charts.c04_model(bad)

    def test_WB_C04_002_common_zero_based_axis(self):
        chart = model()
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(0), Fraction(200)))
        self.assertTrue(all(chart.y_min <= v <= chart.y_max for panel in chart.panels
                            for p in panel for v in (p.nominal_balance, p.real_balance)))

    def test_BB_C04_005_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c04_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C04_003_separate_series_and_geometry(self):
        chart = model()
        root = ET.fromstring(charts.render_c04_svg(chart))
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 6)
        bounds = []
        for i, panel in enumerate(chart.panels, 1):
            for field in ('nominal', 'real'):
                line = root.find(f".//s:polyline[@id='C04-{i}-{field}']", NS)
                self.assertIsNotNone(line)
                xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
                self.assertEqual(len(xy), len(panel))
                self.assertTrue(all(a[0] < b[0] for a, b in zip(xy, xy[1:])))
                self.assertTrue(all(0 <= x <= 1920 and 0 <= y <= 1080 for x, y in xy))
                self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'real')
                for (_, y), p in zip(xy, panel):
                    expected = 802 - float(getattr(p, field + '_balance') / 200) * 564
                    self.assertAlmostEqual(y, expected, places=2)
                if field == 'nominal':
                    bounds.append((xy[0][0], xy[-1][0]))
        self.assertTrue(all(a[1] < b[0] for a, b in zip(bounds, bounds[1:])))

    def test_BB_C04_006_visible_labels(self):
        root = ET.fromstring(charts.render_c04_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS))
        for label in ('Nominal', 'Real', '$100', '1949', '1970', '2009', '2020', '2021',
                      '2025', '$174.75', '$107.16', '$100.97', '$83.69', '$101.40', '$85.34',
                      '11 months', 'CPI'):
            self.assertIn(label, visible)

    def test_BB_C04_007_notes_and_limitations(self):
        notes = charts.render_c04_notes(model()).decode('utf-8')
        for label in ('C04', 'I.4', '1949', '2009', '2021', '1971', '2025', '11 months',
                      'Hunt', 'SAVNRNJ', 'SNDR', 'CPIAUCNS', 'illustrative', 'taxes', 'fees',
                      '$174.75', '$107.16', '$100.97', '$83.69', '$101.40', '$85.34'):
            self.assertIn(label, notes)

    def test_BB_C04_009_plain_language_explanation(self):
        root = ET.fromstring(charts.render_c04_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS))
        for label in ('Nominal: bank account balance', 'Real: purchasing power',
                      'starting-year dollars'):
            self.assertIn(label, visible)
        notes = charts.render_c04_notes(model()).decode('utf-8')
        for label in ('bank statement', 'what those dollars can buy', '$105', '$110', '$95.45',
                      'exact rational arithmetic', 'not a second bank account'):
            self.assertIn(label, notes)

    def test_WB_C04_004_deterministic_retained_artifacts(self):
        outputs = charts.c04_outputs(ROOT)
        self.assertEqual(outputs, charts.c04_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C04.svg', 'charts/C04-notes.md'})
        self.assertEqual(outputs['charts/C04.svg'], charts.render_c04_svg(model()))
        self.assertEqual(outputs['charts/C04-notes.md'], charts.render_c04_notes(model()))
        prior = charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | charts.c03_outputs(ROOT)
        all_outputs = charts.chart_outputs(ROOT)
        self.assertEqual({name: all_outputs[name] for name in prior | outputs}, prior | outputs)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C04_008_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / 'data/derived/ds02-savings-annual.csv').write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c04_outputs(root)


if __name__ == '__main__':
    unittest.main()
