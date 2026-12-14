"""DS08 acceptance tests: OMB Table 7.1 and fiscal-year CPI alignment."""
import csv
import hashlib
import io
import unittest
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile

from scripts.transform_debt import annual_debt, debt_csv, parse_omb

ROOT = Path(__file__).resolve().parents[1]
OMB = (ROOT / 'data/raw/ds08-omb-table-7.1.xlsx').read_bytes()
CPI = (ROOT / 'data/raw/ds01-cpi-u-monthly.csv').read_bytes()
CPI_VALUES = {r['observation_date']: F(r['CPIAUCNS']) for r in
              csv.DictReader(io.StringIO(CPI.decode('ascii'))) if r['CPIAUCNS']}
LABELS = [str(y) for y in range(1940, 1977)] + ['TQ'] + [str(y) for y in range(1977, 2026)]
ANALYTICAL = LABELS[5:]


def mutate_sheet(old: bytes, new: bytes) -> bytes:
    """Change exactly one XML fragment without invalidating the ZIP."""
    result = io.BytesIO()
    with ZipFile(io.BytesIO(OMB)) as source, ZipFile(result, 'w') as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == 'xl/worksheets/sheet1.xml':
                assert data.count(old) == 1, old
                data = data.replace(old, new)
            target.writestr(item, data)
    return result.getvalue()


