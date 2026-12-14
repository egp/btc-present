"""DS06: theoretical Bitcoin mainnet subsidy schedule, not circulating supply."""
import argparse
import csv
import io
import json
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .transform_cpi import verify_sha256
else:
    from transform_cpi import verify_sha256

ROOT = Path(__file__).resolve().parents[1]
INITIAL_SUBSIDY = 50 * 100_000_000
HALVING_INTERVAL = 210_000
PAYING_ERAS = INITIAL_SUBSIDY.bit_length()
BLOCKS_PER_NOMINAL_DAY = 144


class IssuanceEra(NamedTuple):
    era: int
    start_height: int
    end_height: int | None
    subsidy_sats: int
    era_subsidy_sats: int
    cumulative_subsidy_sats: int
    cumulative_excluding_genesis_sats: int
    nominal_elapsed_days_at_start: Fraction


def subsidy_sats(height: int) -> int:
    """Maximum scheduled subsidy at a nonnegative integer block height."""
    if type(height) is not int or height < 0:
        raise ValueError('Block height must be a nonnegative integer')
    era = height // HALVING_INTERVAL
    return 0 if era >= PAYING_ERAS else INITIAL_SUBSIDY >> era


def cumulative_subsidy_sats(height: int) -> int:
    """Sum scheduled subsidies from height zero through height, inclusive."""
    current = subsidy_sats(height)  # also validates height
    era, offset = divmod(height, HALVING_INTERVAL)
    completed = sum((INITIAL_SUBSIDY >> i) * HALVING_INTERVAL
                    for i in range(min(era, PAYING_ERAS)))
    return completed + current * (offset + 1)


def issuance_eras() -> tuple[IssuanceEra, ...]:
    """33 finite paying eras and one open-ended zero-subsidy era."""
    rows = []
    total = 0
    for era in range(PAYING_ERAS + 1):
        start = era * HALVING_INTERVAL
        end = start + HALVING_INTERVAL - 1 if era < PAYING_ERAS else None
        subsidy = subsidy_sats(start)
        era_total = subsidy * HALVING_INTERVAL
        total += era_total
        rows.append(IssuanceEra(era, start, end, subsidy, era_total, total,
                                total - INITIAL_SUBSIDY,
                                Fraction(start, BLOCKS_PER_NOMINAL_DAY)))
    return tuple(rows)


def issuance_csv() -> bytes:
    """Deterministic ASCII CSV, exact integer sats and rational elapsed days."""
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(IssuanceEra._fields)
    writer.writerows(issuance_eras())
    return out.getvalue().encode('ascii')


def regenerate(root: Path) -> tuple[Path, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS06']
    derived = issuance_csv()
    verify_sha256(derived, ds['derived_sha256'])
    return root / ds['derived_path'], derived


def check(root: Path) -> None:
    path, derived = regenerate(root)
    if path.read_bytes() != derived:
        raise ValueError('Retained DS06 CSV differs from regeneration')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        check(ROOT)
        print('DS06: PASS')
    else:
        path, derived = regenerate(ROOT)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(derived)
        print(f'Generated {path}')


if __name__ == '__main__':
    main()
