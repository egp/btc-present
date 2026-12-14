"""DS07 RED: frozen monetary aggregates and CPI-aligned transformations."""
import csv
import hashlib
import io
import unittest
from fractions import Fraction as F
from pathlib import Path

from scripts.transform_money import AnnualMoney, annual_money, money_csv, parse_money

ROOT = Path(__file__).resolve().parents[1]
M1 = (ROOT / 'data/raw/ds07-M1SL-monthly.csv').read_bytes()
M2 = (ROOT / 'data/raw/ds07-M2SL-monthly.csv').read_bytes()
CPI = (ROOT / 'data/raw/ds01-cpi-u-monthly.csv').read_bytes()


class MoneyTests(unittest.TestCase):
    def test_BB_MONEY_001_source_integrity(self):
        for raw, digest in (
            (M1, 'efb117c0488e18544ebb5a21366e422cd54f08dd202256b4fd988bedf4a5cbf4'),
            (M2, '9641409e77abac1ca46120702fc733f9fa02705d33e10d1b80be0e4aeda7cd4f'),
            (CPI, '85a3e0abd62a9506d2249b327ca8c05ad2456830115b964a44c720aabb8fe4df'),
        ):
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)

    def test_BB_MONEY_002_coverage(self):
        dates = [f'{y}-{m:02d}-01' for y in range(1959, 2026) for m in range(1, 13)]
        for raw, series, first, last in ((M1, 'M1SL', '138.9', '19072.5'),
                                         (M2, 'M2SL', '286.6', '22328.8')):
            rows = parse_money(raw, series)
            self.assertEqual(list(rows), dates)
            self.assertEqual((rows[dates[0]], rows[dates[-1]]), (F(first), F(last)))
            self.assertTrue(all(isinstance(v, F) and v > 0 for v in rows.values()))

    def test_BB_MONEY_003_schema(self):
        for raw, series in ((M1, 'M2SL'), (M2, 'M3SL'),
                            (M1.replace(b'1959-01-01,138.9', b'1959-01-01,138.9,extra', 1), 'M1SL')):
            with self.assertRaises(ValueError):
                parse_money(raw, series)

    def test_BB_MONEY_004_missing_month(self):
        lines = M1.splitlines(keepends=True)
        with self.assertRaises(ValueError):
            parse_money(b''.join(lines[:2] + lines[3:]), 'M1SL')

    def test_BB_MONEY_005_order_and_duplicates(self):
        lines = M2.splitlines(keepends=True)
        for replacement in ([lines[2], lines[1]], [lines[1], lines[1]]):
            with self.assertRaises(ValueError):
                parse_money(b''.join(lines[:1] + replacement + lines[3:]), 'M2SL')

    def test_BB_MONEY_006_invalid_values(self):
        for value in (b'', b'0', b'-1', b'NaN', b'Inf', b'1/2'):
            with self.assertRaises(ValueError):
                parse_money(M1.replace(b'1959-01-01,138.9', b'1959-01-01,' + value, 1), 'M1SL')

    def test_BB_MONEY_007_cross_series_invariant(self):
        with self.assertRaises(ValueError):
            annual_money(M1.replace(b'1959-01-01,138.9', b'1959-01-01,300', 1), M2, CPI)

    def test_BB_MONEY_008_invalid_cpi(self):
        for raw in (CPI.replace(b'2025-10-01,\n', b'2025-10-01,320\n', 1),
                    CPI.replace(b'2025-01-01,317.671', b'2025-01-01,0', 1)):
            self.assertNotEqual(raw, CPI)
            with self.assertRaises(ValueError):
                annual_money(M1, M2, raw)

    def test_WB_MONEY_001_exact_annual_means(self):
        rows = annual_money(M1, M2, CPI)
        self.assertEqual(list(rows), list(range(1959, 2026)))
        self.assertEqual(rows[1959].m1_billions, F(1685, 12))
        for y, m2 in ((1959, F('293.3')), (2020, F('17696.625')), (2025, F('21936.55'))):
            self.assertEqual(rows[y].m2_billions, m2)
            self.assertEqual(rows[y].m2_index, 100 * m2 / F('293.3'))

    def test_WB_MONEY_002_m1_definition_segments(self):
        rows = annual_money(M1, M2, CPI)
        for y in range(1959, 2026):
            r = rows[y]
            self.assertEqual(r.m1_definition, 'old' if y < 2020 else 'transition' if y == 2020 else 'new')
            if y == 2020:
                self.assertEqual((r.m1_billions, r.m1_index, r.m1_growth_pct), (None, None, None))
            else:
                base = F(1685, 12) if y < 2020 else F(2326703, 120)
                self.assertEqual(r.m1_index, 100 * r.m1_billions / base)
                if y in (1959, 2021):
                    self.assertIsNone(r.m1_growth_pct)
                else:
                    self.assertEqual(r.m1_growth_pct, 100 * (r.m1_billions / rows[y-1].m1_billions - 1))
        self.assertEqual(rows[2019].m1_billions, F(58088, 15))
        self.assertEqual(rows[2021].m1_billions, F(2326703, 120))

    def test_WB_MONEY_003_nominal_growth(self):
        rows = annual_money(M1, M2, CPI)
        self.assertIsNone(rows[1959].m2_growth_pct)
        self.assertTrue(rows[2023].m2_growth_pct < 0)
        for y in range(1960, 2026):
            self.assertEqual(rows[y].m2_growth_pct, 100 * (rows[y].m2_billions / rows[y-1].m2_billions - 1))

    def test_WB_MONEY_004_matched_months(self):
        rows = annual_money(M1, M2, CPI)
        for y in range(1959, 2025):
            self.assertEqual(rows[y].matched_months, 12)
            self.assertEqual(rows[y].matched_m2_billions, rows[y].m2_billions)
        r = rows[2025]
        self.assertEqual((r.matched_months, r.matched_m2_billions, r.cpi), (11, F('21910.5'), F('321.943')))
        self.assertNotEqual(r.matched_m2_billions, r.m2_billions)
        # Compare 2025 to the identical set of months in 2024, excluding October.
        self.assertEqual(r.matched_m2_growth_pct, 100 * (F('21910.5') / F(2319953, 110) - 1))
        self.assertEqual(r.cpi_growth_pct, 100 * (F('321.943') / F(1724301, 5500) - 1))

    def test_WB_MONEY_005_normalization(self):
        rows = annual_money(M1, M2, CPI)
        for r in rows.values():
            self.assertEqual(r.cpi_index, 100 * r.cpi / F('29.15'))
            self.assertEqual(r.matched_m2_index, 100 * r.matched_m2_billions / F('293.3'))
            self.assertEqual(r.real_m2_billions_1959, r.matched_m2_billions * F('29.15') / r.cpi)
            self.assertEqual(r.real_m2_index, 100 * r.matched_m2_index / r.cpi_index)
        self.assertEqual(rows[1959].real_m2_index, F(100))
        self.assertIsNone(rows[1959].matched_m2_growth_pct)
        self.assertIsNone(rows[1959].cpi_growth_pct)

    def test_WB_MONEY_006_serialization(self):
        raw = money_csv(M1, M2, CPI)
        self.assertEqual(raw, money_csv(M1, M2, CPI))
        self.assertNotIn(b'\r', raw)
        rows = list(csv.DictReader(io.StringIO(raw.decode('ascii'))))
        self.assertEqual(len(rows), 67)
        self.assertEqual(list(rows[0]), ['year', *AnnualMoney._fields])
        self.assertEqual(rows[0]['m2_billions'], '2933/10')
        self.assertEqual(rows[61]['year'], '2020')
        self.assertEqual(rows[61]['m1_billions'], '')
        self.assertEqual(rows[-1]['matched_months'], '11')


    def test_WB_MONEY_007_manifest_and_regeneration(self):
        from scripts.transform_money import regenerate, check
        path, derived = regenerate(ROOT)
        self.assertEqual(path.read_bytes(), derived)
        self.assertEqual(derived, money_csv(M1, M2, CPI))
        check(ROOT)

    def test_WB_MONEY_008_corruption_rejected(self):
        import json
        import shutil
        import tempfile
        from scripts.transform_money import check
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / 'data', root / 'data')
            for name in ('raw/ds07-M1SL-monthly.csv', 'raw/ds07-M2SL-monthly.csv',
                         'raw/ds01-cpi-u-monthly.csv', 'derived/ds01-cpi-u-annual.csv',
                         'derived/ds07-money-annual.csv'):
                path = root / 'data' / name
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    check(root)
                path.write_bytes(original)
            path = root / 'data/MANIFEST.json'
            manifest = json.loads(path.read_text())
            manifest['DS07']['derived_sha256'] = '0' * 64
            path.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                check(root)
