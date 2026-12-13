"""DS01 frozen source and exact transformation contract."""
import unittest
import json
from fractions import Fraction as F
from pathlib import Path

from scripts.transform_cpi import (
    annual_averages, annual_csv, basket_cost, parse_monthly, purchasing_power, verify_sha256,
)

RAW = Path(__file__).resolve().parents[1] / 'data/raw/ds01-cpi-u-monthly.csv'
SHA256 = '85a3e0abd62a9506d2249b327ca8c05ad2456830115b964a44c720aabb8fe4df'


class CPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = RAW.read_bytes()

    def test_BB_CPI_001_valid_source(self):
        result = parse_monthly(self.raw)
        self.assertEqual(list(result), [f'{y}-{m:02d}-01' for y in range(1945, 2026)
                                        for m in range(1, 13)])
        self.assertEqual(result['1945-01-01'], F('17.800'))
        self.assertEqual(sum(v is not None for v in result.values()), 971)

    def test_BB_CPI_002_duplicate_period(self):
        lines = self.raw.splitlines(keepends=True)
        with self.assertRaises(ValueError):
            parse_monthly(b''.join(lines[:2] + lines[1:]))

    def test_BB_CPI_003_missing_period(self):
        lines = self.raw.splitlines(keepends=True)
        with self.assertRaises(ValueError):
            parse_monthly(b''.join(lines[:1] + lines[2:]))

    def test_BB_CPI_004_invalid_values(self):
        for value in (b'0', b'-1', b'NaN', b'Infinity', b'not-a-number', b''):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_monthly(self.raw.replace(b'1945-01-01,17.800',
                                               b'1945-01-01,' + value, 1))

    def test_BB_CPI_005_malformed_rows(self):
        for row in (b'1945-01-01,17.800,extra', b'1945-01-01', b'1945-01-02,17.800'):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_monthly(self.raw.replace(b'1945-01-01,17.800', row, 1))

    def test_BB_CPI_006_wrong_series(self):
        with self.assertRaises(ValueError):
            parse_monthly(self.raw.replace(b'CPIAUCNS', b'CPIAUCSL', 1))

    def test_BB_CPI_007_digest_match(self):
        self.assertIsNone(verify_sha256(self.raw, SHA256))

    def test_BB_CPI_008_digest_mismatch(self):
        with self.assertRaises(ValueError):
            verify_sha256(self.raw + b'\n', SHA256)

    def test_BB_CPI_009_order(self):
        lines = self.raw.splitlines(keepends=True)
        with self.assertRaises(ValueError):
            parse_monthly(b''.join([lines[0], lines[2], lines[1], *lines[3:]]))

    def test_WB_CPI_001_reference_averages(self):
        annual = annual_averages(parse_monthly(self.raw))
        self.assertEqual(list(annual), list(range(1945, 2026)))
        # Exact monthly means from independent inspection of the retained file.
        self.assertEqual(annual[1945], F(2159, 120))
        self.assertEqual(annual[1947], F('22.325'))
        self.assertEqual(annual[1970], F('38.825'))
        self.assertEqual(annual[2025], F('321.943'))
        # Published annual values for these years have one decimal place (1945,
        # 1947) and three decimal places (2025), respectively.
        self.assertEqual(round(annual[1945], 1), F('18.0'))
        self.assertEqual(round(annual[1947], 1), F('22.3'))
        self.assertEqual(round(annual[2025], 3), F('321.943'))

    def test_WB_CPI_002_purchasing_power(self):
        self.assertEqual(purchasing_power(F(40), F(20)), F(1, 2))
        self.assertEqual(purchasing_power(F(20), F(20)), F(1))
        self.assertEqual(purchasing_power(F(10), F(20)), F(2))

    def test_WB_CPI_003_basket_cost(self):
        self.assertEqual(basket_cost(F(40), F(20), F(100)), F(200))
        self.assertEqual(basket_cost(F(20), F(20), F(100)), F(100))

    def test_WB_CPI_004_reciprocal(self):
        cpi, baseline = F('321.943'), F(2159, 120)
        self.assertEqual(purchasing_power(cpi, baseline) *
                         basket_cost(cpi, baseline, F(100)), F(100))

    def test_WB_CPI_005_missing_october(self):
        monthly = parse_monthly(self.raw)
        self.assertEqual([d for d, v in monthly.items() if v is None], ['2025-10-01'])
        self.assertEqual(annual_averages(monthly)[2025], F('321.943'))
        with self.assertRaises(ValueError):
            parse_monthly(self.raw.replace(b'2025-10-01,', b'2025-10-01,323.000', 1))

    def test_BB_CPI_010_nonpositive_transform_inputs(self):
        for cpi, base in ((F(0), F(1)), (F(1), F(0)), (F(-1), F(1)), (F(1), F(-1))):
            with self.subTest(cpi=cpi, base=base), self.assertRaises(ValueError):
                purchasing_power(cpi, base)
            with self.subTest(cpi=cpi, base=base), self.assertRaises(ValueError):
                basket_cost(cpi, base, F(100))

    def test_BB_CPI_011_manifest_and_retained_output(self):
        root = RAW.parents[2]
        manifest = json.loads((root / 'data/MANIFEST.json').read_text())['DS01']
        self.assertEqual(root / manifest['raw_path'], RAW)
        self.assertEqual(manifest['raw_sha256'], SHA256)
        self.assertEqual(manifest['missing_periods'], ['2025-10-01'])
        verify_sha256(self.raw, manifest['raw_sha256'])
        derived = (root / manifest['derived_path']).read_bytes()
        verify_sha256(derived, manifest['derived_sha256'])
        self.assertEqual(derived, annual_csv(self.raw))

    def test_WB_CPI_006_derived_schema_and_endpoints(self):
        rows = annual_csv(self.raw).decode('ascii').splitlines()
        self.assertEqual(len(rows), 82)
        self.assertEqual(rows[0], 'year,months,cpi,usd_in_1945_dollars,basket_100_usd')
        self.assertEqual(rows[1], '1945,12,2159/120,1,100')
        self.assertEqual(rows[-1], '2025,11,321943/1000,53975/965829,3863316/2159')


if __name__ == '__main__':
    unittest.main()
