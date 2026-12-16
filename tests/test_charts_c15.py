"""M05/C15: US federal debt in June 1945 dollars, logarithmic scale."""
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
from datetime import date
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import generate_charts as charts

PATH = 'data/derived/ds08-debt-annual.csv'
RAW = (ROOT / PATH).read_bytes()
ROWS = list(csv.DictReader(io.StringIO(RAW.decode('ascii'))))
PERIODS = tuple(map(str, range(1945, 1977))) + ('TQ',) + tuple(map(str, range(1977, 2026)))
NS = {'s': 'http://www.w3.org/2000/svg'}


def mutate(period, field, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[PERIODS.index(period) + 1][rows[0].index(field)] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c15_model(charts.load_real_debt(RAW))


class RealDebtTests(unittest.TestCase):
    def test_BB_C15_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS08']
        self.assertEqual(ds['derived_path'], PATH)
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(ds['real_baseline'], '1945-06-01')
        self.assertEqual(len(ROWS), 82)

    def test_BB_C15_002_period_coverage(self):
        points = charts.load_real_debt(RAW)
        self.assertEqual(tuple(p.period for p in points), PERIODS)
        self.assertEqual(tuple(p.period_end for p in points),
                         tuple(date.fromisoformat(r['period_end']) for r in ROWS))

    def test_BB_C15_003_exact_real_values(self):
        for p, row in zip(charts.load_real_debt(RAW), ROWS):
            for field in ('gross', 'public'):
                value = getattr(p, field + '_trillions')
                self.assertIsInstance(value, F)
                self.assertEqual(value, F(row['real_' + field + '_millions_1945']) / 1_000_000)

    def test_BB_C15_004_independent_deflation(self):
        for p, row in zip(charts.load_real_debt(RAW), ROWS):
            self.assertIsInstance(p.cpi, F)
            self.assertEqual(p.cpi, F(row['cpi']))
            for field in ('gross', 'public'):
                self.assertEqual(getattr(p, field + '_trillions'),
                                 F(row[field + '_millions']) * F('18.1') / p.cpi / 1_000_000)

    def test_BB_C15_005_baseline_and_endpoints(self):
        points = charts.load_real_debt(RAW)
        self.assertEqual(points[0].cpi, F('18.1'))
        self.assertEqual(points[-1].cpi, F('324.8'))
        self.assertEqual((points[0].gross_trillions, points[0].public_trillions),
                         (F(260123, 1_000_000), F(235182, 1_000_000)))
        self.assertEqual(points[-1].gross_trillions, F(1691217121, 812_000_000))
        self.assertEqual(points[-1].public_trillions, F(682533443, 406_000_000))

    def test_BB_C15_006_transition_and_subset(self):
        points = charts.load_real_debt(RAW)
        self.assertEqual(points[32].period, 'TQ')
        self.assertEqual(points[32].period_end, date(1976, 9, 30))
        self.assertEqual(points[32].gross_trillions, F(116484541, 576_000_000))
        self.assertEqual(points[32].public_trillions, F(89687129, 576_000_000))
        for p in points:
            self.assertGreater(p.public_trillions, 0)
            self.assertGreaterEqual(p.gross_trillions, p.public_trillions)

    def test_WB_C15_001_reject_schema_and_coverage_mutations(self):
        for raw in (RAW.replace(b'real_gross_millions_1945', b'wrong', 1),
                    mutate('1946', 'period', '1945'),
                    mutate('TQ', 'period_end', '1976-06-30'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.subTest(raw=raw[:100]), self.assertRaises(ValueError):
                charts.load_real_debt(raw)

    def test_WB_C15_002_reject_invalid_cpi(self):
        for period, value in (('1945', '19'), ('2025', '0'), ('2025', '-1'),
                              ('2025', '1/0'), ('2025', '324.8'), ('2025', '')):
            with self.subTest(period=period, value=value), self.assertRaises(ValueError):
                charts.load_real_debt(mutate(period, 'cpi', value))

    def test_WB_C15_003_reject_inconsistent_real_debt(self):
        for field in ('real_gross_millions_1945', 'real_public_millions_1945'):
            for value in ('0', '-1', '1/0', '123', '1.5', ''):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    charts.load_real_debt(mutate('2025', field, value))
        with self.assertRaises(ValueError):
            charts.load_real_debt(mutate('1945', 'gross_millions', '260125'))

    def test_WB_C15_004_model_axis_and_bounds(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C15')
        self.assertEqual((chart.x_min, chart.x_max), (date(1945, 6, 30), date(2025, 9, 30)))
        self.assertEqual((chart.y_min, chart.y_max), (F(1, 10), F(10)))
        self.assertEqual(chart.points, charts.load_real_debt(RAW))

    def test_WB_C15_005_model_reject_invalid_points(self):
        points = charts.load_real_debt(RAW)
        for invalid in (points[:-1], points[:32] + points[33:],
                        (replace(points[0], gross_trillions=F(11)),) + points[1:],
                        (replace(points[0], public_trillions=F(0)),) + points[1:],
                        (replace(points[0], public_trillions=F(-1)),) + points[1:],
                        (replace(points[0], public_trillions=F(1, 100)),) + points[1:],
                        (replace(points[0], public_trillions=F(1)),) + points[1:]):
            with self.subTest(count=len(invalid)), self.assertRaises(ValueError):
                charts.c15_model(invalid)

    def test_BB_C15_007_accessible_svg(self):
        root = ET.fromstring(charts.render_c15_svg(model()))
        self.assertEqual((root.attrib['width'], root.attrib['height'], root.attrib['viewBox']),
                         ('1920', '1080', '0 0 1920 1080'))
        self.assertEqual(root.attrib['role'], 'img')
        self.assertEqual(root.attrib['aria-labelledby'], 'chart-title chart-description')
        for tag, ident in (('title', 'chart-title'), ('desc', 'chart-description')):
            self.assertTrue(root.find(f"s:{tag}[@id='{ident}']", NS).text)

    def test_WB_C15_006_logarithmic_geometry_and_ticks(self):
        chart = model()
        root = ET.fromstring(charts.render_c15_svg(chart))
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 2)
        for ident, field in (('C15-gross', 'gross_trillions'), ('C15-public', 'public_trillions')):
            line = root.find(f".//s:polyline[@id='{ident}']", NS)
            self.assertIsNotNone(line)
            self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'public_trillions')
            xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
            self.assertEqual(len(xy), 82)
            for (x, y), p in zip(xy, chart.points):
                elapsed = (p.period_end - chart.x_min).days
                duration = (chart.x_max - chart.x_min).days
                self.assertAlmostEqual(x, 230 + elapsed / duration * 1510, places=2)
                self.assertAlmostEqual(y, 802 - (math.log10(float(getattr(p, field))) + 1) / 2 * 564, places=2)
        ticks = {e.text: e for e in root.findall('.//s:text', NS)
                 if e.attrib.get('text-anchor') == 'end'}
        for value in (0.1, 0.2, 0.5, 1, 2, 5, 10):
            self.assertIn(f'${value:g}', ticks)
            self.assertAlmostEqual(float(ticks[f'${value:g}'].attrib['y']) - 12,
                                   802 - (math.log10(value) + 1) / 2 * 564, places=2)
        self.assertNotIn('$0', ticks)

    def test_BB_C15_008_visible_labels_and_caveats(self):
        root = ET.fromstring(charts.render_c15_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('gross federal debt', 'debt held by the public', 'trillions',
                      'june 1945', '2025', '1976', 'transition', 'omb', '7.1', 'bls',
                      'inflation-adjusted', 'logarithmic'):
            self.assertIn(label, visible)

    def test_BB_C15_009_notes_and_source_limitations(self):
        notes = charts.render_c15_notes(model()).decode('utf-8').lower()
        for label in ('c15', 'c14', 'june 1945', '2025', '1976', 'transition quarter',
                      'fiscal year', 'gross', 'public', 'cpi', '18.1', '324.8', '2.08',
                      '1.68', 'omb', '7.1', 'bls', 'cpiaucns', 'logarithmic', 'gdp'):
            self.assertIn(label, notes)

    def test_WB_C15_007_deterministic_artifacts_and_prior_preservation(self):
        outputs = charts.c15_outputs(ROOT)
        self.assertEqual(outputs, charts.c15_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C15.svg', 'charts/C15-notes.md'})
        self.assertEqual(outputs['charts/C15.svg'], charts.render_c15_svg(model()))
        self.assertEqual(outputs['charts/C15-notes.md'], charts.render_c15_notes(model()))
        prior = {}
        for i in range(1, 15):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C15_010_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c15_outputs(root)


if __name__ == '__main__':
    unittest.main()
