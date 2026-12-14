"""DS09 RED: validate source adapters and a scoped, unapproved ranking."""
import hashlib
import json
import unittest
import shutil
import tempfile
from datetime import date, datetime, timezone
from fractions import Fraction
from pathlib import Path

from scripts.refresh_holdings import (
    candidate_report, merge_holdings, parse_coinbucha, parse_godric,
    percent_of_max, top_ten, accept, check, presentation_outputs, refresh, verify_bundle, URLS,
)

ROOT = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 12, 14)
GODRIC = ROOT / 'data/raw/ds09-godric.json'
COINBUCHA = ROOT / 'data/raw/ds09-coinbucha-etf.json'


class HoldingsTests(unittest.TestCase):
    def setUp(self):
        self.g = GODRIC.read_bytes()
        self.c = COINBUCHA.read_bytes()

    def sources(self):
        return parse_godric(self.g, AS_OF), parse_coinbucha(self.c, AS_OF)

    def test_BB_HOLDINGS_001_source_integrity(self):
        self.assertEqual(hashlib.sha256(self.g).hexdigest(),
                         'ca0bec65403fc7e8d4add3459793ffbf1bcfdf4ab4eb005b1fd831c71a61bf15')
        self.assertEqual(hashlib.sha256(self.c).hexdigest(),
                         '1545ae82f99c6cbc5048391435804fba04c37604c4471a4d8ada880b2ded287d')

    def test_BB_HOLDINGS_002_godric_coverage(self):
        rows = parse_godric(self.g, AS_OF)
        self.assertEqual(len(rows), 29)
        self.assertEqual(len({r.key for r in rows}), 29)
        self.assertEqual({r.category for r in rows}, {'company', 'fund', 'gov'})
        self.assertNotIn('Tether', {r.name for r in rows})
        self.assertNotIn('Metaplanet', {r.name for r in rows})
        self.assertTrue(all(r.provider == 'Godric' and r.source_url.startswith('https://') for r in rows))

    def test_BB_HOLDINGS_003_coinbucha_coverage(self):
        rows = parse_coinbucha(self.c, AS_OF)
        self.assertEqual(len(rows), 11)
        self.assertEqual(len({r.key for r in rows}), 11)
        self.assertTrue(all(r.category == 'fund' and r.provider == 'CoinBucha' for r in rows))

    def test_BB_HOLDINGS_004_invalid_json(self):
        with self.assertRaises(ValueError):
            parse_godric(b'{', AS_OF)

    def test_BB_HOLDINGS_005_duplicate_godric_holder(self):
        d = json.loads(self.g)
        d['holders'].append(d['holders'][0])
        with self.assertRaises(ValueError):
            parse_godric(json.dumps(d).encode(), AS_OF)

    def test_BB_HOLDINGS_006_invalid_amount(self):
        d = json.loads(self.g)
        d['holders'][0]['btc'] = -1
        with self.assertRaises(ValueError):
            parse_godric(json.dumps(d).encode(), AS_OF)

    def test_BB_HOLDINGS_007_subsatoshi_amount(self):
        d = json.loads(self.c)
        d['funds']['GBTC'][0]['btc_held'] = 1.000000001
        with self.assertRaises(ValueError):
            parse_coinbucha(json.dumps(d).encode(), AS_OF)

    def test_BB_HOLDINGS_008_future_date(self):
        d = json.loads(self.c)
        d['funds']['GBTC'][0]['date'] = '2026-12-15'
        with self.assertRaises(ValueError):
            parse_coinbucha(json.dumps(d).encode(), AS_OF)

    def test_BB_HOLDINGS_009_duplicate_fund_date(self):
        d = json.loads(self.c)
        d['funds']['GBTC'].append(d['funds']['GBTC'][0])
        with self.assertRaises(ValueError):
            parse_coinbucha(json.dumps(d).encode(), AS_OF)

    def test_BB_HOLDINGS_010_schema_version(self):
        d = json.loads(self.g)
        d['schema_version'] = 999
        with self.assertRaises(ValueError):
            parse_godric(json.dumps(d).encode(), AS_OF)

    def test_WB_HOLDINGS_001_exact_amount_and_floor(self):
        rows = parse_godric(self.g, AS_OF)
        usa = next(r for r in rows if r.name == 'United States government')
        self.assertEqual(usa.satoshis, 16_401_367_304_950)
        self.assertTrue(usa.lower_bound)

    def test_WB_HOLDINGS_002_newest_fund_and_deduplication(self):
        rows = merge_holdings(*self.sources())
        self.assertEqual(len(rows), 38)
        ibit = next(r for r in rows if r.key == 'fund:IBIT')
        self.assertEqual(ibit.satoshis, 71_029_586_530_000)
        self.assertEqual(ibit.observed, date(2026, 12, 11))
        self.assertEqual(ibit.provider, 'CoinBucha')

    def test_WB_HOLDINGS_003_same_date_conflict(self):
        g, c = self.sources()
        ezbc = next(r for r in c if r.key == 'fund:EZBC')
        altered = ezbc._replace(satoshis=ezbc.satoshis + 1)
        with self.assertRaises(ValueError):
            merge_holdings(g, tuple(altered if r == ezbc else r for r in c))

    def test_WB_HOLDINGS_004_order_and_total(self):
        rows = top_ten(merge_holdings(*self.sources()))
        self.assertEqual(len(rows), 10)
        self.assertEqual([r.satoshis for r in rows], sorted((r.satoshis for r in rows), reverse=True))
        self.assertEqual(sum(r.satoshis for r in rows), 222_549_916_783_923)
        self.assertEqual(rows[0].name, 'Strategy')

    def test_WB_HOLDINGS_005_exact_percent(self):
        self.assertEqual(percent_of_max(85_300_000_000_000),
                         Fraction(100 * 85_300_000_000_000, 2_099_999_997_690_000))

    def test_WB_HOLDINGS_006_report_scope_and_age(self):
        raw = candidate_report(self.g, self.c, AS_OF)
        self.assertEqual(raw, candidate_report(self.g, self.c, AS_OF))
        d = json.loads(raw)
        self.assertEqual(d['status'], 'candidate')
        self.assertFalse(d['global_ranking'])
        self.assertEqual(d['as_of'], '2026-12-14')
        self.assertEqual(d['population_count'], 38)
        self.assertEqual(len(d['top_ten']), 10)
        self.assertEqual(d['source_sha256']['Godric'], hashlib.sha256(self.g).hexdigest())
        self.assertEqual(d['source_sha256']['CoinBucha'], hashlib.sha256(self.c).hexdigest())
        fbtc = next(r for r in d['top_ten'] if r['key'] == 'fund:FBTC')
        self.assertEqual(fbtc['age_days'], 75)
        self.assertTrue(fbtc['stale'])
        self.assertIn('Tether', d['coverage_limitations'])


    def fetch_fixture(self, url):
        return {URLS['Godric']: self.g, URLS['CoinBucha']: self.c}[url]

    def test_WB_HOLDINGS_007_frozen_regeneration(self):
        check(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ds = json.loads((ROOT / 'data/MANIFEST.json').read_text())['DS09']
            paths = ['data/MANIFEST.json'] + [e['path'] for group in ('sources', 'outputs')
                                              for e in ds[group].values()]
            for name in paths:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            check(root)
            (root / ds['outputs']['chart.csv']['path']).write_bytes(b'corrupted')
            with self.assertRaises(ValueError):
                check(root)

    def test_WB_HOLDINGS_008_refresh_accept_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)
            first = refresh(root, t, self.fetch_fixture)
            self.assertFalse((root / 'accepted.txt').exists())
            self.assertEqual(verify_bundle(root / first), first)
            accept(root, first)
            second = refresh(root, t.replace(hour=19), self.fetch_fixture)
            self.assertNotEqual(first, second)
            self.assertEqual((root / 'accepted.txt').read_text().strip(), first)
            accept(root, second)
            self.assertEqual((root / 'accepted.txt').read_text().strip(), second)
            self.assertEqual(verify_bundle(root / first), first)

    def test_WB_HOLDINGS_009_failed_refresh_preserves_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)
            ident = refresh(root, t, self.fetch_fixture)
            accept(root, ident)
            before = sorted(root.iterdir())
            def broken(url):
                if url == URLS['CoinBucha']:
                    raise OSError('Unavailable')
                return self.g
            with self.assertRaises(OSError):
                refresh(root, t, broken)
            self.assertEqual(sorted(root.iterdir()), before)
            self.assertEqual((root / 'accepted.txt').read_text().strip(), ident)
            with self.assertRaises(ValueError):
                refresh(root, t, lambda url: b'{}')
            self.assertEqual(sorted(root.iterdir()), before)

    def test_WB_HOLDINGS_010_corruption_rejects_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)
            first = refresh(root, t, self.fetch_fixture)
            accept(root, first)
            second = refresh(root, t.replace(hour=19), self.fetch_fixture)
            (root / second / 'speaker-notes.md').write_bytes(b'corrupted')
            with self.assertRaises(ValueError):
                accept(root, second)
            self.assertEqual((root / 'accepted.txt').read_text().strip(), first)

    def test_WB_HOLDINGS_011_disclosures_in_outputs(self):
        report = candidate_report(self.g, self.c, AS_OF)
        outputs = presentation_outputs(report)
        notes = outputs['speaker-notes.md'].decode()
        self.assertIn('Coverage is incomplete', notes)
        self.assertIn('lower bound', notes)
        self.assertIn('stale', notes)
        self.assertIn('Tether', notes)
        self.assertIn('CoinBucha', notes)
        self.assertIn('Godric', notes)
        self.assertEqual(len(outputs['chart.csv'].splitlines()), 11)


    def test_WB_HOLDINGS_012_ci_raw_bytes_and_local_isolation(self):
        from scripts.validate_project import validate
        path = 'data/raw/ds09-godric.json'
        self.assertFalse(any(i.code == 'CI03' for i in validate({path: self.g})))
        self.assertTrue(any(i.code == 'CI03' for i in validate({path: self.g + b' '})))
        self.assertTrue(any(i.code == 'CI03' for i in validate({'data/raw/other.json': self.g})))
        self.assertTrue(any(i.code == 'CI10' for i in validate({'data/holdings-local/test.json': b'{}\n'})))


if __name__ == '__main__':
    unittest.main()
