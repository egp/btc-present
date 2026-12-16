"""M05/C07: bread purchasing power of USD and gold on one indexed log axis."""
import hashlib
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

BREAD_PATH = 'data/derived/ds03-bread-annual.csv'
GOLD_PATH = 'data/derived/ds04-gold-annual.csv'
BREAD = (ROOT / BREAD_PATH).read_bytes()
GOLD = (ROOT / GOLD_PATH).read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}
YEARS = (tuple(range(1975, 1978)), tuple(range(1980, 2025)))


def inputs():
    return charts.load_bread(BREAD), charts.load_gold(GOLD)


def model():
    return charts.c07_model(*inputs())


class ComparisonChartTests(unittest.TestCase):
    def test_BB_C07_001_frozen_sources(self):
        manifest = json.loads((ROOT / 'data/MANIFEST.json').read_text())
        for raw, ds in ((BREAD, 'DS03'), (GOLD, 'DS04')):
            self.assertEqual(hashlib.sha256(raw).hexdigest(), manifest[ds]['derived_sha256'])
        self.assertEqual(manifest['DS04']['bread_sha256'], hashlib.sha256(BREAD).hexdigest())

    def test_BB_C07_002_common_years_and_gaps(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C07')
        self.assertEqual(tuple(tuple(p.year for p in s) for s in chart.segments), YEARS)
        self.assertEqual(sum(map(len, chart.segments)), 48)

    def test_BB_C07_003_common_baseline(self):
        first = model().segments[0][0]
        self.assertEqual(first.year, 1975)
        self.assertEqual((first.usd_index, first.gold_index), (Fraction(100), Fraction(100)))

    def test_BB_C07_004_exact_index_arithmetic_and_join(self):
        bread, gold = inputs()
        b = {p.year: p for p in bread}
        g = {p.year: p for p in gold}
        for segment in model().segments:
            for p in segment:
                price = b[p.year].price_usd_per_pound
                gold_price = g[p.year].usd_per_troy_ounce
                usd = 100 * b[1975].price_usd_per_pound / price
                gold_index = usd * gold_price / g[1975].usd_per_troy_ounce
                self.assertIsInstance(p.usd_index, Fraction)
                self.assertIsInstance(p.gold_index, Fraction)
                self.assertEqual((p.usd_index, p.gold_index), (usd, gold_index))
                self.assertEqual(p.gold_index, g[p.year].purchasing_power_index)
                self.assertEqual(g[p.year].pounds_per_troy_ounce, gold_price / price)

    def test_BB_C07_005_exact_endpoints(self):
        last = model().segments[-1][-1]
        self.assertEqual(last.year, 2024)
        self.assertEqual(last.usd_index, Fraction(86400, 4729))
        self.assertEqual(last.gold_index, Fraction(1432800000000000, 5301308985247))

    def test_WB_C07_001_reject_bad_coverage_and_order(self):
        bread, gold = inputs()
        for b, g in ((bread[:-1], gold), (bread, gold[:-1]),
                     (tuple(reversed(bread)), gold), (bread, tuple(reversed(gold)))):
            with self.assertRaises(ValueError):
                charts.c07_model(b, g)

    def test_WB_C07_002_reject_cross_source_inconsistency(self):
        bread, gold = inputs()
        # Internally consistent DS04 bread fields, but inconsistent with DS03.
        wrong = tuple(replace(p, pounds_per_troy_ounce=p.pounds_per_troy_ounce * 2)
                      if p.pounds_per_troy_ounce is not None else p for p in gold)
        with self.assertRaises(ValueError):
            charts.c07_model(bread, wrong)

    def test_WB_C07_003_shared_positive_log_axis(self):
        chart = model()
        self.assertEqual((chart.x_min, chart.x_max), (1975, 2024))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(10), Fraction(500)))
        self.assertTrue(all(chart.y_min <= v <= chart.y_max for segment in chart.segments
                            for p in segment for v in (p.usd_index, p.gold_index)))

    def test_BB_C07_006_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c07_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C07_004_four_segments_exact_log_geometry(self):
        chart = model()
        root = ET.fromstring(charts.render_c07_svg(chart))
        lines = root.findall('.//s:polyline', NS)
        self.assertEqual(len(lines), 4)
        for i, segment in enumerate(chart.segments, 1):
            for field in ('usd', 'gold'):
                line = root.find(f".//s:polyline[@id='C07-{i}-{field}']", NS)
                self.assertIsNotNone(line)
                self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'gold')
                coords = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
                self.assertEqual(len(coords), len(segment))
                for (x, y), p in zip(coords, segment):
                    value = getattr(p, field + '_index')
                    self.assertAlmostEqual(x, 230 + (p.year - 1975) / 49 * 1510, places=2)
                    expected_y = 802 - math.log(float(value / 10)) / math.log(50) * 564
                    self.assertAlmostEqual(y, expected_y, places=2)

    def test_BB_C07_007_visible_units_and_limitations(self):
        root = ET.fromstring(charts.render_c07_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('dollar', 'gold', 'bread', '1975', '2024', '1978', '1979',
                      'logarithmic', '18.3', '270.3', 'usgs', 'bls'):
            self.assertIn(label, visible)

    def test_BB_C07_008_notes_interpretation(self):
        notes = charts.render_c07_notes(model()).decode('utf-8').lower()
        for label in ('c07', 'i.4', '1975', '2024', '1978', '1979', '2025', 'troy ounce',
                      '18.3', '270.3', 'rational arithmetic', 'logarithmic', 'cpi',
                      'usgs', 'census', 'apu0000702111', 'not', 'retail'):
            self.assertIn(label, notes)

    def test_WB_C07_005_deterministic_artifacts_and_prior_preservation(self):
        outputs = charts.c07_outputs(ROOT)
        self.assertEqual(outputs, charts.c07_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C07.svg', 'charts/C07-notes.md'})
        self.assertEqual(outputs['charts/C07.svg'], charts.render_c07_svg(model()))
        self.assertEqual(outputs['charts/C07-notes.md'], charts.render_c07_notes(model()))
        prior = (charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | charts.c03_outputs(ROOT)
                 | charts.c04_outputs(ROOT) | charts.c05_outputs(ROOT) | charts.c06_outputs(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C07_009_reject_corruption_of_either_source(self):
        for corrupt in (BREAD_PATH, GOLD_PATH):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / 'data/derived').mkdir(parents=True)
                (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
                for name, raw in ((BREAD_PATH, BREAD), (GOLD_PATH, GOLD)):
                    (root / name).write_bytes(raw + (b'\n' if name == corrupt else b''))
                with self.assertRaises(ValueError):
                    charts.c07_outputs(root)


if __name__ == '__main__':
    unittest.main()
