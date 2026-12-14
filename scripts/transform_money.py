"""DS07: exact annual monetary aggregates and matched-month CPI comparisons."""
import argparse
import csv
import io
import json
import re
from pathlib import Path
from fractions import Fraction
from typing import NamedTuple

if __package__:
    from .transform_cpi import parse_monthly, verify_sha256, annual_csv
else:
    from transform_cpi import parse_monthly, verify_sha256, annual_csv

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(1959, 2026)
DATES = tuple(f'{y}-{m:02d}-01' for y in YEARS for m in range(1, 13))


class AnnualMoney(NamedTuple):
    m1_definition: str
    m1_billions: Fraction | None
    m1_index: Fraction | None
    m1_growth_pct: Fraction | None
    m2_billions: Fraction
    m2_index: Fraction
    m2_growth_pct: Fraction | None
    matched_months: int
    matched_m2_billions: Fraction
    matched_m2_index: Fraction
    cpi: Fraction
    cpi_index: Fraction
    real_m2_billions_1959: Fraction
    real_m2_index: Fraction
    matched_m2_growth_pct: Fraction | None
    cpi_growth_pct: Fraction | None


def parse_money(raw: bytes, series: str) -> dict[str, Fraction]:
    """Validate a frozen M1SL or M2SL monthly snapshot, 1959–2025."""
    if series not in ('M1SL', 'M2SL'):
        raise ValueError('Unknown monetary series')
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii'), newline=''), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid money CSV') from exc
    if not rows or rows[0] != ['observation_date', series] or len(rows) != len(DATES) + 1:
        raise ValueError('Invalid money CSV header or count')
    result = {}
    for date, row in zip(DATES, rows[1:]):
        if len(row) != 2 or row[0] != date or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', row[1]):
            raise ValueError(f'Invalid money observation: {date}')
        value = Fraction(row[1])
        if value <= 0:
            raise ValueError(f'Nonpositive money observation: {date}')
        result[date] = value
    return result


def annual_money(m1_raw: bytes, m2_raw: bytes, cpi_raw: bytes) -> dict[int, AnnualMoney]:
    """Annual means, segment indices and matched-month CPI comparisons."""
    m1, m2 = parse_money(m1_raw, 'M1SL'), parse_money(m2_raw, 'M2SL')
    cpi = parse_monthly(cpi_raw)
    if any(m1[d] > m2[d] for d in DATES):
        raise ValueError('M1 exceeds M2')

    def mean(series, year, months=range(1, 13)):
        values = [series[f'{year}-{m:02d}-01'] for m in months]
        return sum(values, Fraction(0)) / len(values)

    def growth(current, previous):
        return 100 * (current / previous - 1)

    m1_base = {1959: mean(m1, 1959), 2021: mean(m1, 2021)}
    m2_base, cpi_base = mean(m2, 1959), mean(cpi, 1959)
    result = {}
    for year in YEARS:
        segment = 'old' if year < 2020 else 'transition' if year == 2020 else 'new'
        a1 = None if year == 2020 else mean(m1, year)
        i1 = None if a1 is None else 100 * a1 / m1_base[1959 if year < 2020 else 2021]
        g1 = None if year in (1959, 2020, 2021) else growth(a1, mean(m1, year - 1))
        a2 = mean(m2, year)
        g2 = None if year == 1959 else growth(a2, mean(m2, year - 1))
        months = tuple(m for m in range(1, 13) if cpi[f'{year}-{m:02d}-01'] is not None)
        matched = mean(m2, year, months)
        prices = mean(cpi, year, months)
        matched_index, cpi_index = 100 * matched / m2_base, 100 * prices / cpi_base
        real = matched * cpi_base / prices
        matched_growth = None if year == 1959 else growth(matched, mean(m2, year - 1, months))
        cpi_growth = None if year == 1959 else growth(prices, mean(cpi, year - 1, months))
        result[year] = AnnualMoney(segment, a1, i1, g1, a2, 100 * a2 / m2_base, g2,
                                   len(months), matched, matched_index, prices, cpi_index,
                                   real, 100 * real / m2_base, matched_growth, cpi_growth)
    return result


def money_csv(m1_raw: bytes, m2_raw: bytes, cpi_raw: bytes) -> bytes:
    """Serialize exact rational measures; missing values are empty fields."""
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['year', *AnnualMoney._fields])
    for year, row in annual_money(m1_raw, m2_raw, cpi_raw).items():
        writer.writerow([year, *row])
    return out.getvalue().encode('ascii')



def regenerate(root: Path) -> tuple[Path, bytes]:
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())
    ds, cpi_ds = manifest['DS07'], manifest['DS01']
    raw = {}
    for series in ('M1SL', 'M2SL'):
        source = ds['sources'][series]
        raw[series] = (root / source['raw_path']).read_bytes()
        verify_sha256(raw[series], source['raw_sha256'])
    cpi = (root / cpi_ds['raw_path']).read_bytes()
    verify_sha256(cpi, cpi_ds['raw_sha256'])
    verify_sha256(cpi, ds['cpi_raw_sha256'])
    cpi_derived = annual_csv(cpi)
    verify_sha256(cpi_derived, cpi_ds['derived_sha256'])
    if (root / cpi_ds['derived_path']).read_bytes() != cpi_derived:
        raise ValueError('Retained DS01 CSV differs from regeneration')
    derived = money_csv(raw['M1SL'], raw['M2SL'], cpi)
    verify_sha256(derived, ds['derived_sha256'])
    return root / ds['derived_path'], derived


def check(root: Path) -> None:
    path, derived = regenerate(root)
    if path.read_bytes() != derived:
        raise ValueError('Retained DS07 CSV differs from regeneration')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        check(ROOT)
        print('DS07: PASS')
    else:
        path, derived = regenerate(ROOT)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(derived)
        print(f'Generated {path}')


if __name__ == '__main__':
    main()
