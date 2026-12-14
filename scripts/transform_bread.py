"""Offline exact transformation of the frozen DS03 bread-price snapshots."""
import argparse
import csv
import io
import json
import re
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .transform_cpi import verify_sha256
else:
    from transform_cpi import verify_sha256

ROOT = Path(__file__).resolve().parents[1]
DATES = tuple(f'{year}-{month:02d}-01' for year in range(1980, 2026)
              for month in range(1, 13))
MISSING = '2025-10-01'


class AnnualBread(NamedTuple):
    source: str | None
    observations: int
    price_usd_per_pound: Fraction | None
    pounds_per_usd: Fraction | None
    purchasing_power_index: Fraction | None


def _rows(raw: bytes, header: list[str], count: int) -> list[list[str]]:
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii'), newline=''), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid CSV') from exc
    if not rows or rows[0] != header:
        raise ValueError('Incorrect CSV header')
    if len(rows) != count + 1 or any(len(row) != len(header) for row in rows):
        raise ValueError('Incorrect CSV row count or shape')
    return rows[1:]


def _positive_decimal(value: str) -> Fraction:
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value):
        raise ValueError(f'Invalid decimal price: {value!r}')
    price = Fraction(value)
    if price <= 0:
        raise ValueError('Price must be positive')
    return price


def parse_historical(raw: bytes) -> dict[int, tuple[str, Fraction]]:
    """Validate 1947–1977 transcription; convert cents per pound to USD per pound."""
    rows = _rows(raw, ['year', 'price_cents_per_pound', 'source'], 31)
    result = {}
    for year, (label, value, source) in zip(range(1947, 1978), rows):
        expected = 'CENSUS_1975_E188' if year <= 1970 else 'CENSUS_1978_801'
        if label != str(year) or source != expected:
            raise ValueError(f'Incorrect year or source: {year}')
        result[year] = (source, _positive_decimal(value) / 100)
    return result


def parse_monthly(raw: bytes) -> dict[str, Fraction | None]:
    """Validate frozen monthly observations; only October 2025 may be missing."""
    rows = _rows(raw, ['observation_date', 'APU0000702111'], len(DATES))
    result = {}
    for expected, (date, value) in zip(DATES, rows):
        if date != expected:
            raise ValueError(f'Incorrect monthly date: expected {expected}')
        if date == MISSING:
            if value != '':
                raise ValueError('October 2025 must remain missing')
            result[date] = None
        else:
            result[date] = _positive_decimal(value)
    return result


def annual_prices(historical: bytes, monthly: bytes) -> dict[int, AnnualBread]:
    """Return every year 1947–2025, preserving explicit missing years."""
    history = parse_historical(historical)
    months = parse_monthly(monthly)
    baseline = history[1947][1]
    result = {}
    for year in range(1947, 2026):
        if year in history:
            source, price = history[year]
            count = 1
        elif year < 1980:
            result[year] = AnnualBread(None, 0, None, None, None)
            continue
        else:
            values = [v for m in range(1, 13)
                      if (v := months[f'{year}-{m:02d}-01']) is not None]
            count = len(values)
            price = sum(values, Fraction(0)) / count
            source = 'APU0000702111'
        result[year] = AnnualBread(source, count, price, 1 / price, 100 * baseline / price)
    return result


def bread_csv(historical: bytes, monthly: bytes) -> bytes:
    """Serialize exact rational prices and purchasing power; missing fields stay empty."""
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['year', *AnnualBread._fields])
    for year, row in annual_prices(historical, monthly).items():
        writer.writerow([year, *row])
    return out.getvalue().encode('ascii')


def regenerate(root: Path) -> tuple[Path, bytes]:
    """Verify retained source and derived fingerprints before returning output."""
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS03']
    inputs = []
    for key in ('CENSUS', 'APU0000702111'):
        item = ds['sources'][key]
        raw = (root / item['raw_path']).read_bytes()
        verify_sha256(raw, item['raw_sha256'])
        inputs.append(raw)
    derived = bread_csv(*inputs)
    verify_sha256(derived, ds['derived_sha256'])
    return root / ds['derived_path'], derived


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path, derived = regenerate(ROOT)
    if args.check:
        if path.read_bytes() != derived:
            raise ValueError('Retained DS03 CSV differs from regeneration')
        print('DS03: PASS')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(derived)
        print(f'Generated {path}')


if __name__ == '__main__':
    main()
