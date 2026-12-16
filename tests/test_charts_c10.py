"""M05/C10: exact scheduled block subsidy and full step geometry."""
import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from dataclasses import replace
from datetime import date
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import generate_charts as charts

PATH = 'data/derived/ds06-issuance-eras.csv'
RAW = (ROOT / PATH).read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}
INTERVAL = 210_000
INITIAL = 5_000_000_000


def mutate(row, col, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[row][col] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c10_model(charts.load_issuance(RAW))


class SubsidyChartTests(unittest.TestCase):
    def test_BB_C10_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS06']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(RAW.splitlines()), 35)

    def test_BB_C10_002_era_coverage_and_open_end(self):
        eras = charts.load_issuance(RAW)
        self.assertEqual(tuple(e.era for e in eras), tuple(range(34)))
        for i, e in enumerate(eras):
            self.assertEqual(e.start_height, i * INTERVAL)
            self.assertEqual(e.end_height, (i + 1) * INTERVAL - 1 if i < 33 else None)
            self.assertEqual(e.nominal_elapsed_days_at_start, Fraction(i * INTERVAL, 144))

    def test_BB_C10_003_exact_integer_subsidies(self):
        eras = charts.load_issuance(RAW)
        for i, e in enumerate(eras):
            self.assertIs(type(e.subsidy_sats), int)
            self.assertEqual(e.subsidy_sats, INITIAL >> i)
        self.assertEqual(eras[9].subsidy_sats, 9_765_625)
        self.assertEqual(eras[10].subsidy_sats, 4_882_812)
        self.assertEqual(eras[32].subsidy_sats, 1)
        self.assertEqual(eras[33].subsidy_sats, 0)

    def test_BB_C10_004_era_totals_and_genesis_exclusion(self):
        total = 0
        for e in charts.load_issuance(RAW):
            total += e.subsidy_sats * INTERVAL
            self.assertEqual(e.era_subsidy_sats, e.subsidy_sats * INTERVAL)
            self.assertEqual(e.cumulative_subsidy_sats, total)
            self.assertEqual(e.cumulative_excluding_genesis_sats, total - INITIAL)
        self.assertEqual(total, 2_099_999_997_690_000)

    def test_WB_C10_001_reject_schema_and_coverage(self):
        loader = charts.load_issuance
        for raw in (mutate(0, 3, 'wrong'), mutate(2, 0, '0'),
                    mutate(2, 1, '209999'), mutate(1, 2, '210000'),
                    mutate(34, 2, '7139999'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                loader(raw)

    def test_WB_C10_002_reject_subsidy_totals_and_time_mutations(self):
        loader = charts.load_issuance
        for col, value in ((3, '-1'), (3, '1.0'), (3, '2'), (4, '1'),
                           (5, '0'), (6, '0'), (7, '1/0'), (7, '1')):
            with self.assertRaises(ValueError):
                loader(mutate(33, col, value))
        with self.assertRaises(ValueError):
            loader(mutate(34, 3, '1'))

    def test_BB_C10_005_model_exact_step_points(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C10')
        self.assertEqual(chart.eras, charts.load_issuance(RAW))
        self.assertEqual((chart.x_min, chart.x_max), (0, 7_140_000))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(0), Fraction(50)))
        expected = tuple((height, Fraction(INITIAL >> i, 100_000_000))
                         for i in range(34) for height in (i * INTERVAL, (i + 1) * INTERVAL))
        self.assertEqual(tuple((p.height, p.subsidy_btc) for p in chart.points), expected)
        self.assertTrue(all(isinstance(p.subsidy_btc, Fraction) for p in chart.points))

    def test_WB_C10_003_model_reject_mutated_eras(self):
        eras = charts.load_issuance(RAW)
        for bad in (eras[:-1], tuple(reversed(eras)),
                    (replace(eras[0], subsidy_sats=1),) + eras[1:],
                    eras[:-1] + (replace(eras[-1], end_height=7_139_999),)):
            with self.assertRaises(ValueError):
                charts.c10_model(bad)

    def test_BB_C10_006_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c10_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C10_004_focused_step_geometry_no_sloping_halvings(self):
        chart = model()
        root = ET.fromstring(charts.render_c10_svg(chart))
        line = root.find(".//s:polyline[@id='C10-series']", NS)
        self.assertIsNotNone(line)
        xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
        end = (date(2050, 1, 1) - date(2009, 1, 3)).days * 144
        expected = tuple(p for p in chart.points if p.height <= end)
        expected += (charts.SubsidyStepPoint(end, expected[-1].subsidy_btc),)
        self.assertEqual(len(xy), len(expected))
        self.assertEqual(len(chart.points), 68)
        for (x, y), p in zip(xy, expected):
            self.assertAlmostEqual(x, 230 + p.height / end * 1510, places=2)
            self.assertAlmostEqual(y, 802 - float(p.subsidy_btc / 50) * 564, places=2)
        for i, (a, b) in enumerate(zip(xy, xy[1:])):
            self.assertEqual(a[1], b[1]) if i % 2 == 0 else self.assertEqual(a[0], b[0])

    def test_BB_C10_007_visible_units_and_limits(self):
        root = ET.fromstring(charts.render_c10_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('block', 'subsidy', 'btc', '210,000', '6,930,000', '50', '1 satoshi',
                      'zero', 'fees', 'ds06'):
            self.assertIn(label, visible)

    def test_BB_C10_008_notes_and_caveats(self):
        notes = charts.render_c10_notes(model()).decode('utf-8').lower()
        for label in ('c10', 'ii.3', '210,000', '6,929,999', '6,930,000', '33', '50 btc',
                      '1 satoshi', 'integer', 'truncat', 'fees', 'approximately', '4 years',
                      'not circulating', 'genesis', 'bip', 'rational arithmetic', 'linear'):
            self.assertIn(label, notes)

    def test_WB_C10_005_deterministic_retained_artifacts_and_prior_preservation(self):
        outputs = charts.c10_outputs(ROOT)
        self.assertEqual(outputs, charts.c10_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C10.svg', 'charts/C10-notes.md'})
        self.assertEqual(outputs['charts/C10.svg'], charts.render_c10_svg(model()))
        self.assertEqual(outputs['charts/C10-notes.md'], charts.render_c10_notes(model()))
        prior = {}
        for i in range(1, 10):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        for name, content in (prior | outputs).items():
            self.assertEqual(charts.chart_outputs(ROOT)[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C10_010_calendar_axis_is_nominal_and_aligned(self):
        root = ET.fromstring(charts.render_c10_svg(model()))
        axis = root.find(".//s:g[@id='C10-calendar-axis']", NS)
        self.assertIsNotNone(axis)
        self.assertEqual(axis.find('s:title', NS).text,
                         'Approximate calendar year (10 min/block)')
        origin = date(2009, 1, 3)
        ticks = axis.findall('s:line', NS)
        labels = axis.findall('s:text', NS)
        years = (2009, 2015, 2020, 2025, 2030, 2035, 2040, 2045, 2050)
        end = (date(2050, 1, 1) - origin).days * 144
        self.assertEqual(tuple(int(label.text) for label in labels), years)
        for year, tick, label in zip(years, ticks, labels):
            height = 0 if year == 2009 else (date(year, 1, 1) - origin).days * 144
            expected_x = 230 + height / end * 1510
            self.assertAlmostEqual(float(tick.attrib['x1']), expected_x, places=2)
            self.assertAlmostEqual(float(tick.attrib['x2']), expected_x, places=2)
            self.assertAlmostEqual(float(label.attrib['x']), expected_x, places=2)
            self.assertEqual(float(tick.attrib['y1']), 802)
            self.assertGreater(float(label.attrib['y']), 802)
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS))
        self.assertIn('Approximate calendar year (10 min/block)', visible)
        self.assertIn('Block height (millions)', visible)
        notes = charts.render_c10_notes(model()).decode('utf-8')
        for label in ('2009-01-03', '144 blocks per day', 'not actual historical dates', '2140'):
            self.assertIn(label, notes)

    def test_WB_C10_007_top_block_axis_exact_and_aligned(self):
        root = ET.fromstring(charts.render_c10_svg(model()))
        axis = root.find(".//s:g[@id='C10-height-axis']", NS)
        end = (date(2050, 1, 1) - date(2009, 1, 3)).days * 144
        heights = tuple(range(0, end + 1, 250_000))
        labels = axis.findall('s:text', NS)
        ticks = axis.findall('s:line', NS)
        self.assertEqual(len(labels), len(heights))
        self.assertEqual(len(ticks), len(heights))
        for height, tick, label in zip(heights, ticks, labels):
            self.assertEqual(Fraction(label.text) * 1_000_000, height)
            self.assertAlmostEqual(float(label.attrib['x']), 230 + height / end * 1510, places=2)
            self.assertAlmostEqual(float(tick.attrib['x1']), float(label.attrib['x']), places=2)
            self.assertEqual(float(tick.attrib['y2']), 238)
            self.assertLess(float(label.attrib['y']), 238)

    def test_BB_C10_009_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c10_outputs(root)


if __name__ == '__main__':
    unittest.main()
