"""M05/C14: nominal US federal debt on a base-10 logarithmic axis."""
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
from fractions import Fraction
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
    return charts.c14_model(charts.load_debt(RAW))


class NominalDebtTests(unittest.TestCase):
    def test_BB_C14_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS08']
        self.assertEqual(ds['derived_path'], PATH)
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(ROWS), 82)
        self.assertEqual(tuple(r['period'] for r in ROWS), PERIODS)

    def test_BB_C14_002_period_coverage(self):
        points = charts.load_debt(RAW)
        self.assertEqual(tuple(p.period for p in points), PERIODS)
        self.assertEqual(tuple(p.period_end for p in points),
                         tuple(date.fromisoformat(r['period_end']) for r in ROWS))

    def test_BB_C14_003_exact_nominal_units(self):
        for p, row in zip(charts.load_debt(RAW), ROWS):
            for field in ('gross', 'public'):
                value = getattr(p, field + '_trillions')
                self.assertIsInstance(value, Fraction)
                self.assertEqual(value, Fraction(row[field + '_millions']) / 1_000_000)

    def test_BB_C14_004_independent_endpoints(self):
        points = charts.load_debt(RAW)
        self.assertEqual((points[0].gross_trillions, points[0].public_trillions),
                         (Fraction(260123, 1_000_000), Fraction(235182, 1_000_000)))
        self.assertEqual((points[-1].gross_trillions, points[-1].public_trillions),
                         (Fraction(37374964, 1_000_000), Fraction(30167224, 1_000_000)))

    def test_BB_C14_005_transition_quarter(self):
        points = {p.period: p for p in charts.load_debt(RAW)}
        self.assertEqual(points['1976'].period_end, date(1976, 6, 30))
        self.assertEqual(points['TQ'].period_end, date(1976, 9, 30))
        self.assertEqual(points['1977'].period_end, date(1977, 9, 30))
        self.assertEqual(points['TQ'].gross_trillions, Fraction(643561, 1_000_000))
        self.assertEqual(points['TQ'].public_trillions, Fraction(495509, 1_000_000))

    def test_BB_C14_006_public_is_subset_of_gross(self):
        for p, row in zip(charts.load_debt(RAW), ROWS):
            self.assertGreater(p.public_trillions, 0)
            self.assertGreaterEqual(p.gross_trillions, p.public_trillions)
            self.assertLessEqual(abs((p.gross_trillions - p.public_trillions) * 1_000_000
                                     - int(row['government_millions'])), 1)

    def test_WB_C14_001_reject_schema_and_coverage_mutations(self):
        for raw in (RAW.replace(b'gross_millions', b'wrong', 1),
                    mutate('1946', 'period', '1945'),
                    mutate('TQ', 'period_end', '1976-06-30'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.subTest(raw=raw[:100]), self.assertRaises(ValueError):
                charts.load_debt(raw)

    def test_WB_C14_002_reject_invalid_nominal_values(self):
        for period, field, value in (('1945', 'gross_millions', '0'),
                                     ('1945', 'public_millions', '-1'),
                                     ('1945', 'public_millions', '260124'),
                                     ('1945', 'gross_millions', '260123.0'),
                                     ('1945', 'gross_millions', '260125'),
                                     ('1945', 'public_millions', '235184')):
            with self.subTest(period=period, field=field, value=value), self.assertRaises(ValueError):
                charts.load_debt(mutate(period, field, value))

    def test_WB_C14_003_model_axis_and_bounds(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C14')
        self.assertEqual((chart.x_min, chart.x_max), (date(1945, 6, 30), date(2025, 9, 30)))
        self.assertEqual((chart.y_min, chart.y_max), (Fraction(1, 10), Fraction(100)))
        self.assertEqual(chart.points, charts.load_debt(RAW))

    def test_WB_C14_004_model_reject_invalid_points(self):
        points = charts.load_debt(RAW)
        for invalid in (points[:-1], points[:32] + points[33:],
                        (replace(points[0], gross_trillions=Fraction(101)),) + points[1:],
                        (replace(points[0], public_trillions=Fraction(-1)),) + points[1:],
                        (replace(points[0], public_trillions=Fraction(0)),) + points[1:],
                        (replace(points[0], public_trillions=Fraction(1, 100)),) + points[1:]):
            with self.subTest(count=len(invalid)), self.assertRaises(ValueError):
                charts.c14_model(invalid)

    def test_BB_C14_007_accessible_svg(self):
        root = ET.fromstring(charts.render_c14_svg(model()))
        self.assertEqual((root.attrib['width'], root.attrib['height'], root.attrib['viewBox']),
                         ('1920', '1080', '0 0 1920 1080'))
        self.assertEqual(root.attrib['role'], 'img')
        self.assertEqual(root.attrib['aria-labelledby'], 'chart-title chart-description')
        for tag, ident in (('title', 'chart-title'), ('desc', 'chart-description')):
            self.assertTrue(root.find(f"s:{tag}[@id='{ident}']", NS).text)

    def test_WB_C14_005_geometry_uses_actual_dates(self):
        chart = model()
        root = ET.fromstring(charts.render_c14_svg(chart))
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 2)
        for ident, field in (('C14-gross', 'gross_trillions'), ('C14-public', 'public_trillions')):
            line = root.find(f".//s:polyline[@id='{ident}']", NS)
            self.assertIsNotNone(line)
            self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'public_trillions')
            xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
            self.assertEqual(len(xy), 82)
            for (x, y), p in zip(xy, chart.points):
                elapsed = (p.period_end - chart.x_min).days
                duration = (chart.x_max - chart.x_min).days
                self.assertAlmostEqual(x, 230 + elapsed / duration * 1510, places=2)
                self.assertAlmostEqual(y, 802 - (math.log10(float(getattr(p, field))) + 1) / 3 * 564, places=2)
            self.assertLess(xy[32][0] - xy[31][0], xy[33][0] - xy[32][0])

    def test_WB_C14_007_logarithmic_ticks(self):
        root = ET.fromstring(charts.render_c14_svg(model()))
        ticks = {e.text: e for e in root.findall('.//s:text', NS)
                 if e.attrib.get('text-anchor') == 'end'}
        for value in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100):
            label = f'${value:g}'
            self.assertIn(label, ticks)
            self.assertAlmostEqual(float(ticks[label].attrib['y']) - 12,
                                   802 - (math.log10(value) + 1) / 3 * 564,
                                   places=2)
        self.assertNotIn('$0', ticks)

    def test_BB_C14_008_visible_labels_and_caveats(self):
        root = ET.fromstring(charts.render_c14_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('gross federal debt', 'debt held by the public', 'trillions', 'nominal',
                      '1945', '2025', '1976', 'transition', 'omb', '7.1', 'logarithmic',
                      'equal ratios'):
            self.assertIn(label, visible)

    def test_BB_C14_009_notes_and_source_limitations(self):
        notes = charts.render_c14_notes(model()).decode('utf-8').lower()
        for label in ('c14', '1945', '2025', '1976', 'transition quarter', 'fiscal year',
                      'june', 'september', 'gross', 'public', 'intragovernmental',
                      'nominal', 'inflation', '37.37', '30.17', 'omb', '7.1',
                      'https://www.govinfo.gov/', 'money creation', 'logarithmic', 'percentage'):
            self.assertIn(label, notes)

    def test_WB_C14_006_deterministic_artifacts_and_prior_preservation(self):
        outputs = charts.c14_outputs(ROOT)
        self.assertEqual(outputs, charts.c14_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C14.svg', 'charts/C14-notes.md'})
        self.assertEqual(outputs['charts/C14.svg'], charts.render_c14_svg(model()))
        self.assertEqual(outputs['charts/C14-notes.md'], charts.render_c14_notes(model()))
        prior = {}
        for i in range(1, 14):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C14_010_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c14_outputs(root)


if __name__ == '__main__':
    unittest.main()
