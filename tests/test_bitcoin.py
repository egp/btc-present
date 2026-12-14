"""DS05 source and exact transformation acceptance tests."""
import hashlib
import unittest
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

from scripts.transform_bitcoin import annual_bitcoin, compare_assets, parse_bitcoin

ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / 'data/raw/ds05-bitcoin-daily.csv').read_bytes()
FIRST = b'btc,2010-07-18T00:00:00.000000000Z,0.08584'
P2010 = F(47045585175920517, 334000000000000000)
P2011 = F(205908457255377001, 36500000000000000)
P2024 = F(241458700129687301, 3660000000000)
P2025 = F(370979621755392217, 3650000000000)
BREAD = {y: F(2) for y in range(2010, 2026)}
GOLD = {y: F(1000) for y in range(2010, 2026)}


class BitcoinTests(unittest.TestCase):
    def test_BB_BTC_001_source_integrity(self):
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), '495793ebb4f4182ed15f89ead31d3c2170fe3ebee2900edfd38b2cb16c532a89')

    def test_BB_BTC_002_daily_coverage(self):
        rows = parse_bitcoin(RAW)
        self.assertEqual(list(rows), [date(2010, 7, 18) + timedelta(days=i) for i in range(5646)])
        self.assertEqual(rows[date(2010, 7, 18)], F('0.08584'))
        self.assertEqual(rows[date(2025, 12, 31)], F('87516.9780376972'))

    def test_BB_BTC_003_duplicate_or_disordered(self):
        lines = RAW.splitlines(keepends=True)
        for replacement in (lines[1:2] * 2, [lines[2], lines[1]]):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                parse_bitcoin(b''.join(lines[:1] + replacement + lines[3:]))

    def test_BB_BTC_004_missing_dates(self):
        lines = RAW.splitlines(keepends=True)
        with self.assertRaises(ValueError):
            parse_bitcoin(b''.join(lines[:2] + lines[3:]))

    def test_BB_BTC_005_invalid_prices(self):
        for p in (b'0', b'-1', b'NaN', b'Inf', b'', b'1/2'):
            with self.subTest(price=p), self.assertRaises(ValueError):
                parse_bitcoin(RAW.replace(FIRST, FIRST.rsplit(b',', 1)[0] + b',' + p, 1))

    def test_BB_BTC_006_asset(self):
        with self.assertRaises(ValueError):
            parse_bitcoin(RAW.replace(b'btc,', b'eth,', 1))

    def test_BB_BTC_007_timestamp(self):
        for t in (b'2010-07-18T01:00:00.000000000Z', b'2010-07-18T00:00:00.000000000', b'2010-02-30T00:00:00.000000000Z'):
            with self.subTest(timestamp=t), self.assertRaises(ValueError):
                parse_bitcoin(RAW.replace(b'2010-07-18T00:00:00.000000000Z', t, 1))

    def test_BB_BTC_008_csv_structure(self):
        for raw in (RAW.replace(b'asset,time,PriceUSD', b'asset,time,price', 1), RAW.replace(FIRST, FIRST + b',extra', 1)):
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                parse_bitcoin(raw)

    def test_WB_BTC_001_exact_annual_means(self):
        rows = annual_bitcoin(RAW, BREAD)
        self.assertEqual(list(rows), list(range(2010, 2026)))
        for year, expected in ((2010, P2010), (2011, P2011), (2024, P2024), (2025, P2025)):
            self.assertEqual(rows[year].usd_per_btc, expected)

    def test_WB_BTC_002_partial_year(self):
        rows = annual_bitcoin(RAW, BREAD)
        self.assertEqual((rows[2010].observations, rows[2010].complete), (167, False))
        self.assertIsNone(rows[2010].pounds_per_btc)
        self.assertEqual((rows[2024].observations, rows[2024].complete), (366, True))
        self.assertTrue(all(rows[y].complete for y in range(2011, 2026)))

    def test_WB_BTC_003_sats(self):
        rows = annual_bitcoin(RAW, BREAD)
        for row in rows.values():
            self.assertEqual(row.sats_per_usd * row.usd_per_btc, F(100000000))

    def test_WB_BTC_004_bread(self):
        bread = dict(BREAD)
        bread[2024] = None
        rows = annual_bitcoin(RAW, bread)
        self.assertEqual(rows[2011].pounds_per_btc, P2011 / 2)
        self.assertIsNone(rows[2024].pounds_per_btc)
        self.assertEqual(rows[2025].pounds_per_btc, P2025 / 2)
        with self.assertRaises(ValueError):
            annual_bitcoin(RAW, {2011: F(0)})

    def test_WB_BTC_005_comparison(self):
        bread, gold = dict(BREAD), dict(GOLD)
        bread[2024], gold[2024] = F(4), F(3000)
        rows = compare_assets(RAW, bread, gold)
        self.assertEqual(tuple(rows[2011]), (F(100), F(100), F(100)))
        self.assertEqual(tuple(rows[2024]), (F(50), F(150), 50 * P2024 / P2011))

    def test_WB_BTC_006_boundaries(self):
        self.assertEqual(list(compare_assets(RAW, BREAD, GOLD)), list(range(2011, 2025)))
        for bread, gold in (({}, GOLD), (BREAD, {}), ({**BREAD, 2017: None}, GOLD), (BREAD, {**GOLD, 2017: F(0)})):
            with self.subTest(bread=len(bread), gold=len(gold)), self.assertRaises(ValueError):
                compare_assets(RAW, bread, gold)

    def test_WB_BTC_007_regeneration(self):
        from scripts.transform_bitcoin import regenerate
        outputs = regenerate(ROOT)
        self.assertEqual(len(outputs), 2)
        for path, content in outputs:
            self.assertEqual(path.read_bytes(), content)

    def test_WB_BTC_008_corrupted_input(self):
        import shutil
        import tempfile
        from scripts.transform_bitcoin import regenerate
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'data', root / 'data')
            for name in ('ds05-bitcoin-daily.csv', 'ds03-bread-monthly.csv', 'ds04-gold-annual-source.csv'):
                path = root / 'data/raw' / name
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                with self.subTest(name=name), self.assertRaises(ValueError):
                    regenerate(root)
                path.write_bytes(original)
