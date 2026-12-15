"""M05/C05A and C05B: reciprocal bread measures and explicit historical gaps."""
import csv
import hashlib
import io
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

RAW = (ROOT / 'data/derived/ds03-bread-annual.csv').read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}
SEGMENTS = (tuple(range(1947, 1978)), tuple(range(1980, 2026)))


def changed_csv(row, column, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[row][column] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def models():
    points = charts.load_bread(RAW)
    return charts.c05a_model(points), charts.c05b_model(points)


class BreadChartTests(unittest.TestCase):
    def test_BB_C05_001_source_fingerprint(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS03']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(RAW.splitlines()), 80)

    def test_BB_C05_002_coverage_and_missing_rows(self):
        points = charts.load_bread(RAW)
        self.assertEqual(tuple(p.year for p in points), tuple(range(1947, 2026)))
        self.assertEqual(tuple(p.year for p in points if p.price_usd_per_pound is None), (1978, 1979))
        for p in points:
            if p.year in (1978, 1979):
                self.assertEqual((p.source, p.observations, p.price_usd_per_pound,
                                  p.pounds_per_usd, p.purchasing_power_index), ('', 0, None, None, None))
            else:
                self.assertIsInstance(p.price_usd_per_pound, Fraction)
                self.assertGreater(p.price_usd_per_pound, 0)

    def test_BB_C05_003_sources_and_observation_counts(self):
        for p in charts.load_bread(RAW):
            if p.year <= 1970:
                self.assertEqual((p.source, p.observations), ('CENSUS_1975_E188', 1))
            elif p.year <= 1977:
                self.assertEqual((p.source, p.observations), ('CENSUS_1978_801', 1))
            elif p.year >= 1980:
                self.assertEqual((p.source, p.observations), ('APU0000702111', 11 if p.year == 2025 else 12))

    def test_BB_C05_004_exact_reciprocals_and_index(self):
        for p in charts.load_bread(RAW):
            if p.price_usd_per_pound is not None:
                self.assertIsInstance(p.pounds_per_usd, Fraction)
                self.assertIsInstance(p.purchasing_power_index, Fraction)
                self.assertEqual(p.price_usd_per_pound * p.pounds_per_usd, 1)
                self.assertEqual(p.purchasing_power_index, Fraction(25, 2) * p.pounds_per_usd)

    def test_BB_C05_005_exact_endpoints(self):
        points = charts.load_bread(RAW)
        self.assertEqual((points[0].price_usd_per_pound, points[0].pounds_per_usd), (Fraction(1, 8), Fraction(8)))
        self.assertEqual((points[-1].price_usd_per_pound, points[-1].pounds_per_usd),
                         (Fraction(4113, 2200), Fraction(2200, 4113)))

    def test_WB_C05_001_reject_schema_coverage_and_missing_mutations(self):
        for raw in (changed_csv(0, 3, 'wrong'), changed_csv(2, 0, '1947'),
                    changed_csv(32, 3, '1'), changed_csv(33, 2, '1'),
                    changed_csv(31, 1, 'APU0000702111'), changed_csv(79, 2, '12'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                charts.load_bread(raw)

    def test_WB_C05_002_reject_invalid_rationals(self):
        for col, value in ((3, '0'), (3, '-1'), (3, '1/0'), (3, '1.87'), (4, '1'), (5, '100')):
            with self.assertRaises(ValueError):
                charts.load_bread(changed_csv(79, col, value))

    def test_WB_C05_003_models_axes_segments_and_exact_values(self):
        price, power = models()
        self.assertEqual((price.chart_id, power.chart_id), ('C05A', 'C05B'))
        source = charts.load_bread(RAW)
        for chart, field, ceiling in ((price, 'price_usd_per_pound', Fraction(5, 2)),
                                      (power, 'pounds_per_usd', Fraction(10))):
            self.assertEqual((chart.x_min, chart.x_max, chart.y_min, chart.y_max), (1947, 2025, Fraction(0), ceiling))
            self.assertEqual(tuple(tuple(p.year for p in segment) for segment in chart.segments), SEGMENTS)
            actual = tuple((p.year, p.months, p.value) for segment in chart.segments for p in segment)
            expected = tuple((p.year, p.observations, getattr(p, field)) for p in source if p.observations)
            self.assertEqual(actual, expected)
            self.assertTrue(all(isinstance(v, Fraction) and 0 < v <= ceiling for _, _, v in actual))

    def test_WB_C05_004_models_reject_mutated_points(self):
        points = charts.load_bread(RAW)
        for bad in (points[:-1], tuple(reversed(points)),
                    (replace(points[0], pounds_per_usd=Fraction(9)),) + points[1:],
                    points[:31] + (replace(points[31], price_usd_per_pound=Fraction(1)),) + points[32:]):
            for model in (charts.c05a_model, charts.c05b_model):
                with self.assertRaises(ValueError):
                    model(bad)

    def test_BB_C05_006_svg_dimensions_and_accessibility(self):
        for chart in models():
            root = ET.fromstring(charts.render_bread_svg(chart))
            self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
            self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
            self.assertTrue(root.find('s:title', NS).text)
            self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C05_005_geometry_preserves_calendar_gap(self):
        for chart in models():
            root = ET.fromstring(charts.render_bread_svg(chart))
            self.assertEqual(len(root.findall('.//s:polyline', NS)), 2)
            bounds = []
            for i, segment in enumerate(chart.segments, 1):
                line = root.find(f".//s:polyline[@id='{chart.chart_id}-{i}-series']", NS)
                self.assertIsNotNone(line)
                xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
                self.assertEqual(len(xy), len(segment))
                self.assertTrue(all(a[0] < b[0] for a, b in zip(xy, xy[1:])))
                for (x, y), p in zip(xy, segment):
                    self.assertAlmostEqual(x, 230 + (p.year - 1947) / 78 * 1510, places=2)
                    self.assertAlmostEqual(y, 802 - float(p.value / chart.y_max) * 564, places=2)
                bounds.append((xy[0][0], xy[-1][0]))
            self.assertAlmostEqual(bounds[1][0] - bounds[0][1], 3 * 1510 / 78, places=2)

    def test_BB_C05_007_visible_units_and_caveats(self):
        for chart, labels in zip(models(), (('USD per pound', '$0.125', '$1.870'), ('Pounds per dollar', '8.00', '0.535'))):
            root = ET.fromstring(charts.render_bread_svg(chart))
            visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS))
            for label in (*labels, '1947', '2025', '1978', '1979', '11 months', 'BLS', 'Census', 'FRED'):
                self.assertIn(label, visible)

    def test_BB_C05_008_notes_and_limitations(self):
        for chart in models():
            notes = charts.render_bread_notes(chart).decode('utf-8')
            for label in (chart.chart_id, 'C05B', 'C05A', 'I.4', '1947', '1978', '1979', '2025',
                          '11 months', 'Census', 'APU0000702111', 'sampling', 'reciprocal',
                          'rational arithmetic', 'CPI', '$0.125', '$1.870', '8.00', '0.535'):
                self.assertIn(label, notes)

    def test_WB_C05_006_deterministic_retained_artifacts(self):
        outputs = charts.c05_outputs(ROOT)
        self.assertEqual(outputs, charts.c05_outputs(ROOT))
        self.assertEqual(set(outputs), {f'charts/{cid}{ext}' for cid in ('C05A', 'C05B') for ext in ('.svg', '-notes.md')})
        for chart in models():
            self.assertEqual(outputs[f'charts/{chart.chart_id}.svg'], charts.render_bread_svg(chart))
            self.assertEqual(outputs[f'charts/{chart.chart_id}-notes.md'], charts.render_bread_notes(chart))
        prior = charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | charts.c03_outputs(ROOT) | charts.c04_outputs(ROOT)
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C05_009_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / 'data/derived/ds03-bread-annual.csv').write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c05_outputs(root)


if __name__ == '__main__':
    unittest.main()
