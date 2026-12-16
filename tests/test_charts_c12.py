"""M05/C12: monetary aggregates with the May 2020 definition break."""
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

PATH = 'data/derived/ds07-money-annual.csv'
RAW = (ROOT / PATH).read_bytes()
NS = {'s': 'http://www.w3.org/2000/svg'}
ROWS = list(csv.DictReader(io.StringIO(RAW.decode('ascii'))))


def mutate(year, field, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[year - 1959 + 1][rows[0].index(field)] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c12_model(charts.load_money(RAW))


class MonetaryAggregateTests(unittest.TestCase):
    def test_BB_C12_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS07']
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(ds['derived_path'], PATH)
        self.assertEqual(len(ROWS), 67)

    def test_BB_C12_002_coverage(self):
        points = charts.load_money(RAW)
        self.assertEqual(tuple(p.year for p in points), tuple(range(1959, 2026)))
        self.assertEqual(tuple(p.m1_definition for p in points),
                         ('old',) * 61 + ('transition',) + ('new',) * 5)

    def test_BB_C12_003_exact_values(self):
        for p, row in zip(charts.load_money(RAW), ROWS):
            self.assertEqual(p.m1_billions, Fraction(row['m1_billions']) if row['m1_billions'] else None)
            self.assertEqual(p.m2_billions, Fraction(row['m2_billions']))
            self.assertIsInstance(p.m2_billions, Fraction)
            if p.year != 2020:
                self.assertIsInstance(p.m1_billions, Fraction)
                self.assertTrue(0 < p.m1_billions <= p.m2_billions)

    def test_BB_C12_004_transition_retains_m2(self):
        points = charts.load_money(RAW)
        p = points[2020 - 1959]
        self.assertIsNone(p.m1_billions)
        self.assertEqual(p.m2_billions, Fraction(141573, 8))
        self.assertEqual(points[-1].m2_billions, Fraction(438731, 20))
        self.assertNotEqual(points[-1].m2_billions, Fraction(43821, 2))

    def test_WB_C12_001_reject_schema_and_coverage(self):
        loader = charts.load_money
        for raw in (RAW.replace(b'm1_billions', b'wrong', 1),
                    mutate(1960, 'year', '1959'), mutate(2020, 'm1_definition', 'new'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.assertRaises(ValueError):
                loader(raw)

    def test_WB_C12_002_reject_invalid_values_and_gap_mutations(self):
        loader = charts.load_money
        for year, field, value in ((2020, 'm1_billions', '1'), (2019, 'm1_billions', ''),
                                   (2021, 'm1_billions', '0'), (2025, 'm1_billions', '99999'),
                                   (2025, 'm2_billions', '1/0'), (2025, 'm2_billions', '-1'),
                                   (2025, 'm2_billions', 'NaN'), (2025, 'm2_billions', '')):
            with self.assertRaises(ValueError):
                loader(mutate(year, field, value))

    def test_WB_C12_003_model_exact_trillions_and_axis(self):
        chart = model()
        self.assertEqual(chart.chart_id, 'C12')
        self.assertEqual((chart.x_min, chart.x_max, chart.y_min, chart.y_max),
                         (1959, 2025, Fraction(0), Fraction(25)))
        self.assertEqual(len(chart.points), 67)
        for p, row in zip(chart.points, ROWS):
            self.assertEqual(p.year, int(row['year']))
            self.assertEqual(p.m1_trillions, Fraction(row['m1_billions']) / 1000 if row['m1_billions'] else None)
            self.assertEqual(p.m2_trillions, Fraction(row['m2_billions']) / 1000)
            self.assertIsInstance(p.m2_trillions, Fraction)
            if p.m1_trillions is not None:
                self.assertIsInstance(p.m1_trillions, Fraction)

    def test_WB_C12_004_model_reject_bad_input(self):
        points = charts.load_money(RAW)
        for bad in (points[:-1], tuple(reversed(points)),
                    points[:61] + (replace(points[61], m1_billions=Fraction(1)),) + points[62:],
                    points[:-1] + (replace(points[-1], m2_billions=Fraction(26_000)),)):
            with self.assertRaises(ValueError):
                charts.c12_model(bad)

    def test_BB_C12_005_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c12_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C12_005_three_series_with_m1_gap_and_shared_geometry(self):
        chart = model()
        root = ET.fromstring(charts.render_c12_svg(chart))
        lines = root.findall('.//s:polyline', NS)
        self.assertEqual(len(lines), 3)
        for ident, points, field in (
                ('C12-m1-old', chart.points[:61], 'm1_trillions'),
                ('C12-m1-new', chart.points[62:], 'm1_trillions'),
                ('C12-m2', chart.points, 'm2_trillions')):
            line = root.find(f".//s:polyline[@id='{ident}']", NS)
            self.assertIsNotNone(line)
            self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'm1_trillions')
            xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
            self.assertEqual(len(xy), len(points))
            for (x, y), p in zip(xy, points):
                self.assertAlmostEqual(x, 230 + (p.year - 1959) / 66 * 1510, places=2)
                self.assertAlmostEqual(y, 802 - float(getattr(p, field) / 25) * 564, places=2)

    def test_BB_C12_006_visible_units_and_definition_break(self):
        root = ET.fromstring(charts.render_c12_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('m1', 'm2', 'trillions', '1959', '2025', '2020', 'definition',
                      'may', '18.75', '21.94', 'federal reserve', 'fred'):
            self.assertIn(label, visible)

    def test_BB_C12_007_notes_and_source_limitations(self):
        notes = charts.render_c12_notes(model()).decode('utf-8').lower()
        for label in ('c12', '1959', '2019', '2020', '2021', '2025', 'may', 'definition',
                      'savings deposits', 'reclassification', 'seasonally adjusted',
                      'annual mean', '12 months', 'm1sl', 'm2sl', 'fred', 'federal reserve',
                      'rational arithmetic', 'not', 'inflation'):
            self.assertIn(label, notes)

    def test_WB_C12_006_deterministic_retained_artifacts_and_prior_preservation(self):
        outputs = charts.c12_outputs(ROOT)
        self.assertEqual(outputs, charts.c12_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C12.svg', 'charts/C12-notes.md'})
        self.assertEqual(outputs['charts/C12.svg'], charts.render_c12_svg(model()))
        self.assertEqual(outputs['charts/C12-notes.md'], charts.render_c12_notes(model()))
        prior = {}
        for i in range(1, 12):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C12_008_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c12_outputs(root)

    def test_WB_C12_007_model_preserves_definition_break(self):
        chart = model()
        self.assertEqual(tuple(p.year for p in chart.points if p.m1_trillions is None), (2020,))
        self.assertEqual(chart.points[60].m1_trillions, Fraction(58088, 15000))
        self.assertEqual(chart.points[62].m1_trillions, Fraction(2326703, 120000))
        self.assertEqual(chart.points[-1].m1_trillions, Fraction(224959, 12000))


if __name__ == '__main__':
    unittest.main()
