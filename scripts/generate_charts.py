"""Offline chart generation; exact source values until display geometry."""
import argparse
import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AnnualPoint:
    year: int
    months: int
    cpi: Fraction
    purchasing_power: Fraction


@dataclass(frozen=True)
class LineChart:
    chart_id: str
    title: str
    x_label: str
    y_label: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    points: tuple[AnnualPoint, ...]
    source: str
    caveat: str


def load_cpi(raw: bytes) -> tuple[AnnualPoint, ...]:
    """Validate DS01 annual coverage and its exact reciprocal relationships."""
    header = ['year', 'months', 'cpi', 'usd_in_1945_dollars', 'basket_100_usd']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 82 or rows[0] != header:
            raise ValueError('Unexpected DS01 annual CSV schema or count')
        points = []
        for year, row in zip(range(1945, 2026), rows[1:]):
            months = 11 if year == 2025 else 12
            if len(row) != 5 or row[:2] != [str(year), str(months)]:
                raise ValueError(f'Invalid DS01 coverage: {year}')
            if not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in row[2:]):
                raise ValueError(f'Invalid rational: {year}')
            cpi, power, basket = map(Fraction, row[2:])
            if min(cpi, power, basket) <= 0:
                raise ValueError(f'Nonpositive DS01 value: {year}')
            baseline = points[0].cpi if points else cpi
            if power != baseline / cpi or basket != 100 / power:
                raise ValueError(f'Inconsistent DS01 value: {year}')
            points.append(AnnualPoint(year, months, cpi, power))
        return tuple(points)
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS01 annual CSV') from exc


def c01_model(points: tuple[AnnualPoint, ...]) -> LineChart:
    if tuple(p.year for p in points) != tuple(range(1945, 2026)):
        raise ValueError('Unexpected C01 years')
    return LineChart('C01', 'What happened to the purchasing power of $1?',
                     'Year', 'Purchasing power in 1945 dollars', 1945, 2025,
                     Fraction(0), max(Fraction(1), max(p.purchasing_power for p in points)),
                     points, 'Source: BLS CPI-U via FRED (CPIAUCNS), DS01.',
                     '2025 average uses 11 months; October is missing.')


def endpoint_labels(chart: LineChart) -> tuple[str, str, str]:
    first = chart.points[0].purchasing_power
    last = chart.points[-1].purchasing_power
    return f'${float(first):.2f}', f'${float(last):.3f}', f'{float(100 * (1 - last / first)):.1f}%'


