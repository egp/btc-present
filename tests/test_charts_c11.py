"""M05/C11: combined incremental and cumulative scheduled issuance."""
import hashlib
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
CAP = 2_099_999_997_690_000
END = (date(2050, 1, 1) - date(2009, 1, 3)).days * 144
YEARS = (2009, 2015, 2020, 2025, 2030, 2035, 2040, 2045, 2050)


def expected_sats(height):
    # Sum the subsidies of blocks strictly below the boundary height.
    return sum((INITIAL >> i) * max(0, min(INTERVAL, height-i*INTERVAL))
               for i in range(33))


def model():
    return charts.c11_model(charts.load_issuance(RAW))


class CumulativeIssuanceTests(unittest.TestCase):
    def test_BB_C11_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS06']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(RAW.splitlines()), 35)

    def test_BB_C11_002_full_model_and_boundaries(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C11')
        self.assertEqual(chart.eras, charts.load_issuance(RAW))
        self.assertEqual((chart.x_min, chart.x_max), (0, 7_140_000))
        self.assertEqual(tuple(p.height for p in chart.points),
                         tuple(range(0, 7_140_001, INTERVAL)))
        self.assertEqual(tuple(p.cumulative_sats for p in chart.points),
                         tuple(expected_sats(h) for h in range(0, 7_140_001, INTERVAL)))
        self.assertTrue(all(type(p.cumulative_sats) is int for p in chart.points))

    def test_BB_C11_003_exact_arbitrary_height_and_genesis_convention(self):
        cumulative = charts.c11_cumulative_sats
        eras = charts.load_issuance(RAW)
        for h in (0, 1, 2, 209_999, 210_000, 210_001, 840_000,
                  END, 6_929_999, 6_930_000, 7_140_000, 10**10):
            self.assertEqual(cumulative(eras, h), expected_sats(h))
        self.assertEqual(cumulative(eras, 0), 0)
        self.assertEqual(cumulative(eras, 1), INITIAL)
        self.assertEqual(cumulative(eras, 210_000), 1_050_000_000_000_000)

    def test_BB_C11_004_exact_ceiling_and_genesis_exclusion(self):
        chart = model()
        self.assertEqual(chart.points[-2].cumulative_sats, CAP)
        self.assertEqual(chart.points[-1].cumulative_sats, CAP)
        self.assertEqual(chart.eras[-1].cumulative_excluding_genesis_sats, CAP-INITIAL)
        self.assertLess(CAP, 21_000_000 * 100_000_000)

    def test_WB_C11_001_reject_invalid_eras_and_height(self):
        cumulative = charts.c11_cumulative_sats
        eras = charts.load_issuance(RAW)
        for h in (-1, True, 1.5, '1'):
            with self.assertRaises(ValueError):
                cumulative(eras, h)
        for bad in (eras[:-1], tuple(reversed(eras)),
                    (replace(eras[0], cumulative_subsidy_sats=0),) + eras[1:]):
            with self.assertRaises(ValueError):
                charts.c11_model(bad)
            with self.assertRaises(ValueError):
                cumulative(bad, 1)

    def test_WB_C11_002_exact_display_endpoint_and_axis(self):
        chart = model()
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(0), Fraction(22_000_000)))
        self.assertEqual(chart.display_end, END)
        self.assertEqual(charts.c11_cumulative_sats(chart.eras, END), 2_098_223_203_096_944)
        self.assertTrue(all(0 <= p.cumulative_sats <= CAP for p in chart.points))
        self.assertTrue(all(a.cumulative_sats <= b.cumulative_sats
                            for a, b in zip(chart.points, chart.points[1:])))

    def test_BB_C11_005_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C11_003_piecewise_linear_geometry_and_exact_clip(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        line = root.find(".//s:polyline[@id='C11-series']", NS)
        self.assertIsNotNone(line)
        xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
        heights = tuple(range(0, END+1, INTERVAL)) + (END,)
        self.assertEqual(len(xy), len(heights))
        for (x, y), h in zip(xy, heights):
            self.assertAlmostEqual(x, 230 + h / END * 1460, places=2)
            self.assertAlmostEqual(y, 802 - expected_sats(h) / (22_000_000 * 100_000_000) * 564, places=2)
        self.assertTrue(all(a[0] < b[0] and a[1] >= b[1] for a, b in zip(xy, xy[1:])))

    def test_WB_C11_004_top_height_axis(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        axis = root.find(".//s:g[@id='C11-height-axis']", NS)
        self.assertIsNotNone(axis)
        labels = axis.findall('s:text', NS)
        ticks = axis.findall('s:line', NS)
        heights = tuple(range(0, END+1, 250_000))
        self.assertEqual(len(labels), len(heights))
        self.assertEqual(len(ticks), len(heights))
        for h, label, tick in zip(heights, labels, ticks):
            self.assertEqual(Fraction(label.text)*1_000_000, h)
            self.assertAlmostEqual(float(label.attrib['x']), 230+h/END*1460, places=2)
            self.assertAlmostEqual(float(tick.attrib['x1']), float(label.attrib['x']), places=2)
            self.assertEqual(float(tick.attrib['y2']), 238)
            self.assertLess(float(label.attrib['y']), 238)

    def test_WB_C11_005_bottom_calendar_axis(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        axis = root.find(".//s:g[@id='C11-calendar-axis']", NS)
        self.assertIsNotNone(axis)
        self.assertEqual(axis.find('s:title', NS).text, 'Approximate calendar year (10 min/block)')
        labels = axis.findall('s:text', NS)
        ticks = axis.findall('s:line', NS)
        self.assertEqual(tuple(int(label.text) for label in labels), YEARS)
        self.assertEqual(len(ticks), len(YEARS))
        for year, label, tick in zip(YEARS, labels, ticks):
            h = 0 if year == 2009 else (date(year, 1, 1)-date(2009, 1, 3)).days*144
            self.assertAlmostEqual(float(label.attrib['x']), 230+h/END*1460, places=2)
            self.assertAlmostEqual(float(tick.attrib['x1']), float(label.attrib['x']), places=2)
            self.assertEqual(float(tick.attrib['y1']), 802)
            self.assertGreater(float(label.attrib['y']), 802)

    def test_BB_C11_006_visible_units_ceiling_and_caveats(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('cumulative', 'btc', 'millions', '21 million', '2050', '2009',
                      'approximate', 'block height', 'not circulating', 'ds06',
                      'new btc per block (left)', 'right', 'fees'):
            self.assertIn(label, visible)

    def test_BB_C11_007_notes_sources_and_limitations(self):
        notes = charts.render_c11_notes(model()).decode('utf-8').lower()
        for label in ('c11', 'ii.3', '20,999,999.9769', '20,999,949.9769',
                      '6,930,000', 'genesis', 'unspendable', 'before', 'not circulating',
                      '2009-01-03', '144 blocks per day', '2050', '2140', 'fees', 'bip 42',
                      '20,982,232', 'rational arithmetic', 'not actual historical dates',
                      'left', 'right', 'slope', 'c10'):
            self.assertIn(label, notes)

    def test_WB_C11_006_deterministic_artifacts_and_prior_preservation(self):
        outputs = charts.c11_outputs(ROOT)
        self.assertEqual(outputs, charts.c11_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C11.svg', 'charts/C11-notes.md'})
        self.assertEqual(outputs['charts/C11.svg'], charts.render_c11_svg(model()))
        self.assertEqual(outputs['charts/C11-notes.md'], charts.render_c11_notes(model()))
        prior = {}
        for i in range(1, 11):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        for name, content in (prior | outputs).items():
            self.assertEqual(charts.chart_outputs(ROOT)[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_WB_C11_007_incremental_step_geometry_and_integral(self):
        chart = model()
        root = ET.fromstring(charts.render_c11_svg(chart))
        subsidy = root.find(".//s:polyline[@id='C10-series']", NS)
        cumulative = root.find(".//s:polyline[@id='C11-series']", NS)
        self.assertIsNotNone(subsidy)
        self.assertIsNotNone(cumulative)
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 2)
        self.assertFalse(subsidy.attrib.get('stroke-dasharray'))
        self.assertTrue(cumulative.attrib.get('stroke-dasharray'))
        self.assertNotEqual(subsidy.attrib['stroke'], cumulative.attrib['stroke'])
        coords = [tuple(map(float, p.split(','))) for p in subsidy.attrib['points'].split()]
        expected = [(h, INITIAL >> i) for i in range(34) if i*INTERVAL < END
                    for h in (i*INTERVAL, min((i+1)*INTERVAL, END))]
        self.assertEqual(len(coords), len(expected))
        for (x, y), (height, sats) in zip(coords, expected):
            self.assertAlmostEqual(x, 230 + height / END * 1460, places=2)
            self.assertAlmostEqual(y, 802 - sats / INITIAL * 564, places=2)
        for (a, sats), (b, same_sats) in zip(expected[::2], expected[1::2]):
            self.assertEqual(sats, same_sats)
            self.assertEqual(charts.c11_cumulative_sats(chart.eras, b)
                             - charts.c11_cumulative_sats(chart.eras, a), (b-a)*sats)

    def test_WB_C11_008_independent_vertical_axes_and_cap(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        for ident, values, maximum, x in (
                ('C11-subsidy-axis', (0, 10, 20, 30, 40, 50), 50, 206),
                ('C11-cumulative-axis', (0, 5, 10, 15, 20), 22, 1714)):
            axis = root.find(f".//s:g[@id='{ident}']", NS)
            self.assertIsNotNone(axis)
            labels = axis.findall('s:text', NS)
            self.assertEqual(tuple(int(p.text) for p in labels), values)
            for label, value in zip(labels, values):
                self.assertAlmostEqual(float(label.attrib['x']), x, places=2)
                self.assertAlmostEqual(float(label.attrib['y']), 814-value/maximum*564, places=2)
        cap = root.find(".//s:line[@id='C11-cap']", NS)
        self.assertIsNotNone(cap)
        for key in ('y1', 'y2'):
            self.assertAlmostEqual(float(cap.attrib[key]), 802-CAP/(22_000_000*100_000_000)*564, places=2)
        self.assertEqual((float(cap.attrib['x1']), float(cap.attrib['x2'])), (230, 1690))
        self.assertTrue(cap.attrib.get('stroke-dasharray'))

    def test_WB_C11_009_unlabeled_2027_reference_geometry(self):
        root = ET.fromstring(charts.render_c11_svg(model()))
        height = (date(2027, 1, 1)-date(2009, 1, 3)).days*144
        expected_x = 230 + height / END * 1460
        guides = [line for line in root.findall('.//s:line', NS)
                  if line.attrib.get('y1') == '238' and line.attrib.get('y2') == '802'
                  and abs(float(line.attrib['x1'])-expected_x) < 0.01
                  and abs(float(line.attrib['x2'])-expected_x) < 0.01]
        self.assertEqual(len(guides), 1)
        self.assertEqual(guides[0].attrib.get('id'), 'C11-reference-2027')
        self.assertTrue(guides[0].attrib.get('stroke-dasharray'))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS))
        self.assertNotIn('2027', visible)
        self.assertIn('2027', root.find('s:desc', NS).text)
        notes = charts.render_c11_notes(model()).decode('utf-8')
        self.assertIn('2027-01-01', notes)
        self.assertIn('not a protocol event', notes)

    def test_BB_C11_008_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c11_outputs(root)


if __name__ == '__main__':
    unittest.main()
