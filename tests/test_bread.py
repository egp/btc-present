"""DS03 frozen source integrity and exact bread-price transformation contract."""
import unittest
from fractions import Fraction as F
from pathlib import Path

from scripts.transform_cpi import verify_sha256
from scripts.transform_bread import AnnualBread, annual_prices, parse_historical, parse_monthly

RAW = Path(__file__).resolve().parents[1] / 'data/raw'
SOURCES = {
    'ds03-bread-historical-annual.csv': '5b19fa5ce25f62ed51b863de191632adbaf68e4de8601166a9e7bea0c163ba42',
    'ds03-bread-monthly.csv': '191b03b289ffb62b811742b3d69b014f28a78085dc155273f641bc989ad8b5ef',
}


class BreadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.historical, cls.monthly = [(RAW / name).read_bytes() for name in SOURCES]

    def test_BB_BREAD_001_source_digests(self):
        for raw, expected in zip((self.historical, self.monthly), SOURCES.values()):
            self.assertIsNone(verify_sha256(raw, expected))
            with self.assertRaises(ValueError):
                verify_sha256(raw + b'\n', expected)

    def test_BB_BREAD_002_historical_valid(self):
        rows = parse_historical(self.historical)
        self.assertEqual(list(rows), list(range(1947, 1978)))
        self.assertEqual(rows[1947], ('CENSUS_1975_E188', F('0.125')))
        self.assertEqual(rows[1970], ('CENSUS_1975_E188', F('0.243')))
        self.assertEqual(rows[1971], ('CENSUS_1978_801', F('0.250')))
        self.assertEqual(rows[1977], ('CENSUS_1978_801', F('0.355')))

    def test_BB_BREAD_003_historical_coverage(self):
        rows = self.historical.splitlines(keepends=True)
        for raw in (b''.join(rows[:2] + rows[3:]),
                    b''.join(rows[:2] + rows[1:]),
                    b''.join(rows[:1] + rows[2:3] + rows[1:2] + rows[3:])):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_historical(raw)

    def test_BB_BREAD_004_historical_wrong_source(self):
        for source in (b'CENSUS_1978_801', b'UNKNOWN', b''):
            raw = self.historical.replace(b'CENSUS_1975_E188', source, 1)
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse_historical(raw)

    def test_BB_BREAD_005_historical_invalid_price(self):
        for value in (b'0', b'-1', b'', b'NaN', b'Infinity', b'1/2', b'bad'):
            raw = self.historical.replace(b'1947,12.5,', b'1947,' + value + b',', 1)
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_historical(raw)

    def test_BB_BREAD_006_monthly_valid(self):
        rows = parse_monthly(self.monthly)
        self.assertEqual(len(rows), 552)
        self.assertEqual(next(iter(rows)), '1980-01-01')
        self.assertEqual(list(rows)[-1], '2025-12-01')
        self.assertEqual(rows['1980-01-01'], F('0.501'))
        self.assertEqual(rows['2025-12-01'], F('1.833'))
        self.assertEqual([d for d, v in rows.items() if v is None], ['2025-10-01'])

    def test_BB_BREAD_007_monthly_coverage(self):
        rows = self.monthly.splitlines(keepends=True)
        for raw in (b''.join(rows[:2] + rows[3:]),
                    b''.join(rows[:2] + rows[1:]),
                    b''.join(rows[:1] + rows[2:3] + rows[1:2] + rows[3:])):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_monthly(raw)

    def test_BB_BREAD_008_monthly_invalid_price(self):
        for value in (b'0', b'-1', b'', b'NaN', b'Infinity', b'1/2', b'bad'):
            raw = self.monthly.replace(b'1980-01-01,0.501', b'1980-01-01,' + value, 1)
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_monthly(raw)

    def test_BB_BREAD_009_known_missing_month_must_stay_missing(self):
        with self.assertRaises(ValueError):
            parse_monthly(self.monthly.replace(b'2025-10-01,', b'2025-10-01,1.900', 1))

    def test_BB_BREAD_010_headers_and_row_shape(self):
        for raw in (self.historical.replace(b'price_cents_per_pound', b'price_usd_per_pound', 1),
                    self.historical.replace(b'1947,12.5,', b'1947,12.5,extra,', 1)):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_historical(raw)
        for raw in (self.monthly.replace(b'APU0000702111', b'CPIAUCNS', 1),
                    self.monthly.replace(b'1980-01-01,0.501', b'1980-01-01,0.501,extra', 1)):
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                parse_monthly(raw)

    def test_WB_BREAD_001_annual_coverage_and_gaps(self):
        rows = annual_prices(self.historical, self.monthly)
        self.assertEqual(list(rows), list(range(1947, 2026)))
        self.assertEqual([y for y, row in rows.items() if row.price_usd_per_pound is None], [1978, 1979])
        for year in (1978, 1979):
            self.assertEqual(rows[year], AnnualBread(None, 0, None, None, None))
        self.assertEqual(sum(row.price_usd_per_pound is not None for row in rows.values()), 77)
        self.assertEqual(rows[1977].observations, 1)
        self.assertEqual(rows[1980].observations, 12)
        self.assertEqual(rows[2025].observations, 11)
        self.assertEqual(rows[1970].source, 'CENSUS_1975_E188')
        self.assertEqual(rows[1971].source, 'CENSUS_1978_801')
        self.assertEqual(rows[1980].source, 'APU0000702111')

    def test_WB_BREAD_002_exact_annual_averages(self):
        rows = annual_prices(self.historical, self.monthly)
        for year, expected in {1980: F(407, 800), 1990: F(1667, 2400),
                               2000: F(5581, 6000), 2010: F(103, 75),
                               2020: F(871, 600), 2024: F(4729, 2400),
                               2025: F(4113, 2200)}.items():
            with self.subTest(year=year):
                self.assertEqual(rows[year].price_usd_per_pound, expected)

    def test_WB_BREAD_003_purchasing_power_and_index(self):
        rows = annual_prices(self.historical, self.monthly)
        self.assertEqual(rows[1947], AnnualBread('CENSUS_1975_E188', 1, F(1, 8), F(8), F(100)))
        self.assertEqual(rows[1980].pounds_per_usd, F(800, 407))
        self.assertEqual(rows[2025].pounds_per_usd, F(2200, 4113))
        self.assertEqual(rows[2025].purchasing_power_index, F(27500, 4113))
        for row in rows.values():
            if row.price_usd_per_pound is not None:
                self.assertEqual(row.price_usd_per_pound * row.pounds_per_usd, F(1))
                self.assertEqual(row.purchasing_power_index, row.pounds_per_usd * F(100, 8))


    def test_WB_BREAD_004_manifest_and_regeneration(self):
        import json
        from scripts.transform_bread import regenerate
        root = RAW.parents[1]
        manifest = json.loads((root / 'data/MANIFEST.json').read_text())['DS03']
        self.assertEqual(manifest['missing_years'], [1978, 1979])
        self.assertEqual(manifest['annual_rows'], 79)
        self.assertEqual(manifest['annual_observations'], 77)
        for source in manifest['sources'].values():
            self.assertEqual(source['raw_sha256'], SOURCES[Path(source['raw_path']).name])
        path, derived = regenerate(root)
        self.assertEqual(path.read_bytes(), derived)
        self.assertEqual(len(derived.splitlines()), 80)
        self.assertIn(b'1978,,0,,,\n', derived)
        self.assertIn(b'1979,,0,,,\n', derived)

    def test_WB_BREAD_005_reject_corrupted_source(self):
        import shutil
        import tempfile
        from scripts.transform_bread import regenerate
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(RAW.parent, root / 'data')
            source = root / 'data/raw/ds03-bread-monthly.csv'
            source.write_bytes(source.read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                regenerate(root)


if __name__ == '__main__':
    unittest.main()