def render_svg(chart: LineChart) -> bytes:
    """Render deterministic, standalone 16:9 SVG without external assets."""
    first, last, decline = endpoint_labels(chart)
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg',
                              'width': '1920', 'height': '1080',
                              'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        f'Annual purchasing power from {first} in 1945 to {last} in 2025; '
        f'a {decline} decline. {chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        element = shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
                        fill='#172b3a', **attrs)
        element.text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, chart.y_label, 38)
    left, right, top, bottom = 190, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    for i in range(5):
        value = chart.y_min + (chart.y_max-chart.y_min)*Fraction(i, 4)
        yy = f'{float(y(value)):.3f}'
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#c9d3da', stroke_width=2)
        text(left-24, float(y(value))+12, f'${float(value):.2f}', 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1945, 1960, 1980, 2000, 2025):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    points = ' '.join(f'{float(x(p.year)):.3f},{float(y(p.purchasing_power)):.3f}' for p in chart.points)
    shape('polyline', id=f'{chart.chart_id}-series', points=points, fill='none', stroke='#21618c',
          stroke_width=7, stroke_linejoin='round', stroke_linecap='round')
    for p in (chart.points[0], chart.points[-1]):
        shape('circle', cx=f'{float(x(p.year)):.3f}', cy=f'{float(y(p.purchasing_power)):.3f}', r=10, fill='#21618c')
    text(left+25, top-20, first, 48, font_weight='bold')
    text(right-18, float(y(chart.points[-1].purchasing_power))-24, last, 48,
         font_weight='bold', text_anchor='end')
    text(1080, 350, f'{decline} decline', 64, font_weight='bold')
    text(90, 954, chart.source, 32)
    text(90, 1008, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_notes(chart: LineChart) -> bytes:
    first, last, decline = endpoint_labels(chart)
    return (f'# {chart.chart_id} — Dollar purchasing power\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            f'- Objective: distinguish a nominal dollar from its purchasing power.\n'
            f'- In 1945 the baseline is {first}; in 2025 a dollar buys about {last} '
            f'of the 1945 basket, a {decline} decline.\n'
            '- The line shows all annual observations on a linear scale with a zero baseline.\n'
            '- CPI is a broad price index, not a particular household budget or a single product.\n'
            '- A decline in purchasing power does not by itself establish the cause of inflation.\n'
            '- Contrast the reciprocal bread-price and bread-per-dollar charts (C05/C05B), '
            'which measure a single familiar commodity from 1947.\n'
            f'- {chart.caveat}\n\n{chart.source}\n'
            'https://fred.stlouisfed.org/series/CPIAUCNS\n').encode('utf-8')


def c01_outputs(root: Path = ROOT) -> dict[str, bytes]:
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())['DS01']
    raw = (root / 'data/derived/ds01-cpi-u-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest['derived_sha256']:
        raise ValueError('DS01 chart input SHA-256 mismatch')
    chart = c01_model(load_cpi(raw))
    return {'charts/C01.svg': render_svg(chart), 'charts/C01-notes.md': render_notes(chart)}


def check_outputs(root: Path, outputs: dict[str, bytes]) -> None:
    for name, content in outputs.items():
        path = root / name
        if not path.is_file() or path.read_bytes() != content:
            raise ValueError(f'Missing or changed chart output: {name}')


@dataclass(frozen=True)
class ValuePoint:
    year: int
    months: int
    value: Fraction


@dataclass(frozen=True)
class BasketChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    y_label: str
    points: tuple[ValuePoint, ...]
    source: str
    caveat: str


def c02_model(points: tuple[AnnualPoint, ...]) -> BasketChart:
    """Build the exact reciprocal CPI basket-cost series."""
    if tuple(p.year for p in points) != tuple(range(1945, 2026)):
        raise ValueError('Unexpected C02 years')
    baseline = points[0].cpi
    if baseline <= 0:
        raise ValueError('Nonpositive CPI baseline')
    for p in points:
        if (p.months != (11 if p.year == 2025 else 12)
                or p.cpi <= 0 or p.purchasing_power != baseline / p.cpi):
            raise ValueError(f'Invalid C02 observation: {p.year}')
    values = tuple(ValuePoint(p.year, p.months, Fraction(100) / p.purchasing_power)
                   for p in points)
    if max(p.value for p in values) > 2000:
        raise ValueError('C02 values exceed fixed axis')
    return BasketChart('C02', 'What does a $100 basket from 1945 cost in 2025?',
                       1945, 2025, Fraction(0), Fraction(2000),
                       'Cost of equivalent basket (USD)', values,
                       'Source: BLS CPI-U via FRED (CPIAUCNS), DS01.',
                       '2025 average uses 11 months; October is missing.')


def basket_labels(chart: BasketChart) -> tuple[str, str, str]:
    first, last = chart.points[0].value, chart.points[-1].value
    return f'${float(first):,.2f}', f'${float(last):,.2f}', f'{float(last / first):.2f}'


def render_c02_svg(chart: BasketChart) -> bytes:
    """Render C02 with the C01 visual language and a zero-based USD axis."""
    first, last, multiple = basket_labels(chart)
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg',
                              'width': '1920', 'height': '1080',
                              'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        f'Annual cost of an equivalent CPI basket from {first} in 1945 to '
        f'{last} in 2025; {multiple} times the original cost. '
        f'{chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        element = shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
                        fill='#172b3a', **attrs)
        element.text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, chart.y_label, 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    for i in range(5):
        value = chart.y_min + (chart.y_max-chart.y_min)*Fraction(i, 4)
        yy = f'{float(y(value)):.3f}'
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#c9d3da', stroke_width=2)
        text(left-24, float(y(value))+12, f'${float(value):,.0f}', 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1945, 1960, 1980, 2000, 2025):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    series = ' '.join(f'{float(x(p.year)):.3f},{float(y(p.value)):.3f}' for p in chart.points)
    shape('polyline', id=f'{chart.chart_id}-series', points=series, fill='none', stroke='#21618c',
          stroke_width=7, stroke_linejoin='round', stroke_linecap='round')
    for p in (chart.points[0], chart.points[-1]):
        shape('circle', cx=f'{float(x(p.year)):.3f}', cy=f'{float(y(p.value)):.3f}', r=10, fill='#21618c')
    text(left+25, float(y(chart.points[0].value))-30, first, 48, font_weight='bold')
    text(right-18, top-20, last, 48,
         font_weight='bold', text_anchor='end')
    text(370, 350, f'{multiple} times the cost', 64, font_weight='bold')
    text(90, 954, chart.source, 32)
    text(90, 1008, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c02_notes(chart: BasketChart) -> bytes:
    first, last, multiple = basket_labels(chart)
    return (f'# {chart.chart_id} — Cost of an equivalent CPI basket\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: distinguish rising nominal prices from falling real purchasing power.\n'
            f'- A basket costing {first} in 1945 would cost approximately {last} in 2025, '
            f'or {multiple} times the original cost.\n'
            '- C02 is the reciprocal of C01 multiplied by 100: every annual basket cost '
            'times its purchasing-power factor equals 100 before rounding.\n'
            '- The chart shows all annual observations on a linear scale with a zero baseline.\n'
            '- This CPI-indexed illustration is not a particular household budget, a literal '
            'unchanged shopping list or a prediction of future prices.\n'
            '- Price changes alone do not establish the cause of inflation.\n'
            f'- {chart.caveat}\n\n{chart.source}\n'
            'https://fred.stlouisfed.org/series/CPIAUCNS\n').encode('utf-8')


def c02_outputs(root: Path = ROOT) -> dict[str, bytes]:
    """Validate the source fingerprint and return C02 artifacts."""
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())['DS01']
    raw = (root / 'data/derived/ds01-cpi-u-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest['derived_sha256']:
        raise ValueError('DS01 chart input SHA-256 mismatch')
    chart = c02_model(load_cpi(raw))
    return {'charts/C02.svg': render_c02_svg(chart), 'charts/C02-notes.md': render_c02_notes(chart)}


def chart_outputs(root: Path = ROOT) -> dict[str, bytes]:
    """Return all chart artifacts for the offline generation/check gate."""
    return c01_outputs(root) | c02_outputs(root)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify generated output without writing')
    args = parser.parse_args()
    outputs = chart_outputs()
    if args.check:
        check_outputs(ROOT, outputs)
        print('C01: PASS')
        print('C02: PASS')
    else:
        for name, content in outputs.items():
            path = ROOT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            print(f'Generated {name}')


if __name__ == '__main__':
    main()
