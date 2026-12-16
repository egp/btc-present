"""M05/C08: exact satoshi exchange rates and separately identified early observations."""
import calendar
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

PATH = 'data/derived/ds05-bitcoin-annual.csv'
RAW = (ROOT / PATH).read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}


def mutate(row, col, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[row][col] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c08_model(charts.load_bitcoin(RAW))


class BitcoinRateChartTests(unittest.TestCase):
    def test_BB_C08_001_frozen_source(self):
        manifest = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS05']
        expected = next(o['sha256'] for o in manifest['outputs'] if o['path'] == PATH)
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), expected)
        self.assertEqual(len(RAW.splitlines()), 17)

    def test_BB_C08_002_coverage_and_partial_year(self):
        points = charts.load_bitcoin(RAW)
        self.assertEqual(tuple(p.year for p in points), tuple(range(2010, 2026)))
        for p in points:
            self.assertEqual(p.complete, p.year != 2010)
            self.assertEqual(p.observations, 167 if p.year == 2010 else 365 + calendar.isleap(p.year))
            self.assertEqual(p.pounds_per_btc is None, p.year == 2010)

    def test_BB_C08_003_exact_reciprocal(self):
        for p in charts.load_bitcoin(RAW):
            self.assertIsInstance(p.usd_per_btc, Fraction)
            self.assertIsInstance(p.sats_per_usd, Fraction)
            self.assertGreater(p.usd_per_btc, 0)
            self.assertEqual(p.usd_per_btc * p.sats_per_usd, 100_000_000)

    def test_BB_C08_004_exact_endpoints(self):
        points = charts.load_bitcoin(RAW)
        self.assertEqual(points[0].sats_per_usd, Fraction(33400000000000000000000000, 47045585175920517))
        self.assertEqual(points[-1].sats_per_usd, Fraction(365000000000000000000, 370979621755392217))

    def test_WB_C08_001_reject_schema_and_coverage(self):
        loader = charts.load_bitcoin
        for raw in (mutate(0, 3, 'wrong'), mutate(2, 0, '2010'),
                    mutate(1, 1, '365'), mutate(1, 2, 'True'),
                    mutate(3, 1, '365'), mutate(16, 2, 'False'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                loader(raw)

    def test_WB_C08_002_reject_invalid_values(self):
        loader = charts.load_bitcoin
        for col, value in ((3, '0'), (3, '-1'), (3, '1/0'), (3, 'nan'),
                           (4, '1'), (4, '1.5'), (5, ''), (5, '0')):
            with self.assertRaises(ValueError):
                loader(mutate(16, col, value))
        with self.assertRaises(ValueError):
            loader(mutate(1, 5, '1'))

    def test_BB_C08_005_model_distinguishes_early_observations(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C08')
        self.assertEqual(chart.quote_date, '2009-10-05')
        self.assertEqual(chart.quote_sats_per_usd, Fraction(130_903_000_000))
        points = charts.load_bitcoin(RAW)
        self.assertEqual(chart.partial, points[0])
        self.assertEqual(chart.points, points[1:])
        self.assertEqual(len(chart.points), 15)
        self.assertTrue(all(p.complete for p in chart.points))

    def test_WB_C08_003_model_positive_log_axis(self):
        chart = model()
        self.assertEqual((chart.x_min, chart.x_max), (2009, 2025))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(100), Fraction(10**12)))
        self.assertTrue(all(chart.y_min <= v <= chart.y_max for v in
                            (chart.quote_sats_per_usd, chart.partial.sats_per_usd,
                             *(p.sats_per_usd for p in chart.points))))

    def test_WB_C08_004_reject_mutated_model_inputs(self):
        points = charts.load_bitcoin(RAW)
        for bad in (points[:-1], tuple(reversed(points)),
                    (replace(points[0], complete=True),) + points[1:],
                    points[:-1] + (replace(points[-1], sats_per_usd=Fraction(1)),)):
            with self.assertRaises(ValueError):
                charts.c08_model(bad)

    def test_BB_C08_006_svg_dimensions_and_accessibility(self):
        root = ET.fromstring(charts.render_c08_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C08_005_log_geometry_and_unconnected_early_markers(self):
        chart = model()
        root = ET.fromstring(charts.render_c08_svg(chart))
        lines = root.findall('.//s:polyline', NS)
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0].attrib['id'], 'C08-series')
        coords = [tuple(map(float, p.split(','))) for p in lines[0].attrib['points'].split()]
        self.assertEqual(len(coords), 15)

        def xy(year, value):
            return (230 + (year - 2009) / 16 * 1510,
                    802 - math.log(float(value / 100)) / math.log(10**10) * 564)

        for (x, y), p in zip(coords, chart.points):
            ex, ey = xy(p.year, p.sats_per_usd)
            self.assertAlmostEqual(x, ex, places=2)
            self.assertAlmostEqual(y, ey, places=2)
        for ident, year, value in (('C08-quote', 2009, chart.quote_sats_per_usd),
                                    ('C08-partial', 2010, chart.partial.sats_per_usd)):
            marker = root.find(f".//s:circle[@id='{ident}']", NS)
            self.assertIsNotNone(marker)
            ex, ey = xy(year, value)
            self.assertAlmostEqual(float(marker.attrib['cx']), ex, places=2)
            self.assertAlmostEqual(float(marker.attrib['cy']), ey, places=2)
        self.assertNotEqual(root.find(".//s:circle[@id='C08-quote']", NS).attrib['fill'],
                            root.find(".//s:circle[@id='C08-partial']", NS).attrib['fill'])

    def test_BB_C08_007_visible_labels_and_attribution(self):
        root = ET.fromstring(charts.render_c08_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('satoshis', 'dollar', '2009', '2010', '2025', 'logarithmic',
                      '130.9 billion', '984', 'quote', 'partial', 'coin metrics', 'cc by-nc 4.0'):
            self.assertIn(label, visible)

    def test_BB_C08_008_notes_sources_and_limitations(self):
        notes = charts.render_c08_notes(model()).decode('utf-8').lower()
        for label in ('c08', 'i.7', '2009-10-05', 'new liberty standard', 'electricity',
                      '130,903,000,000', '2010-07-18', '167', 'partial', '2011', '2025',
                      '100,000,000', 'rational arithmetic', 'annual mean', 'logarithmic',
                      'thin', 'coin metrics', 'cc by-nc 4.0',
                      'https://creativecommons.org/licenses/by-nc/4.0/',
                      'atlasofmoney.org/entry/sl-bitcoin-s-first-exchange-rate-new-libert',
                      'not', 'purchasing power'):
            self.assertIn(label, notes)

    def test_WB_C08_006_deterministic_retained_artifacts_and_prior_preservation(self):
        outputs = charts.c08_outputs(ROOT)
        self.assertEqual(outputs, charts.c08_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C08.svg', 'charts/C08-notes.md'})
        self.assertEqual(outputs['charts/C08.svg'], charts.render_c08_svg(model()))
        self.assertEqual(outputs['charts/C08-notes.md'], charts.render_c08_notes(model()))
        prior = (charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | charts.c03_outputs(ROOT)
                 | charts.c04_outputs(ROOT) | charts.c05_outputs(ROOT) | charts.c06_outputs(ROOT)
                 | charts.c07_outputs(ROOT))
        for name, content in (prior | outputs).items():
            self.assertEqual(charts.chart_outputs(ROOT)[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C08_009_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c08_outputs(root)


if __name__ == '__main__':
    unittest.main()
