"""DS08: OMB fiscal-year debt and fiscal-year-end CPI."""
import argparse
import csv
import io
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile
from fractions import Fraction
from typing import NamedTuple


if __package__:
    from .transform_cpi import parse_monthly, verify_sha256, annual_csv
else:
    from transform_cpi import parse_monthly, verify_sha256, annual_csv

ROOT = Path(__file__).resolve().parents[1]
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
LABELS = [str(y) for y in range(1940, 1977)] + ['TQ'] + [str(y) for y in range(1977, 2026)]


class DebtSource(NamedTuple):
    gross_millions: int
    government_millions: int
    public_millions: int
    fed_millions: int
    other_millions: int
    gross_gdp_pct: Fraction
    government_gdp_pct: Fraction
    public_gdp_pct: Fraction
    fed_gdp_pct: Fraction
    other_gdp_pct: Fraction


class AnnualDebt(NamedTuple):
    period_end: str
    months_since_previous_fy: int | None
    source: DebtSource
    cpi: Fraction
    real_gross_millions_1945: Fraction
    real_public_millions_1945: Fraction
    gross_growth_pct: Fraction | None
    real_gross_growth_pct: Fraction | None


def parse_omb(raw: bytes) -> dict[str, DebtSource]:
    """Extract the frozen Table 7.1 workbook, including TQ."""
    try:
        with ZipFile(io.BytesIO(raw)) as book:
            shared = ET.fromstring(book.read('xl/sharedStrings.xml'))
            strings = [''.join(t.text or '' for t in si.findall('.//s:t', NS))
                       for si in shared.findall('s:si', NS)]
            sheet = ET.fromstring(book.read('xl/worksheets/sheet1.xml'))
        cells = {}
        for cell in sheet.findall('.//s:sheetData/s:row/s:c', NS):
            address = cell.attrib['r']
            value = cell.findtext('s:v', namespaces=NS)
            if value is None:
                continue
            if address in cells or cell.find('s:f', NS) is not None:
                raise ValueError('Duplicate or formula source cell')
            cells[address] = strings[int(value)] if cell.get('t') == 's' else value
        headers = {'A1': 'Table 7.1 - FEDERAL DEBT AT THE END OF YEAR:  1940 - 2025',
                   'A2': 'End of Fiscal Year', 'B2': 'In Millions of Dollars',
                   'G2': 'As Percentages of GDP', 'B3': 'Gross \nFederal Debt',
                   'C3': 'Less: Held by Federal Government Accounts', 'D3': 'Equals: Held by the Public',
                   'D4': 'Total', 'E4': 'Federal Reserve System', 'F4': 'Other',
                   'G3': 'Gross \nFederal Debt', 'H3': 'Less: Held by Federal Government Accounts',
                   'I3': 'Equals: Held by the Public', 'I4': 'Total',
                   'J4': 'Federal Reserve System', 'K4': 'Other'}
        if any(cells.get(k) != v for k, v in headers.items()):
            raise ValueError('Incorrect Table 7.1 headers')
        if set(cells) != set(headers) | {f'{c}{r}' for r in range(5, 92) for c in 'ABCDEFGHIJK'}:
            raise ValueError('Incorrect source cell coverage')
        rows = {}
        for row, label in enumerate(LABELS, 5):
            if cells[f'A{row}'] != label:
                raise ValueError('Incorrect fiscal-year label')
            amounts = [cells[f'{c}{row}'] for c in 'BCDEF']
            if any(not re.fullmatch(r'[0-9]+', value) for value in amounts):
                raise ValueError('Invalid debt amount')
            gross, government, public, fed, other = map(int, amounts)
            if not all(v > 0 for v in (gross, government, public, fed, other)):
                raise ValueError('Nonpositive debt amount')
            if abs(gross-government-public) > 1 or abs(public-fed-other) > 1:
                raise ValueError('Debt component totals inconsistent')
            ratios = []
            for col in 'GHIJK':
                value = cells[f'{col}{row}']
                if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value):
                    raise ValueError('Invalid GDP percentage')
                exact = Fraction(value)
                published = Fraction(round(10 * exact), 10)
                if exact <= 0 or abs(exact - published) > Fraction(1, 10**10):
                    raise ValueError('GDP percentage exceeds published precision')
                ratios.append(published)
            rows[label] = DebtSource(gross, government, public, fed, other, *ratios)
        return rows
    except (BadZipFile, ET.ParseError, KeyError, IndexError, TypeError, OverflowError) as exc:
        raise ValueError('Invalid OMB workbook') from exc


def annual_debt(raw: bytes, cpi_raw: bytes) -> dict[str, AnnualDebt]:
    """Fiscal-year stock observations; June 1945 CPI baseline."""
    source = parse_omb(raw)
    cpi = parse_monthly(cpi_raw)
    baseline = cpi['1945-06-01']
    result = {}
    for label in LABELS[5:]:
        row = source[label]
        date = '1976-09-30' if label == 'TQ' else (
            f'{label}-06-30' if int(label) <= 1976 else f'{label}-09-30')
        price = cpi[date[:7]+'-01']
        if price is None or baseline is None:
            raise ValueError('Missing fiscal-year CPI')
        real_gross = row.gross_millions * baseline / price
        real_public = row.public_millions * baseline / price
        months = {'1945': None, 'TQ': 3, '1977': 15}.get(label, 12)
        nominal_growth = real_growth = None
        if months == 12:
            prev = result[str(int(label)-1)]
            nominal_growth = 100 * (Fraction(row.gross_millions, prev.source.gross_millions) - 1)
            real_growth = 100 * (real_gross / prev.real_gross_millions_1945 - 1)
        result[label] = AnnualDebt(date, months, row, price, real_gross, real_public,
                                   nominal_growth, real_growth)
    return result


def debt_csv(raw: bytes, cpi_raw: bytes) -> bytes:
    """Deterministic exact-rational CSV, including transition quarter."""
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['period', *AnnualDebt._fields[:2], *DebtSource._fields, *AnnualDebt._fields[3:]])
    for label, row in annual_debt(raw, cpi_raw).items():
        writer.writerow([label, *row[:2], *row.source, *row[3:]])
    return out.getvalue().encode('ascii')


def regenerate(root: Path) -> tuple[Path, bytes]:
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())
    ds, cpi_ds = manifest['DS08'], manifest['DS01']
    raw = (root / ds['raw_path']).read_bytes()
    verify_sha256(raw, ds['raw_sha256'])
    cpi = (root / cpi_ds['raw_path']).read_bytes()
    verify_sha256(cpi, cpi_ds['raw_sha256'])
    verify_sha256(cpi, ds['cpi_raw_sha256'])
    cpi_derived = annual_csv(cpi)
    verify_sha256(cpi_derived, cpi_ds['derived_sha256'])
    if (root / cpi_ds['derived_path']).read_bytes() != cpi_derived:
        raise ValueError('Retained DS01 CSV differs from regeneration')
    derived = debt_csv(raw, cpi)
    verify_sha256(derived, ds['derived_sha256'])
    return root / ds['derived_path'], derived


def check(root: Path) -> None:
    path, derived = regenerate(root)
    if path.read_bytes() != derived:
        raise ValueError('Retained DS08 CSV differs from regeneration')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        check(ROOT)
        print('DS08: PASS')
    else:
        path, derived = regenerate(ROOT)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(derived)
        print(f'Generated {path}')


if __name__ == '__main__':
    main()
