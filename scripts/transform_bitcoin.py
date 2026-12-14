"""Offline DS05 Bitcoin transformation and common purchasing-power comparison."""
import argparse
import csv
import io
import json
import re
from pathlib import Path
from datetime import date, timedelta
from collections import defaultdict
from calendar import isleap
from fractions import Fraction
from typing import NamedTuple


class AnnualBitcoin(NamedTuple):
    observations: int
    complete: bool
    usd_per_btc: Fraction
    sats_per_usd: Fraction
    pounds_per_btc: Fraction | None


class Comparison(NamedTuple):
    usd_index: Fraction
    gold_index: Fraction
    btc_index: Fraction


def parse_bitcoin(raw: bytes) -> dict[date, Fraction]:
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii'), newline=''), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid Bitcoin CSV') from exc
    if not rows or rows[0] != ['asset', 'time', 'PriceUSD'] or len(rows) != 5647:
        raise ValueError('Incorrect Bitcoin header or count')
    result = {}
    for i, row in enumerate(rows[1:]):
        day = date(2010, 7, 18) + timedelta(days=i)
        if len(row) != 3 or row[:2] != ['btc', day.isoformat() + 'T00:00:00.000000000Z']:
            raise ValueError(f'Invalid asset or date: {day}')
        if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', row[2]):
            raise ValueError('Invalid price')
        price = Fraction(row[2])
        if price <= 0:
            raise ValueError('Nonpositive price')
        result[day] = price
    return result


def annual_bitcoin(raw: bytes, bread: dict[int, Fraction | None]) -> dict[int, AnnualBitcoin]:
    if any(v is not None and v <= 0 for v in bread.values()):
        raise ValueError('Nonpositive bread price')
    groups = defaultdict(list)
    for day, price in parse_bitcoin(raw).items():
        groups[day.year].append(price)
    result = {}
    for year, values in groups.items():
        n = len(values)
        complete = n == 365 + isleap(year)
        price = sum(values, Fraction(0)) / n
        b = bread.get(year)
        result[year] = AnnualBitcoin(n, complete, price, 100000000 / price,
                                     price / b if complete and b is not None else None)
    return result


def compare_assets(raw: bytes, bread: dict[int, Fraction | None],
                   gold: dict[int, Fraction]) -> dict[int, Comparison]:
    """Gold is expressed in USD per troy ounce; baseline 2011 = 100."""
    btc = annual_bitcoin(raw, bread)
    years = range(2011, 2025)
    if any(bread.get(y) is None or bread[y] <= 0 or gold.get(y) is None or gold[y] <= 0 for y in years):
        raise ValueError('Missing or invalid common-period price')
    return {y: Comparison(100 * bread[2011] / bread[y],
                          100 * (gold[y] / bread[y]) / (gold[2011] / bread[2011]),
                          100 * btc[y].pounds_per_btc / btc[2011].pounds_per_btc) for y in years}


def output_csv(raw: bytes, bread_csv: bytes, gold_csv: bytes) -> tuple[bytes, bytes]:
    bread = {int(r['year']): Fraction(r['price_usd_per_pound']) if r['price_usd_per_pound'] else None
             for r in csv.DictReader(io.StringIO(bread_csv.decode('ascii')))}
    gold = {int(r['year']): Fraction(r['usd_per_troy_ounce'])
            for r in csv.DictReader(io.StringIO(gold_csv.decode('ascii')))}
    def serialize(rows, fields):
        out = io.StringIO(newline='')
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['year', *fields])
        for year, row in rows.items():
            writer.writerow([year, *row])
        return out.getvalue().encode('ascii')
    return (serialize(annual_bitcoin(raw, bread), AnnualBitcoin._fields),
            serialize(compare_assets(raw, bread, gold), Comparison._fields))


def regenerate(root: Path) -> tuple[tuple[Path, bytes], ...]:
    if __package__:
        from .transform_cpi import verify_sha256
        from .transform_bread import regenerate as regenerate_bread
        from .transform_gold import regenerate as regenerate_gold
    else:
        from transform_cpi import verify_sha256
        from transform_bread import regenerate as regenerate_bread
        from transform_gold import regenerate as regenerate_gold
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS05']
    raw = (root / ds['raw_path']).read_bytes()
    verify_sha256(raw, ds['raw_sha256'])
    bread_path, bread = regenerate_bread(root)
    gold_path, gold = regenerate_gold(root)
    for path, content, key in ((bread_path, bread, 'bread_sha256'), (gold_path, gold, 'gold_sha256')):
        if path.read_bytes() != content:
            raise ValueError('Retained dependency differs from regeneration')
        verify_sha256(content, ds[key])
    outputs = output_csv(raw, bread, gold)
    result = []
    for spec, content in zip(ds['outputs'], outputs, strict=True):
        verify_sha256(content, spec['sha256'])
        result.append((root / spec['path'], content))
    return tuple(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, content in regenerate(Path(__file__).resolve().parents[1]):
        if args.check:
            if path.read_bytes() != content:
                raise ValueError(f'Retained output differs: {path}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    print('DS05: PASS')


if __name__ == '__main__':
    main()
