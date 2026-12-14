"""DS04 source integrity and exact gold-price transformation contract."""
import hashlib
import unittest
from fractions import Fraction as F
from pathlib import Path

from scripts.transform_gold import annual_gold, parse_gold

RAW = (Path(__file__).resolve().parents[1] / 'data/raw/ds04-gold-annual-source.csv').read_bytes()


class GoldTests(unittest.TestCase):
    def test_BB_GOLD_001_source_integrity(self):
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), '4e788be834b32bac4452a112ab1d0deba9a62312aad5650c48ca91e73db9f4be')

    def test_BB_GOLD_002_coverage(self):
        self.assertEqual(list(parse_gold(RAW)), list(range(1975, 2025)))

    def test_BB_GOLD_003_missing_year(self):
        with self.assertRaises(ValueError):
            parse_gold(b'\n'.join(RAW.splitlines()[:-1]) + b'\n')

    def test_BB_GOLD_004_duplicate_year(self):
        with self.assertRaises(ValueError):
            parse_gold(RAW + RAW.splitlines()[-1] + b'\n')

    def test_BB_GOLD_005_invalid_price(self):
        for value in (b'0', b'-1', b'NaN', b''):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_gold(RAW.replace(b'1975,5190000,', b'1975,' + value + b',', 1))

    def test_BB_GOLD_006_invalid_units(self):
        with self.assertRaises(ValueError):
            parse_gold(RAW.replace(b'1975,5190000,USD/metric_ton', b'1975,5190000,USD/troy_ounce'))

    def test_BB_GOLD_007_invalid_source(self):
        with self.assertRaises(ValueError):
            parse_gold(RAW.replace(b'2024,2388,USD/troy_ounce,USGS_MCS2026', b'2024,2388,USD/troy_ounce,USGS_DS140'))

    def test_BB_GOLD_008_invalid_header(self):
        with self.assertRaises(ValueError):
            parse_gold(RAW.replace(b'year,value,unit,source', b'year,price,unit,source', 1))

    def test_WB_GOLD_001_exact_conversion(self):
        rows = parse_gold(RAW)
        self.assertEqual(rows[1975], ('USGS_DS140', F(5190000) * F('31.1034768') / 1000000))
        self.assertEqual(rows[2024], ('USGS_MCS2026', F(2388)))

    def test_WB_GOLD_002_overlap(self):
        rows = parse_gold(RAW)
        for year, reference in ((2021, 1801), (2022, 1802)):
            self.assertLess(abs(rows[year][1] / reference - 1), F(1, 1000))

    def test_WB_GOLD_003_bread_join_and_gaps(self):
        rows = annual_gold(RAW, {1975: F('0.36'), 1978: None, 1979: None, 2024: F(2)})
        self.assertEqual(len(rows), 50)
        self.assertEqual(rows[1975].purchasing_power_index, F(100))
        self.assertEqual(rows[2024].pounds_per_troy_ounce, F(1194))
        self.assertEqual(rows[2024].purchasing_power_index, 100 * F(1194) / rows[1975].pounds_per_troy_ounce)
        for year in (1978, 1979):
            self.assertGreater(rows[year].usd_per_troy_ounce, 0)
            self.assertIsNone(rows[year].pounds_per_troy_ounce)
            self.assertIsNone(rows[year].purchasing_power_index)

    def test_BB_GOLD_009_invalid_bread(self):
        for bread in ({}, {1975: None}, {1975: F(0)}, {1975: F(1), 2024: F(-1)}):
            with self.subTest(bread=bread), self.assertRaises(ValueError):
                annual_gold(RAW, bread)

    def test_WB_GOLD_004_manifest_and_regeneration(self):
        import json
        from scripts.transform_gold import regenerate
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / 'data/MANIFEST.json').read_text())['DS04']
        self.assertEqual(manifest['raw_sha256'], hashlib.sha256(RAW).hexdigest())
        self.assertEqual(manifest['missing_bread_years'], [1978, 1979])
        path, data = regenerate(root)
        self.assertEqual(path.read_bytes(), data)
        self.assertEqual(len(data.splitlines()), 51)
        for year in (b'1978,', b'1979,'):
            row = next(row for row in data.splitlines() if row.startswith(year))
            self.assertTrue(row.endswith(b',,'))

    def test_WB_GOLD_005_reject_corrupted_inputs(self):
        import shutil
        import tempfile
        from scripts.transform_gold import regenerate
        source_root = Path(__file__).resolve().parents[1]
        for name in ('raw/ds04-gold-annual-source.csv', 'derived/ds03-bread-annual.csv'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                shutil.copytree(source_root / 'data', root / 'data')
                path = root / 'data' / name
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    regenerate(root)
