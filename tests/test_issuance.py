"""DS06 RED: validate the theoretical mainnet issuance schedule."""
import csv
import io
import unittest
from fractions import Fraction

from scripts.transform_issuance import (
    cumulative_subsidy_sats, issuance_csv, issuance_eras, subsidy_sats,
)


class IssuanceTests(unittest.TestCase):
    def test_BB_ISS_001_initial_subsidy(self):
        self.assertEqual(subsidy_sats(0), 5_000_000_000)
        self.assertEqual(subsidy_sats(1), 5_000_000_000)

    def test_BB_ISS_002_halving_boundaries(self):
        for height, expected in [(209999, 5_000_000_000), (210000, 2_500_000_000),
                                 (419999, 2_500_000_000), (420000, 1_250_000_000),
                                 (630000, 625_000_000), (840000, 312_500_000),
                                 (1050000, 156_250_000)]:
            self.assertEqual(subsidy_sats(height), expected, height)

    def test_BB_ISS_003_last_positive_subsidy(self):
        self.assertEqual(subsidy_sats(6720000), 1)
        self.assertEqual(subsidy_sats(6929999), 1)
        self.assertEqual(subsidy_sats(6930000), 0)

    def test_BB_ISS_004_no_shift_wraparound(self):
        self.assertEqual(subsidy_sats(13440000), 0)
        self.assertEqual(subsidy_sats(10**12), 0)

    def test_BB_ISS_005_reject_invalid_heights(self):
        for function in (subsidy_sats, cumulative_subsidy_sats):
            for invalid in (-1, 0.0, '0', True, None):
                with self.assertRaises(ValueError):
                    function(invalid)

    def test_BB_ISS_006_cumulative_inclusive(self):
        self.assertEqual(cumulative_subsidy_sats(0), 5_000_000_000)
        self.assertEqual(cumulative_subsidy_sats(209999), 1_050_000_000_000_000)
        self.assertEqual(cumulative_subsidy_sats(210000), 1_050_002_500_000_000)

    def test_BB_ISS_007_exact_terminal_cap(self):
        cap = 2_099_999_997_690_000
        self.assertEqual(cumulative_subsidy_sats(6929998), cap - 1)
        self.assertEqual(cumulative_subsidy_sats(6929999), cap)
        self.assertEqual(cumulative_subsidy_sats(6930000), cap)
        self.assertEqual(cumulative_subsidy_sats(10**12), cap)

    def test_WB_ISS_001_all_era_boundaries(self):
        rows = issuance_eras()
        self.assertEqual(len(rows), 34)
        for i, row in enumerate(rows):
            self.assertEqual(row.era, i)
            self.assertEqual(row.start_height, i * 210000)
            self.assertEqual(row.end_height, (i + 1) * 210000 - 1 if i < 33 else None)

    def test_WB_ISS_002_integer_truncation_and_cumulative_totals(self):
        subsidy = 5_000_000_000
        total = 0
        for row in issuance_eras():
            total += subsidy * 210000
            self.assertEqual(row.subsidy_sats, subsidy)
            self.assertEqual(row.era_subsidy_sats, subsidy * 210000)
            self.assertEqual(row.cumulative_subsidy_sats, total)
            self.assertEqual(cumulative_subsidy_sats(row.end_height if row.end_height is not None
                                                    else row.start_height), total)
            subsidy //= 2
        self.assertEqual(total, 2_099_999_997_690_000)

    def test_WB_ISS_003_genesis_exclusion(self):
        rows = issuance_eras()
        for row in rows:
            self.assertEqual(row.cumulative_excluding_genesis_sats,
                             row.cumulative_subsidy_sats - 5_000_000_000)
        self.assertEqual(rows[-1].cumulative_excluding_genesis_sats, 2_099_994_997_690_000)

    def test_WB_ISS_004_nominal_time_projection(self):
        rows = issuance_eras()
        self.assertEqual(rows[0].nominal_elapsed_days_at_start, Fraction(0))
        self.assertEqual(rows[1].nominal_elapsed_days_at_start, Fraction(4375, 3))
        for row in rows:
            self.assertIsInstance(row.nominal_elapsed_days_at_start, Fraction)
            self.assertEqual(row.nominal_elapsed_days_at_start, Fraction(row.start_height, 144))

    def test_WB_ISS_005_csv_contract(self):
        raw = issuance_csv()
        self.assertEqual(raw, issuance_csv())
        self.assertNotIn(b'\r', raw)
        self.assertTrue(raw.endswith(b'\n'))
        rows = list(csv.reader(io.StringIO(raw.decode('ascii'))))
        self.assertEqual(rows[0], ['era', 'start_height', 'end_height', 'subsidy_sats',
                                   'era_subsidy_sats', 'cumulative_subsidy_sats',
                                   'cumulative_excluding_genesis_sats',
                                   'nominal_elapsed_days_at_start'])
        self.assertEqual(len(rows), 35)
        self.assertEqual(rows[1], ['0', '0', '209999', '5000000000', '1050000000000000',
                                   '1050000000000000', '1049995000000000', '0'])
        self.assertEqual(rows[-1][:7], ['33', '6930000', '', '0', '0',
                                        '2099999997690000', '2099994997690000'])
        self.assertEqual(Fraction(rows[-1][7]), Fraction(6930000, 144))


    def test_WB_ISS_006_manifest_and_regeneration(self):
        import hashlib
        import json
        from pathlib import Path
        from scripts.transform_issuance import check, regenerate
        root = Path(__file__).resolve().parents[1]
        ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS06']
        path, raw = regenerate(root)
        self.assertEqual(ds['derived_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(ds['scheduled_cap_sats'], cumulative_subsidy_sats(6930000))
        self.assertEqual(ds['cap_excluding_genesis_sats'], issuance_eras()[-1].cumulative_excluding_genesis_sats)
        self.assertEqual(path.read_bytes(), raw)
        check(root)

    def test_WB_ISS_007_reject_corrupt_retained_output_or_digest(self):
        import json
        import shutil
        import tempfile
        from pathlib import Path
        from scripts.transform_issuance import check
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(source / 'data', root / 'data')
            path = root / 'data/derived/ds06-issuance-eras.csv'
            raw = path.read_bytes()
            path.write_bytes(raw + b'\n')
            with self.assertRaises(ValueError):
                check(root)
            path.write_bytes(raw)
            manifest = root / 'data/MANIFEST.json'
            ds = json.loads(manifest.read_text())
            ds['DS06']['derived_sha256'] = '0' * 64
            manifest.write_text(json.dumps(ds))
            with self.assertRaises(ValueError):
                check(root)


if __name__ == '__main__':
    unittest.main()
