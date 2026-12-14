"""Offline exact transformation of DS04 gold prices and DS03 bread prices."""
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
    from .transform_bread import regenerate as regenerate_bread
else:
    from transform_cpi import verify_sha256
    from transform_bread import regenerate as regenerate_bread

ROOT = Path(__file__).resolve().parents[1]
GRAMS_PER_TROY_OUNCE = Fraction('31.1034768')


class AnnualGold(NamedTuple):
    source: str
    usd_per_troy_ounce: Fraction
    pounds_per_troy_ounce: Fraction | None
    purchasing_power_index: Fraction | None


def parse_gold(raw: bytes) -> dict[int, tuple[str, Fraction]]:
    """Validate exactly 1975–2024; convert source units to USD/troy ounce."""
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii'), newline=''), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid gold CSV') from exc
    if not rows or rows[0] != ['year', 'value', 'unit', 'source'] or len(rows) != 51:
        raise ValueError('Incorrect gold CSV header or count')
    result = {}
    for year, row in zip(range(1975, 2025), rows[1:]):
        unit, source = ('USD/metric_ton', 'USGS_DS140') if year <= 2022 else ('USD/troy_ounce', 'USGS_MCS2026')
        if len(row) != 4 or row[0] != str(year) or row[2:] != [unit, source]:
            raise ValueError(f'Incorrect year, unit or source: {year}')
        if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', row[1]):
            raise ValueError('Invalid gold price')
        price = Fraction(row[1])
        if price <= 0:
            raise ValueError('Gold price must be positive')
        if unit == 'USD/metric_ton':
            price *= GRAMS_PER_TROY_OUNCE / 1000000
        result[year] = (source, price)
    return result


def annual_gold(raw: bytes, bread: dict[int, Fraction | None]) -> dict[int, AnnualGold]:
    """Join on year, preserving bread gaps; normalize to 1975 = 100."""
    gold = parse_gold(raw)
    if bread.get(1975) is None or any(v is not None and v <= 0 for v in bread.values()):
        raise ValueError('Invalid bread prices or missing baseline')
    baseline = gold[1975][1] / bread[1975]
    result = {}
    for year, (source, price) in gold.items():
        b = bread.get(year)
        pounds = None if b is None else price / b
        index = None if pounds is None else 100 * pounds / baseline
        result[year] = AnnualGold(source, price, pounds, index)
    return result


def gold_csv(raw: bytes, bread_csv: bytes) -> bytes:
    """Serialize exact gold prices and bread purchasing power."""
    bread = {int(r['year']): Fraction(r['price_usd_per_pound']) if r['price_usd_per_pound'] else None
             for r in csv.DictReader(io.StringIO(bread_csv.decode('ascii')))}
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['year', *AnnualGold._fields])
    for year, row in annual_gold(raw, bread).items():
        writer.writerow([year, *row])
    return out.getvalue().encode('ascii')


def regenerate(root: Path) -> tuple[Path, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS04']
    raw = (root / ds['raw_path']).read_bytes()
    verify_sha256(raw, ds['raw_sha256'])
    bread_path, bread = regenerate_bread(root)
    if bread_path.read_bytes() != bread:
        raise ValueError('Retained DS03 CSV differs from regeneration')
    verify_sha256(bread, ds['bread_sha256'])
    derived = gold_csv(raw, bread)
    verify_sha256(derived, ds['derived_sha256'])
    return root / ds['derived_path'], derived


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path, derived = regenerate(ROOT)
    if args.check:
        if path.read_bytes() != derived:
            raise ValueError('Retained DS04 CSV differs from regeneration')
        print('DS04: PASS')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(derived)
        print(f'Generated {path}')


if __name__ == '__main__':
    main()
