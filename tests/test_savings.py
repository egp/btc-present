"""DS02 frozen source and exact transformation contract."""
import unittest
import json
import tempfile
import shutil
from fractions import Fraction as F
from pathlib import Path

from scripts.transform_cpi import annual_averages, parse_monthly, verify_sha256
from scripts.transform_savings import (
    AnnualRate, annual_rates, compare_with_cpi, parse_fdic, parse_hunt, regenerate,
)

RAW = Path(__file__).resolve().parents[1] / 'data/raw'
SOURCES = {
    'hunt-commercial-banks-annual': '71d8960ea6562dea7655461c391c06afa50df5bbb012a48742aca0148bdb46a9',
    'fdic-weekly': '2200808dbf56e08576126a87572dd39541f224a72b3c8126bb0853f46c58d80e',
    'fdic-monthly': '7ef62b5e9993ef62e1c23a482080f94b171fa194c5e195a1391dbfe4bc7f2ddb',
}


class SavingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hunt, cls.weekly, cls.monthly = [
            (RAW / f'ds02-{name}.csv').read_bytes() for name in SOURCES
        ]
        cls.cpi = annual_averages(parse_monthly((RAW / 'ds01-cpi-u-monthly.csv').read_bytes()))

    def rates(self):
        return annual_rates(self.hunt, self.weekly, self.monthly)

    def test_BB_SAV_001_source_digests(self):
        for raw, expected in zip((self.hunt, self.weekly, self.monthly), SOURCES.values()):
            self.assertIsNone(verify_sha256(raw, expected))
            with self.assertRaises(ValueError):
                verify_sha256(raw + b'\n', expected)

    def test_BB_SAV_002_hunt_valid(self):
        rates = parse_hunt(self.hunt)
        self.assertEqual(list(rates), list(range(1945, 1971)))
        self.assertEqual(rates[1948], F('0.90'))
        self.assertEqual(rates[1970], F('4.95'))

    def test_BB_SAV_003_hunt_wrong_printed_year(self):
        with self.assertRaises(ValueError):
            parse_hunt(self.hunt.replace(b'1945,1948,0.90', b'1948,1948,0.90'))

    def test_BB_SAV_004_hunt_missing_or_duplicate(self):
        rows = self.hunt.splitlines(keepends=True)
        for raw in (b''.join(rows[:2] + rows[3:]), b''.join(rows[:2] + rows[1:])):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_hunt(raw)

    def test_BB_SAV_005_weekly_valid(self):
        rates = parse_fdic(self.weekly, 'SAVNRNJ')
        self.assertEqual(len(rates), 620)
        self.assertEqual(next(iter(rates)), '2009-05-18')
        self.assertEqual(list(rates)[-1], '2021-03-29')
        self.assertIn('2018-12-26', rates)
        self.assertNotIn('2018-12-24', rates)

    def test_BB_SAV_006_monthly_valid(self):
        rates = parse_fdic(self.monthly, 'SNDR')
        self.assertEqual(len(rates), 57)
        self.assertEqual(list(rates)[-1], '2025-12-01')
        self.assertEqual(rates['2021-04-01'], F('0.06095254537138570'))
        self.assertEqual(rates['2025-12-01'], F('0.39000000000000001'))

    def test_BB_SAV_007_weekly_wrong_week(self):
        with self.assertRaises(ValueError):
            parse_fdic(self.weekly.replace(b'2009-05-25', b'2009-05-19'), 'SAVNRNJ')

    def test_BB_SAV_008_monthly_missing_or_duplicate(self):
        rows = self.monthly.splitlines(keepends=True)
        for raw in (b''.join(rows[:2] + rows[3:]), b''.join(rows[:2] + rows[1:])):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_fdic(raw, 'SNDR')

    def test_BB_SAV_009_invalid_value(self):
        for value in (b'', b'-0.1', b'NaN', b'Infinity', b'1/2', b'bad'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_fdic(self.weekly.replace(b'2009-05-18,0.22', b'2009-05-18,' + value, 1), 'SAVNRNJ')

    def test_BB_SAV_010_wrong_header_or_malformed(self):
        for raw in (self.weekly.replace(b'SAVNRNJ', b'SNDR', 1),
                    self.weekly.replace(b'2009-05-18,0.22', b'2009-05-18,0.22,extra', 1)):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_fdic(raw, 'SAVNRNJ')

    def test_WB_SAV_001_annual_coverage_and_break(self):
        rates = self.rates()
        self.assertEqual(list(rates), [*range(1950, 1971), *range(2010, 2021), *range(2022, 2026)])
        self.assertEqual(rates[1950], AnnualRate('HUNT', 1, F('0.94')))
        self.assertTrue(all(year not in rates for year in range(1945, 1950)))
        self.assertEqual(rates[2010], AnnualRate('SAVNRNJ', 52, F('0.1925')))
        self.assertEqual(rates[2018], AnnualRate('SAVNRNJ', 53, F(409, 5300)))
        self.assertEqual(rates[2022], AnnualRate('SNDR', 12, F(77, 600)))
        self.assertEqual(rates[2025], AnnualRate('SNDR', 12, F(239999999999999999, 600000000000000000)))

    def test_WB_SAV_002_inflation_and_real_return(self):
        result = compare_with_cpi({2000: AnnualRate('X', 1, F(5))}, {1999: F(100), 2000: F(110)})[2000]
        self.assertEqual(result.inflation_percent, F(10))
        self.assertEqual(result.real_return_percent, F(-50, 11))
        self.assertEqual(result.nominal_balance, F(105))
        self.assertEqual(result.real_balance, F(1050, 11))
        self.assertEqual(result.cash_balance, F(1000, 11))

    def test_WB_SAV_003_baselines_and_gaps(self):
        rows = compare_with_cpi(self.rates(), self.cpi)
        self.assertEqual(len(rows), 36)
        first = rows[1950]
        factor = self.cpi[1950] / self.cpi[1949]
        self.assertEqual(first.inflation_percent, 100 * (factor - 1))
        self.assertEqual(first.real_return_percent, 100 * (F('1.0094') / factor - 1))
        self.assertEqual((first.baseline_year, first.nominal_balance, first.real_balance, first.cash_balance),
                         (1949, F('100.94'), F('100.94') / factor, F(100) / factor))
        self.assertEqual(rows[1951].nominal_balance, F('100.94') * F('1.0103'))
        self.assertEqual(rows[1970].baseline_year, 1949)
        self.assertTrue(all(year not in rows for year in range(1945, 1950)))
        self.assertEqual(rows[2010].baseline_year, 2009)
        self.assertEqual(rows[2010].nominal_balance, F('100.1925'))
        self.assertEqual(rows[2020].baseline_year, 2009)
        self.assertEqual(rows[2022].baseline_year, 2021)
        self.assertEqual(rows[2022].nominal_balance, F(100) + F(77, 600))
        self.assertEqual(rows[2025].baseline_year, 2021)
        self.assertNotIn(2021, rows)

    def test_WB_SAV_004_compound_and_reset_at_source_change(self):
        rates = {2000: AnnualRate('X', 1, F(5)), 2001: AnnualRate('X', 1, F(5)),
                 2002: AnnualRate('Y', 1, F(5))}
        rows = compare_with_cpi(rates, {1999: F(100), 2000: F(110), 2001: F(121), 2002: F(121)})
        self.assertEqual(rows[2001].nominal_balance, F('110.25'))
        self.assertEqual(rows[2001].real_balance, F(11025, 121))
        self.assertEqual(rows[2002].baseline_year, 2001)
        self.assertEqual(rows[2002].nominal_balance, F(105))

    def test_BB_SAV_011_missing_or_nonpositive_cpi(self):
        rates = {2000: AnnualRate('X', 1, F(5))}
        for cpi in ({1999: F(100)}, {2000: F(100)}, {1999: F(0), 2000: F(100)}):
            with self.subTest(cpi=cpi), self.assertRaises(ValueError):
                compare_with_cpi(rates, cpi)


    def test_WB_SAV_005_retained_output(self):
        root = RAW.parents[1]
        path, derived = regenerate(root)
        self.assertEqual(path.read_bytes(), derived)
        self.assertEqual(len(derived.splitlines()), 37)
        manifest = json.loads((root / 'data/MANIFEST.json').read_text())
        self.assertEqual(set(manifest['DS02']['sources']), {'HUNT', 'SAVNRNJ', 'SNDR'})
        self.assertEqual(manifest['DS02']['annual_observations'], 36)
        self.assertEqual([s['baseline_year'] for s in manifest['DS02']['segments']],
                         [1949, 2009, 2021])
        self.assertFalse(any((root / 'data').rglob('*bankrate*')))

    def test_BB_SAV_012_corrupted_manifest_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(RAW.parent, root / 'data')
            path = root / 'data/raw/ds02-fdic-weekly.csv'
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                regenerate(root)


if __name__ == '__main__':
    unittest.main()
