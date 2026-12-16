"""M05/C16: US federal debt as a percentage of GDP, linear scale."""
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
    return charts.c16_model(charts.load_debt_gdp(RAW))


class DebtGDPTests(unittest.TestCase):
    def test_BB_C16_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS08']
        self.assertEqual(ds['derived_path'], PATH)
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(ROWS), 82)
        self.assertEqual(tuple(r['period'] for r in ROWS), PERIODS)

    def test_BB_C16_002_period_coverage(self):
        points = charts.load_debt_gdp(RAW)
        self.assertEqual(tuple(p.period for p in points), PERIODS)
        self.assertEqual(tuple(p.period_end for p in points),
                         tuple(date.fromisoformat(r['period_end']) for r in ROWS))

    def test_BB_C16_003_exact_published_percentages(self):
        for p, row in zip(charts.load_debt_gdp(RAW), ROWS):
            for field in ('gross_gdp_pct', 'public_gdp_pct'):
                value = getattr(p, field)
                self.assertIsInstance(value, F)
                self.assertEqual(value, F(row[field]))
                self.assertEqual((10 * value).denominator, 1)

    def test_BB_C16_004_independent_endpoints(self):
        points = charts.load_debt_gdp(RAW)
        self.assertEqual((points[0].gross_gdp_pct, points[0].public_gdp_pct),
                         (F('114.9'), F('103.9')))
        self.assertEqual((points[-1].gross_gdp_pct, points[-1].public_gdp_pct),
                         (F('123.3'), F('99.5')))

    def test_BB_C16_005_transition_quarter(self):
        points = {p.period: p for p in charts.load_debt_gdp(RAW)}
        self.assertEqual(points['1976'].period_end, date(1976, 6, 30))
        self.assertEqual(points['TQ'].period_end, date(1976, 9, 30))
        self.assertEqual(points['1977'].period_end, date(1977, 9, 30))
        self.assertEqual((points['TQ'].gross_gdp_pct, points['TQ'].public_gdp_pct),
                         (F('34.1'), F('26.3')))

    def test_BB_C16_006_subset_and_rounding(self):
        for p, row in zip(charts.load_debt_gdp(RAW), ROWS):
            self.assertGreater(p.public_gdp_pct, 0)
            self.assertGreaterEqual(p.gross_gdp_pct, p.public_gdp_pct)
            self.assertLessEqual(abs(p.gross_gdp_pct - p.public_gdp_pct
                                     - F(row['government_gdp_pct'])), F('0.1'))
            self.assertLessEqual(abs(p.public_gdp_pct - F(row['fed_gdp_pct'])
                                     - F(row['other_gdp_pct'])), F('0.1'))

    def test_WB_C16_001_reject_schema_and_coverage_mutations(self):
        loader = charts.load_debt_gdp
        for raw in (RAW.replace(b'gross_gdp_pct', b'wrong', 1),
                    mutate('1946', 'period', '1945'),
                    mutate('TQ', 'period_end', '1976-06-30'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.subTest(raw=raw[:100]), self.assertRaises(ValueError):
                loader(raw)

    def test_WB_C16_002_reject_invalid_percentages(self):
        loader = charts.load_debt_gdp
        for field in ('gross_gdp_pct', 'public_gdp_pct', 'government_gdp_pct',
                      'fed_gdp_pct', 'other_gdp_pct'):
            for value in ('-1', '1/0', '1/3', '12.3', ''):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    loader(mutate('2025', field, value))
        for field in ('gross_gdp_pct', 'public_gdp_pct'):
            with self.assertRaises(ValueError):
                loader(mutate('2025', field, '0'))

    def test_WB_C16_003_reject_inconsistent_components(self):
        loader = charts.load_debt_gdp
        for field, value in (('gross_gdp_pct', '1235/10'),
                             ('public_gdp_pct', '124'),
                             ('government_gdp_pct', '0'),
                             ('fed_gdp_pct', '0'),
                             ('other_gdp_pct', '0')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                loader(mutate('2025', field, value))

    def test_WB_C16_004_model_axis_and_bounds(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C16')
        self.assertEqual((chart.x_min, chart.x_max), (date(1945, 6, 30), date(2025, 9, 30)))
        self.assertEqual((chart.y_min, chart.y_max), (F(0), F(140)))
        self.assertEqual(chart.points, charts.load_debt_gdp(RAW))

    def test_WB_C16_005_model_reject_invalid_points(self):
        points = charts.load_debt_gdp(RAW)
        for invalid in (points[:-1], points[:32] + points[33:],
                        (replace(points[0], gross_gdp_pct=F(141)),) + points[1:],
                        (replace(points[0], public_gdp_pct=F(0)),) + points[1:],
                        (replace(points[0], public_gdp_pct=F(-1)),) + points[1:],
                        (replace(points[0], public_gdp_pct=F(115)),) + points[1:],
                        (replace(points[0], gross_gdp_pct=F(345, 3) + F(1, 100)),) + points[1:]):
            with self.subTest(count=len(invalid)), self.assertRaises(ValueError):
                charts.c16_model(invalid)

    def test_BB_C16_007_accessible_svg(self):
        root = ET.fromstring(charts.render_c16_svg(model()))
        self.assertEqual((root.attrib['width'], root.attrib['height'], root.attrib['viewBox']),
                         ('1920', '1080', '0 0 1920 1080'))
        self.assertEqual(root.attrib['role'], 'img')
        self.assertEqual(root.attrib['aria-labelledby'], 'chart-title chart-description')
        for tag, ident in (('title', 'chart-title'), ('desc', 'chart-description')):
            self.assertTrue(root.find(f"s:{tag}[@id='{ident}']", NS).text)

    def test_WB_C16_006_linear_geometry_ticks_and_reference(self):
        chart = model()
        root = ET.fromstring(charts.render_c16_svg(chart))
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 2)
        for ident, field in (('C16-gross', 'gross_gdp_pct'), ('C16-public', 'public_gdp_pct')):
            line = root.find(f".//s:polyline[@id='{ident}']", NS)
            self.assertIsNotNone(line)
            self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'public_gdp_pct')
            xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
            self.assertEqual(len(xy), 82)
            for (x, y), p in zip(xy, chart.points):
                elapsed = (p.period_end - chart.x_min).days
                duration = (chart.x_max - chart.x_min).days
                self.assertAlmostEqual(x, 230 + elapsed / duration * 1510, places=2)
                self.assertAlmostEqual(y, 802 - float(getattr(p, field) / 140) * 564, places=2)
            self.assertLess(xy[32][0] - xy[31][0], xy[33][0] - xy[32][0])
        ticks = {e.text: e for e in root.findall('.//s:text', NS)
                 if e.attrib.get('text-anchor') == 'end'}
        for value in range(0, 141, 20):
            self.assertIn(f'{value}%', ticks)
            self.assertAlmostEqual(float(ticks[f'{value}%'].attrib['y']) - 12,
                                   802 - value / 140 * 564, places=2)
        reference = root.find(".//s:line[@id='C16-100']", NS)
        self.assertIsNotNone(reference)
        self.assertEqual((float(reference.attrib['x1']), float(reference.attrib['x2'])), (230, 1740))
        for field in ('y1', 'y2'):
            self.assertAlmostEqual(float(reference.attrib[field]), 802 - 100 / 140 * 564, places=2)

    def test_BB_C16_008_visible_labels_and_caveats(self):
        root = ET.fromstring(charts.render_c16_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('gross federal debt', 'debt held by the public', 'gdp', '1945', '2025',
                      '1976', 'transition', 'omb', '7.1', '100%', 'published'):
            self.assertIn(label, visible)

    def test_BB_C16_009_notes_and_source_limitations(self):
        notes = charts.render_c16_notes(model()).decode('utf-8').lower()
        for label in ('c16', 'c14', 'c15', '1945', '2025', '1976', 'transition quarter',
                      'fiscal year', 'gross', 'public', 'gdp', '114.9%', '103.9%',
                      '123.3%', '99.5%', '100%', 'annual', 'published', 'rounding',
                      'omb', '7.1', 'https://www.govinfo.gov/', 'affordability', 'money creation'):
            self.assertIn(label, notes)

    def test_WB_C16_007_deterministic_artifacts_and_prior_preservation(self):
        outputs = charts.c16_outputs(ROOT)
        self.assertEqual(outputs, charts.c16_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C16.svg', 'charts/C16-notes.md'})
        self.assertEqual(outputs['charts/C16.svg'], charts.render_c16_svg(model()))
        self.assertEqual(outputs['charts/C16-notes.md'], charts.render_c16_notes(model()))
        prior = {}
        for i in range(1, 16):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C16_010_reject_corrupt_source(self):
        output = charts.c16_outputs
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                output(root)


if __name__ == '__main__':
    unittest.main()
