"""Offline exact transformation of the frozen DS02 savings-rate snapshots."""
import argparse
import csv
import io
import json
import re
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .transform_cpi import annual_averages, parse_monthly, verify_sha256
else:
    from transform_cpi import annual_averages, parse_monthly, verify_sha256

ROOT = Path(__file__).resolve().parents[1]


class AnnualRate(NamedTuple):
    source: str
    observations: int
    rate_percent: Fraction


class Comparison(NamedTuple):
    rate: AnnualRate
    inflation_percent: Fraction | None
    real_return_percent: Fraction | None
    baseline_year: int
    nominal_balance: Fraction
    real_balance: Fraction
    cash_balance: Fraction


def read_rows(raw: bytes, header: list[str]) -> list[list[str]]:
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii'), newline=''), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid CSV') from exc
    if not rows or rows[0] != header or any(len(r) != len(header) for r in rows[1:]):
        raise ValueError('Invalid CSV schema')
    return rows[1:]


def rate_value(value: str) -> Fraction:
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value):
        raise ValueError(f'Invalid savings rate: {value}')
    return Fraction(value)


def parse_hunt(raw: bytes) -> dict[int, Fraction]:
    """Validate full transcription including the documented printed-year defect."""
    rows = read_rows(raw, ['printed_year', 'year', 'rate_percent'])
    years = range(1945, 1971)
    if len(rows) != len(years):
        raise ValueError('Incorrect Hunt observation count')
    result = {}
    for year, (printed, actual, value) in zip(years, rows):
        if actual != str(year) or printed != str(1945 if year == 1948 else year):
            raise ValueError(f'Incorrect Hunt year label: {year}')
        result[year] = rate_value(value)
    return result


def parse_fdic(raw: bytes, series: str) -> dict[str, Fraction]:
    """Validate complete frozen weekly or monthly coverage; preserve source dates."""
    if series == 'SAVNRNJ':
        start = date(2009, 5, 18)
        expected = [start + timedelta(weeks=i) for i in range(620)]
    elif series == 'SNDR':
        expected = [date(y, m, 1) for y in range(2021, 2026)
                    for m in range(1, 13) if (y, m) >= (2021, 4)]
    else:
        raise ValueError('Unknown FDIC series')
    rows = read_rows(raw, ['observation_date', series])
    if len(rows) != len(expected):
        raise ValueError('Incorrect FDIC observation count')
    result = {}
    for period, (stamp, value) in zip(expected, rows):
        day = date.fromisoformat(stamp)
        if stamp != day.isoformat():
            raise ValueError('Noncanonical date')
        if series == 'SAVNRNJ':
            if not period <= day < period + timedelta(days=7):
                raise ValueError(f'Invalid week: {stamp}')
        elif day != period:
            raise ValueError(f'Invalid month: {stamp}')
        result[stamp] = rate_value(value)
    return result


def annual_rates(hunt: bytes, weekly: bytes, monthly: bytes) -> dict[int, AnnualRate]:
    """Retain complete annual rates from 1950, without bridging source changes."""
    rates = {y: AnnualRate('HUNT', 1, r) for y, r in parse_hunt(hunt).items() if y >= 1950}
    for raw, series, years in ((weekly, 'SAVNRNJ', range(2010, 2021)),
                               (monthly, 'SNDR', range(2022, 2026))):
        grouped = defaultdict(list)
        for stamp, rate in parse_fdic(raw, series).items():
            grouped[int(stamp[:4])].append(rate)
        for year in years:
            values = grouped[year]
            rates[year] = AnnualRate(series, len(values), sum(values, Fraction(0)) / len(values))
    return rates


def compare_with_cpi(rates: dict[int, AnnualRate],
                     cpi: dict[int, Fraction]) -> dict[int, Comparison]:
    """Use annual-average CPI ratios and reset a hypothetical $100 at each segment."""
    result = {}
    last_year = None
    last_source = None
    for year, rate in sorted(rates.items()):
        if any(y not in cpi or cpi[y] <= 0 for y in (year - 1, year)):
            raise ValueError(f'Missing or nonpositive CPI: {year}')
        if rate.rate_percent < 0 or rate.observations <= 0:
            raise ValueError(f'Invalid annual rate: {year}')
        if last_year != year - 1 or last_source != rate.source:
            baseline = year - 1
            nominal = Fraction(100)
        inflation_factor = Fraction(cpi[year]) / Fraction(cpi[year - 1])
        nominal_factor = 1 + Fraction(rate.rate_percent) / 100
        nominal *= nominal_factor
        price_factor = Fraction(cpi[year]) / Fraction(cpi[baseline])
        result[year] = Comparison(rate, 100 * (inflation_factor - 1),
                                  100 * (nominal_factor / inflation_factor - 1),
                                  baseline, nominal, nominal / price_factor,
                                  Fraction(100) / price_factor)
        last_year, last_source = year, rate.source
    return result


def savings_csv(hunt: bytes, weekly: bytes, monthly: bytes, cpi_raw: bytes) -> bytes:
    """Serialize the 36 comparisons as exact rational strings."""
    rows = compare_with_cpi(annual_rates(hunt, weekly, monthly),
                            annual_averages(parse_monthly(cpi_raw)))
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['year', 'source', 'observations', 'rate_percent', 'inflation_percent',
                     'real_return_percent', 'baseline_year', 'nominal_balance',
                     'real_balance', 'cash_balance'])
    for year, row in rows.items():
        writer.writerow([year, *row.rate, *row[1:]])
    return out.getvalue().encode('ascii')


def regenerate(root: Path) -> tuple[Path, bytes]:
    """Verify inputs and output against manifest before returning regenerated bytes."""
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())
    ds = manifest['DS02']
    inputs = []
    for key in ('HUNT', 'SAVNRNJ', 'SNDR'):
        item = ds['sources'][key]
        raw = (root / item['raw_path']).read_bytes()
        verify_sha256(raw, item['raw_sha256'])
        inputs.append(raw)
    cpi = manifest['DS01']
    raw = (root / cpi['raw_path']).read_bytes()
    verify_sha256(raw, cpi['raw_sha256'])
    derived = savings_csv(*inputs, raw)
    verify_sha256(derived, ds['derived_sha256'])
    return root / ds['derived_path'], derived


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path, derived = regenerate(ROOT)
    if args.check:
        if path.read_bytes() != derived:
            raise ValueError('Retained DS02 CSV differs from regeneration')
        print('DS02: PASS')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(derived)
        print(f'Generated {path}')


if __name__ == '__main__':
    main()
