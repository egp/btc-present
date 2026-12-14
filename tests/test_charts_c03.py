"""M05/C03: separate savings-rate series, shared scale and exact CPI comparison."""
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

RAW = (ROOT / 'data/derived/ds02-savings-annual.csv').read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}
YEARS = tuple(range(1950, 1971)) + tuple(range(2010, 2021)) + tuple(range(2022, 2026))


def changed_csv(row, column, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[row][column] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c03_model(charts.load_savings(RAW))


class SavingsChartTests(unittest.TestCase):
    def test_BB_C03_001_source_fingerprint(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS02']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(RAW.splitlines()), 37)

    def test_BB_C03_002_exact_coverage(self):
        points = charts.load_savings(RAW)
        self.assertEqual(tuple(p.year for p in points), YEARS)
        self.assertEqual(tuple(p.source for p in points),
                         ('HUNT',) * 21 + ('SAVNRNJ',) * 11 + ('SNDR',) * 4)
        self.assertEqual(tuple(p.baseline_year for p in points),
                         (1949,) * 21 + (2009,) * 11 + (2021,) * 4)

    def test_BB_C03_003_exact_rates_and_real_return(self):
        points = charts.load_savings(RAW)
        self.assertEqual(points[0].rate_percent, Fraction(47, 50))
        self.assertEqual(points[-1].rate_percent, Fraction(239999999999999999, 600000000000000000))
        self.assertEqual(points[-1].inflation_percent, Fraction(4952500, 1882133))
        for p in points:
            self.assertIsInstance(p.rate_percent, Fraction)
            self.assertIsInstance(p.inflation_percent, Fraction)
            self.assertEqual(p.real_return_percent,
                             100 * ((1 + p.rate_percent / 100) / (1 + p.inflation_percent / 100) - 1))

    def test_BB_C03_004_negative_inflation_retained(self):
        p = next(p for p in charts.load_savings(RAW) if p.year == 1955)
        self.assertEqual(p.inflation_percent, Fraction(-50, 179))
        self.assertLess(p.inflation_percent, 0)

    def test_BB_C03_005_reject_invalid_schema_or_coverage(self):
        for raw in (changed_csv(0, 3, 'wrong'), changed_csv(22, 0, '1971'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                charts.load_savings(raw)

    def test_WB_C03_001_reject_source_count_and_baseline_errors(self):
        for row, col, value in ((1, 1, 'SNDR'), (22, 2, '0'), (36, 2, '11'), (36, 6, '2009')):
            with self.assertRaises(ValueError):
                charts.load_savings(changed_csv(row, col, value))

    def test_WB_C03_002_reject_invalid_or_inconsistent_values(self):
        for col, value in ((3, '-1'), (3, '1/0'), (4, '-100'), (5, '0'), (7, '0'), (8, '0'), (9, '0')):
            with self.assertRaises(ValueError):
                charts.load_savings(changed_csv(36, col, value))

    def test_WB_C03_003_model_separate_panels_common_scale(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C03')
        self.assertEqual(tuple(tuple(p.year for p in panel) for panel in chart.panels),
                         (tuple(range(1950, 1971)), tuple(range(2010, 2021)), tuple(range(2022, 2026))))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(-2), Fraction(10)))
        self.assertTrue(all(chart.y_min <= v <= chart.y_max for panel in chart.panels
                            for p in panel for v in (p.rate_percent, p.inflation_percent)))

    def test_BB_C03_006_svg_dimensions_and_accessibility(self):
        root = ET.fromstring(charts.render_c03_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual(root.attrib['width'], '1920')
        self.assertEqual(root.attrib['height'], '1080')
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C03_004_svg_six_separate_series_and_common_y_geometry(self):
        chart = model()
        root = ET.fromstring(charts.render_c03_svg(chart))
        lines = root.findall('.//s:polyline', NS)
        self.assertEqual(len(lines), 6)
        all_x = []
        for i, panel in enumerate(chart.panels, 1):
            for field in ('rate', 'inflation'):
                line = root.find(f".//s:polyline[@id='C03-{i}-{field}']", NS)
                self.assertIsNotNone(line)
                pairs = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
                self.assertEqual(len(pairs), len(panel))
                self.assertTrue(all(a[0] < b[0] for a, b in zip(pairs, pairs[1:])))
                self.assertTrue(all(0 <= x <= 1920 and 0 <= y <= 1080 for x, y in pairs))
                if field == 'rate':
                    all_x.append((pairs[0][0], pairs[-1][0]))
                    self.assertFalse(line.attrib.get('stroke-dasharray'))
                else:
                    self.assertTrue(line.attrib.get('stroke-dasharray'))
                # Same fixed y mapping for every panel; no independent autoscaling.
                values = [getattr(p, field + '_percent') for p in panel]
                for (_, y), v in zip(pairs, values):
                    expected = 802 - float((v + 2) / 12) * 564
                    self.assertAlmostEqual(y, expected, places=2)
        self.assertTrue(all(a[1] < b[0] for a, b in zip(all_x, all_x[1:])))

    def test_BB_C03_007_visible_units_periods_and_caveats(self):
        root = ET.fromstring(charts.render_c03_svg(model()))
        visible = ' '.join(''.join(e.itertext()) for e in root.findall('.//s:text', NS))
        for label in ('Savings interest', 'Inflation', '%', '1950', '1970', '2010', '2020',
                      '2022', '2025', 'Hunt', 'FDIC', 'CPI', '11 months', '1971', '2009', '2021'):
            self.assertIn(label, visible)

    def test_BB_C03_008_notes_sources_and_limitations(self):
        notes = charts.render_c03_notes(model()).decode('utf-8')
        for label in ('C03', 'I.4', '1950', '1970', '2010', '2020', '2022', '2025', '1971',
                      '2009', '2021', '11 months', 'Hunt', 'SAVNRNJ', 'SNDR', 'CPIAUCNS',
                      'illustrative', 'not', 'taxes', 'fees'):
            self.assertIn(label, notes)

    def test_WB_C03_005_deterministic_outputs_and_retained_bytes(self):
        outputs = charts.c03_outputs(ROOT)
        self.assertEqual(outputs, charts.c03_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C03.svg', 'charts/C03-notes.md'})
        self.assertEqual(outputs['charts/C03.svg'], charts.render_c03_svg(model()))
        self.assertEqual(outputs['charts/C03-notes.md'], charts.render_c03_notes(model()))
        all_outputs = charts.chart_outputs(ROOT)
        prior = charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | outputs
        self.assertEqual({name: all_outputs[name] for name in prior}, prior)
        charts.check_outputs(ROOT, all_outputs)

    def test_BB_C03_009_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / 'data/derived/ds02-savings-annual.csv').write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c03_outputs(root)


if __name__ == '__main__':
    unittest.main()
