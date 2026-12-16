"""M05/C13: annual M2 growth versus CPI inflation on matched months."""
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
ROWS = list(csv.DictReader(io.StringIO(RAW.decode('ascii'))))
NS = {'s': 'http://www.w3.org/2000/svg'}


def mutate(year, field, value):
    rows = list(csv.reader(io.StringIO(RAW.decode('ascii'))))
    rows[year - 1959 + 1][rows[0].index(field)] = value
    out = io.StringIO(newline='')
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue().encode('ascii')


def model():
    return charts.c13_model(charts.load_money_growth(RAW))


class MoneyGrowthTests(unittest.TestCase):
    def test_BB_C13_001_frozen_source(self):
        ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS07']
        self.assertEqual(ds['derived_path'], PATH)
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ds['derived_sha256'])
        self.assertEqual(len(ROWS), 67)
        self.assertEqual(ds['matched_missing_months'], ['2025-10-01'])

    def test_BB_C13_002_year_coverage(self):
        points = charts.load_money_growth(RAW)
        self.assertEqual(tuple(p.year for p in points), tuple(range(1960, 2026)))
        self.assertEqual(tuple(p.matched_months for p in points), (12,) * 65 + (11,))

    def test_BB_C13_003_exact_matched_rates(self):
        for p, row in zip(charts.load_money_growth(RAW), ROWS[1:]):
            self.assertIsInstance(p.m2_growth_pct, Fraction)
            self.assertIsInstance(p.cpi_growth_pct, Fraction)
            self.assertEqual(p.m2_growth_pct, Fraction(row['matched_m2_growth_pct']))
            self.assertEqual(p.cpi_growth_pct, Fraction(row['cpi_growth_pct']))

    def test_BB_C13_004_independent_full_year_calculation(self):
        for p, prev, row in zip(charts.load_money_growth(RAW)[:-1], ROWS[:-2], ROWS[1:-1]):
            for field, rate in (('matched_m2_billions', p.m2_growth_pct), ('cpi', p.cpi_growth_pct)):
                self.assertEqual(rate, 100 * (Fraction(row[field]) / Fraction(prev[field]) - 1))

    def test_BB_C13_005_2025_uses_identical_month_sets(self):
        p = charts.load_money_growth(RAW)[-1]
        self.assertEqual(p.year, 2025)
        self.assertEqual(p.matched_months, 11)
        self.assertEqual(p.m2_growth_pct, Fraction(9020200, 2319953))
        self.assertEqual(p.cpi_growth_pct, Fraction(4638550, 1724301))
        self.assertNotEqual(p.m2_growth_pct, Fraction(ROWS[-1]['m2_growth_pct']))
        for field, rate in (('matched_m2_billions', p.m2_growth_pct), ('cpi', p.cpi_growth_pct)):
            self.assertNotEqual(rate, 100 * (Fraction(ROWS[-1][field]) / Fraction(ROWS[-2][field]) - 1))

    def test_BB_C13_006_negative_rates_and_transition(self):
        points = {p.year: p for p in charts.load_money_growth(RAW)}
        self.assertEqual(points[2020].m2_growth_pct, Fraction(226630, 11891))
        self.assertEqual(points[2023].m2_growth_pct, Fraction(-2213375, 647654))
        self.assertEqual(points[2009].cpi_growth_pct, Fraction(-30620, 86121))
        self.assertGreater(points[2023].cpi_growth_pct, 0)

    def test_WB_C13_001_reject_schema_coverage_and_base_mutations(self):
        loader = charts.load_money_growth
        for raw in (RAW.replace(b'matched_m2_growth_pct', b'wrong', 1),
                    mutate(1960, 'year', '1959'),
                    mutate(1959, 'matched_m2_growth_pct', '0'),
                    mutate(1959, 'cpi_growth_pct', '0'),
                    b'\n'.join(RAW.splitlines()[:-1]) + b'\n'):
            with self.subTest(raw=raw[:100]):
                with self.assertRaises(ValueError):
                    loader(raw)

    def test_WB_C13_002_reject_invalid_rates_and_month_counts(self):
        loader = charts.load_money_growth
        for year, field, value in ((2025, 'matched_months', '12'),
                                   (2024, 'matched_months', '11'),
                                   (1960, 'cpi_growth_pct', ''),
                                   (2025, 'matched_m2_growth_pct', 'NaN'),
                                   (2025, 'cpi_growth_pct', '1/0'),
                                   (2025, 'cpi_growth_pct', '-100'),
                                   (2020, 'matched_m2_growth_pct', ''),
                                   (2023, 'matched_m2_growth_pct', '1')):
            with self.subTest(year=year, field=field, value=value):
                with self.assertRaises(ValueError):
                    loader(mutate(year, field, value))

    def test_WB_C13_003_model_exact_rates_and_axis(self):
        points = charts.load_money_growth(RAW)
        chart = charts.c13_model(points)
        self.assertEqual(chart.chart_id, 'C13')
        self.assertEqual((chart.x_min, chart.x_max, chart.y_min, chart.y_max),
                         (1960, 2025, Fraction(-5), Fraction(20)))
        self.assertEqual(chart.points, points)

    def test_WB_C13_004_model_reject_bad_input(self):
        points = charts.load_money_growth(RAW)
        for bad in (points[:-1], tuple(reversed(points)),
                    points[:-1] + (replace(points[-1], matched_months=12),),
                    points[:-1] + (replace(points[-1], m2_growth_pct=Fraction(21)),),
                    points[:-1] + (replace(points[-1], cpi_growth_pct=Fraction(-6)),)):
            with self.assertRaises(ValueError):
                charts.c13_model(bad)

    def test_BB_C13_007_svg_dimensions_accessibility(self):
        root = ET.fromstring(charts.render_c13_svg(model()))
        self.assertEqual(root.attrib['viewBox'], '0 0 1920 1080')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1920', '1080'))
        self.assertTrue(root.find('s:title', NS).text)
        self.assertTrue(root.find('s:desc', NS).text)

    def test_WB_C13_005_shared_linear_geometry_and_zero_line(self):
        chart = model()
        root = ET.fromstring(charts.render_c13_svg(chart))
        self.assertEqual(len(root.findall('.//s:polyline', NS)), 2)
        for ident, field in (('C13-m2', 'm2_growth_pct'), ('C13-cpi', 'cpi_growth_pct')):
            line = root.find(f".//s:polyline[@id='{ident}']", NS)
            self.assertIsNotNone(line)
            self.assertEqual(bool(line.attrib.get('stroke-dasharray')), field == 'cpi_growth_pct')
            xy = [tuple(map(float, p.split(','))) for p in line.attrib['points'].split()]
            self.assertEqual(len(xy), 66)
            for (x, y), p in zip(xy, chart.points):
                self.assertAlmostEqual(x, 230 + (p.year - 1960) / 65 * 1510, places=2)
                self.assertAlmostEqual(y, 802 - float((getattr(p, field) + 5) / 25) * 564, places=2)
        zero = root.find(".//s:line[@id='C13-zero']", NS)
        self.assertIsNotNone(zero)
        self.assertEqual((float(zero.attrib['x1']), float(zero.attrib['x2'])), (230, 1740))
        for field in ('y1', 'y2'):
            self.assertAlmostEqual(float(zero.attrib[field]), 802 - 5 / 25 * 564, places=2)

    def test_BB_C13_008_visible_labels_and_matched_month_caveat(self):
        root = ET.fromstring(charts.render_c13_svg(model()))
        visible = ' '.join(e.text or '' for e in root.findall('.//s:text', NS)).lower()
        for label in ('m2', 'cpi', '%', '1960', '2025', '2024', '11 months', 'october',
                      'federal reserve', 'fred', 'bls'):
            self.assertIn(label, visible)

    def test_BB_C13_009_notes_and_source_limitations(self):
        notes = charts.render_c13_notes(model()).decode('utf-8').lower()
        for label in ('c13', '1959', '1960', '2025', '2024', 'october', '11 months',
                      'annual mean', 'same months', 'm2sl', 'cpiaucns', 'fred',
                      'federal reserve', 'bureau of labor statistics', 'rational arithmetic',
                      'causation', 'not'):
            self.assertIn(label, notes)

    def test_WB_C13_006_deterministic_artifacts_and_prior_preservation(self):
        outputs = charts.c13_outputs(ROOT)
        self.assertEqual(outputs, charts.c13_outputs(ROOT))
        self.assertEqual(set(outputs), {'charts/C13.svg', 'charts/C13-notes.md'})
        self.assertEqual(outputs['charts/C13.svg'], charts.render_c13_svg(model()))
        self.assertEqual(outputs['charts/C13-notes.md'], charts.render_c13_notes(model()))
        prior = {}
        for i in range(1, 13):
            prior.update(getattr(charts, f'c{i:02d}_outputs')(ROOT))
        all_outputs = charts.chart_outputs(ROOT)
        for name, content in (prior | outputs).items():
            self.assertEqual(all_outputs[name], content)
        charts.check_outputs(ROOT, prior | outputs)

    def test_BB_C13_010_reject_corrupt_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data/derived').mkdir(parents=True)
            (root / 'data/MANIFEST.json').write_bytes((ROOT / 'data/MANIFEST.json').read_bytes())
            (root / PATH).write_bytes(RAW + b'\n')
            with self.assertRaises(ValueError):
                charts.c13_outputs(root)


if __name__ == '__main__':
    unittest.main()
