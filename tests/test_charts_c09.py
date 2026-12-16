"""M05/C09: common-commodity USD, gold and BTC purchasing power."""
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

PATHS = tuple('data/derived/' + name for name in (
    'ds03-bread-annual.csv', 'ds04-gold-annual.csv',
    'ds05-bitcoin-annual.csv', 'ds05-common-comparison.csv'))
BREAD, GOLD, BTC, COMMON = tuple((ROOT / name).read_bytes() for name in PATHS)
NS = {'s': 'http://www.w3.org/2000/svg'}
FIELDS = ('usd_index', 'gold_index', 'btc_index')


def inputs():
    return (charts.load_bread(BREAD), charts.load_gold(GOLD),
            charts.load_bitcoin(BTC), charts.load_common_comparison(COMMON))


def model():
    return charts.c09_model(*inputs())


def mutate(row, col, value):
    rows = list(csv.reader(io.StringIO(COMMON.decode('ascii'))))
    rows[row][col] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


class ThreeAssetChartTests(unittest.TestCase):
    def test_BB_C09_001_frozen_sources(self):
        manifest = json.loads((ROOT / 'data/MANIFEST.json').read_text())
        ds = manifest['DS05']
        hashes = [hashlib.sha256(raw).hexdigest() for raw in (BREAD, GOLD, BTC, COMMON)]
        self.assertEqual(hashes[:2], [manifest['DS03']['derived_sha256'],
                                     manifest['DS04']['derived_sha256']])
        self.assertEqual(hashes[:2], [ds['bread_sha256'], ds['gold_sha256']])
        self.assertEqual(hashes[2:], [next(o['sha256'] for o in ds['outputs'] if o['path'] == name)
                                     for name in PATHS[2:]])
        self.assertEqual(len(COMMON.splitlines()), 15)

    def test_BB_C09_002_loader_exact_coverage(self):
        points = charts.load_common_comparison(COMMON)
        self.assertEqual(tuple(p.year for p in points), tuple(range(2011, 2025)))
        for p in points:
            for field in FIELDS:
                self.assertIsInstance(getattr(p, field), Fraction)
                self.assertGreater(getattr(p, field), 0)

    def test_BB_C09_003_baseline_and_common_window(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C09')
        self.assertEqual(tuple(p.year for p in chart.points), tuple(range(2011, 2025)))
        self.assertEqual(tuple(getattr(chart.points[0], f) for f in FIELDS), (Fraction(100),) * 3)

    def test_BB_C09_004_exact_cross_source_comparison(self):
        bread, gold, btc, common = inputs()
        b = {p.year: p for p in bread}
        g = {p.year: p for p in gold}
        t = {p.year: p for p in btc}
        for p, retained in zip(model().points, common):
            year = p.year
            self.assertTrue(t[year].complete)
            usd = 100 * b[2011].price_usd_per_pound / b[year].price_usd_per_pound
            gold_index = usd * g[year].usd_per_troy_ounce / g[2011].usd_per_troy_ounce
            btc_index = usd * t[year].usd_per_btc / t[2011].usd_per_btc
            self.assertEqual(g[year].pounds_per_troy_ounce,
                             g[year].usd_per_troy_ounce / b[year].price_usd_per_pound)
            self.assertEqual(t[year].pounds_per_btc,
                             t[year].usd_per_btc / b[year].price_usd_per_pound)
            self.assertEqual(tuple(getattr(p, f) for f in FIELDS), (usd, gold_index, btc_index))
            self.assertEqual(p, retained)

    def test_BB_C09_005_exact_endpoints(self):
        last = model().points[-1]
        self.assertEqual(last.year, 2024)
        self.assertEqual((last.usd_index, last.gold_index, last.btc_index), (
            Fraction(346720, 4729), Fraction(78406000000000, 704798304397),
            Fraction(152786372928861455329964000000, 178194620268004044304407)))

    def test_WB_C09_001_reject_schema_and_coverage(self):
        loader = charts.load_common_comparison
        for raw in (mutate(0, 1, 'wrong'), mutate(2, 0, '2011'), mutate(14, 0, '2025'),
                    b'\n'.join(COMMON.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                loader(raw)

    def test_WB_C09_002_reject_invalid_indices_and_baseline(self):
        loader = charts.load_common_comparison
        for value in ('0', '-1', '1/0', 'nan', '1.2', ''):
            with self.assertRaises(ValueError):
                loader(mutate(14, 3, value))
        for col in (1, 2, 3):
            with self.assertRaises(ValueError):
                loader(mutate(1, col, '99'))

    def test_WB_C09_003_reject_inconsistent_sources(self):
        bread, gold, btc, common = inputs()
        bad_common = common[:-1] + (replace(common[-1], btc_index=Fraction(999)),)
        bad_gold = tuple(replace(p, pounds_per_troy_ounce=p.pounds_per_troy_ounce * 2)
                         if p.pounds_per_troy_ounce is not None else p for p in gold)
        bad_btc = btc[:-2] + (replace(btc[-2], pounds_per_btc=Fraction(1)), btc[-1])
        for args in ((bread, gold, btc, bad_common), (bread, bad_gold, btc, common),
                     (bread, gold, bad_btc, common), (bread[:-1], gold, btc, common),
                     (bread, gold, btc, tuple(reversed(common)))):
            with self.assertRaises(ValueError):
                charts.c09_model(*args)

    def test_WB_C09_004_shared_positive_log_axis(self):
        chart = model()
        self.assertEqual((chart.x_min, chart.x_max), (2011, 2024))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(10), Fraction(10**6)))
        self.assertTrue(all(chart.y_min <= getattr(p, f) <= chart.y_max
                            for p in chart.points for f in FIELDS))

    def test_BB_C09_006_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c09_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C09_005_three_series_shared_log_geometry(self):
        chart = model()
        root = ET.fromstring(charts.render_c09_svg(chart))
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 3)
        styles = set()
        for field in FIELDS:
            line = root.find(f".//s:polyline[@id='C09-{field.removesuffix('_index')}']", NS)
            self.assertIsNotNone(line)
            styles.add(line.attrib.get('stroke-dasharray', 'solid'))
            xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
            self.assertEqual(len(xy), 14)
            for (x, y), p in zip(xy, chart.points):
                self.assertAlmostEqual(x, 230 + (p.year - 2011) / 13 * 1510, places=2)
                self.assertAlmostEqual(y, 802 - math.log(float(getattr(p, field) / 10))
                                       / math.log(10**5) * 564, places=2)
        self.assertEqual(len(styles), 3)

    def test_BB_C09_007_visible_labels_and_disclosures(self):
        root = ET.fromstring(charts.render_c09_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('dollar', 'gold', 'bitcoin', 'bread', '2011', '2024', 'logarithmic',
                      '73.3', '111.2', '857,413', 'coin metrics', 'cc by-nc 4.0'):
            self.assertIn(label, visible)

    def test_BB_C09_008_notes_sources_and_limitations(self):
        notes = charts.render_c09_notes(model()).decode('utf-8').lower()
        for label in ('c09', 'i.7', '2011', '2024', '2025', '2010', 'partial', 'bread',
                      'rational arithmetic', 'logarithmic', 'cpi', 'coin metrics', 'usgs',
                      'apu0000702111', 'cc by-nc 4.0', 'https://creativecommons.org/licenses/by-nc/4.0/',
                      'modifications', 'baseline', 'not a forecast'):
            self.assertIn(label, notes)

    def test_WB_C09_006_deterministic_retained_artifacts(self):
        outputs = charts.c09_outputs(ROOT)
        self.assertEqual(outputs, charts.c09_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C09.svg', 'charts/C09-notes.md'})
        self.assertEqual(outputs['charts/C09.svg'], charts.render_c09_svg(model()))
        self.assertEqual(outputs['charts/C09-notes.md'], charts.render_c09_notes(model()))
        prior = (charts.c01_outputs(ROOT) | charts.c02_outputs(ROOT) | charts.c03_outputs(ROOT)
                 | charts.c04_outputs(ROOT) | charts.c05_outputs(ROOT) | charts.c06_outputs(ROOT)
                 | charts.c07_outputs(ROOT) | charts.c08_outputs(ROOT))
        for name, content in (prior | outputs).items():
            self.assertEqual(charts.chart_outputs(ROOT)[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C09_009_reject_corruption_of_any_source(self):
        for corrupt in PATHS:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / 'data/derived').mkdir(parents=True)
                (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
                for name, raw in zip(PATHS, (BREAD, GOLD, BTC, COMMON)):
                    (root / name).write_bytes(raw + (b'\n' if name == corrupt else b''))
                with self.assertRaises(ValueError):
                    charts.c09_outputs(root)


if __name__ == '__main__':
    unittest.main()