class DebtTests(unittest.TestCase):
    def test_BB_DEBT_001_source_integrity(self):
        self.assertEqual(hashlib.sha256(OMB).hexdigest(),
                         'c3cfce645fe7e4eb9beeb46a970e2b0b30301f02f03f3e5461e9950538641ff9')
        self.assertEqual(hashlib.sha256(CPI).hexdigest(),
                         '85a3e0abd62a9506d2249b327ca8c05ad2456830115b964a44c720aabb8fe4df')

    def test_BB_DEBT_002_source_coverage(self):
        rows = parse_omb(OMB)
        self.assertEqual(list(rows), LABELS)
        self.assertEqual(len(rows), 87)

    def test_BB_DEBT_003_source_values(self):
        rows = parse_omb(OMB)
        self.assertEqual(tuple(rows['1945']), (260123, 24941, 235182, 21792, 213390,
                         F('114.9'), F('11.0'), F('103.9'), F('9.6'), F('94.3')))
        self.assertEqual(tuple(rows['2025']), (37374964, 7207740, 30167224, 4196345, 25970879,
                         F('123.3'), F('23.8'), F('99.5'), F('13.8'), F('85.6')))

    def test_BB_DEBT_004_invalid_zip(self):
        with self.assertRaises(ValueError):
            parse_omb(b'not an Excel workbook')

    def test_BB_DEBT_005_invalid_value(self):
        with self.assertRaises(ValueError):
            parse_omb(mutate_sheet(b'<v>260123</v>', b'<v>-260123</v>'))

    def test_BB_DEBT_006_bad_component_total(self):
        with self.assertRaises(ValueError):
            parse_omb(mutate_sheet(b'<v>260123</v>', b'<v>260125</v>'))

    def test_BB_DEBT_007_cpi_validation(self):
        invalid = CPI.replace(b'1945-06-01,18.100', b'1945-06-01,0', 1)
        self.assertNotEqual(invalid, CPI)
        with self.assertRaises(ValueError):
            annual_debt(OMB, invalid)

    def test_WB_DEBT_001_rounding_precision(self):
        rows = parse_omb(OMB)
        self.assertEqual(rows['1976'].gross_gdp_pct, F('35.2'))
        self.assertEqual(rows['1990'].gross_millions, 3206290)
        self.assertEqual(rows['1990'].government_millions, 794733)
        self.assertEqual(rows['1990'].public_millions, 2411558)
        for row in rows.values():
            self.assertLessEqual(abs(row.gross_millions-row.government_millions-row.public_millions), 1)
            self.assertLessEqual(abs(row.public_millions-row.fed_millions-row.other_millions), 1)
            for pct in row[5:]:
                self.assertIsInstance(pct, F)
                self.assertEqual((10*pct).denominator, 1)

    def test_WB_DEBT_002_analytical_coverage(self):
        rows = annual_debt(OMB, CPI)
        self.assertEqual(list(rows), ANALYTICAL)
        self.assertEqual(len(rows), 82)

    def test_WB_DEBT_003_period_ends(self):
        rows = annual_debt(OMB, CPI)
        for label, row in rows.items():
            expected = '1976-09-30' if label == 'TQ' else (
                f'{label}-06-30' if int(label) <= 1976 else f'{label}-09-30')
            self.assertEqual(row.period_end, expected)
        self.assertEqual(rows['TQ'].source.gross_millions, 643561)

    def test_WB_DEBT_004_cpi_alignment(self):
        rows = annual_debt(OMB, CPI)
        for row in rows.values():
            self.assertEqual(row.cpi, CPI_VALUES[row.period_end[:7]+'-01'])
        self.assertEqual(rows['1945'].cpi, F('18.1'))
        self.assertEqual(rows['2025'].cpi, F('324.8'))

    def test_WB_DEBT_005_real_debt(self):
        rows = annual_debt(OMB, CPI)
        for row in rows.values():
            self.assertEqual(row.real_gross_millions_1945, F(row.source.gross_millions)*F('18.1')/row.cpi)
            self.assertEqual(row.real_public_millions_1945, F(row.source.public_millions)*F('18.1')/row.cpi)

    def test_WB_DEBT_006_growth_intervals(self):
        rows = annual_debt(OMB, CPI)
        for label, row in rows.items():
            if label in ('1945', 'TQ', '1977'):
                self.assertIsNone(row.gross_growth_pct)
                self.assertIsNone(row.real_gross_growth_pct)
                self.assertEqual(row.months_since_previous_fy, {'1945':None, 'TQ':3, '1977':15}[label])
            else:
                prev = rows[str(int(label)-1)]
                self.assertEqual(row.months_since_previous_fy, 12)
                self.assertEqual(row.gross_growth_pct, 100*(F(row.source.gross_millions, prev.source.gross_millions)-1))
                self.assertEqual(row.real_gross_growth_pct, 100*(row.real_gross_millions_1945/prev.real_gross_millions_1945-1))

    def test_WB_DEBT_007_serialization(self):
        raw = debt_csv(OMB, CPI)
        self.assertIsInstance(raw, bytes)
        self.assertEqual(raw, debt_csv(OMB, CPI))
        self.assertNotIn(b'\r', raw)
        rows = list(csv.DictReader(io.StringIO(raw.decode('ascii'))))
        self.assertEqual([r['period'] for r in rows], ANALYTICAL)
        self.assertEqual(rows[-1]['period_end'], '2025-09-30')
        self.assertEqual(F(rows[-1]['gross_millions']), 37374964)
        self.assertEqual(F(rows[-1]['gross_gdp_pct']), F('123.3'))
        self.assertEqual(rows[ANALYTICAL.index('TQ')]['gross_growth_pct'], '')

    def test_WB_DEBT_008_manifest_and_regeneration(self):
        from scripts.transform_debt import regenerate, check
        path, derived = regenerate(ROOT)
        self.assertEqual(path.read_bytes(), derived)
        self.assertEqual(derived, debt_csv(OMB, CPI))
        check(ROOT)

    def test_WB_DEBT_009_corruption_rejected(self):
        import json
        import shutil
        import tempfile
        from scripts.transform_debt import check
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / 'data', root / 'data')
            for name in ('raw/ds08-omb-table-7.1.xlsx',
                         'raw/ds01-cpi-u-monthly.csv',
                         'derived/ds01-cpi-u-annual.csv',
                         'derived/ds08-debt-annual.csv'):
                path = root / 'data' / name
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    check(root)
                path.write_bytes(original)
            path = root / 'data/MANIFEST.json'
            manifest = json.loads(path.read_text())
            manifest['DS08']['derived_sha256'] = '0' * 64
            path.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                check(root)
