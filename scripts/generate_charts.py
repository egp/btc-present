"""Offline chart generation; exact source values until display geometry."""
import argparse
import calendar
import csv
import hashlib
import io
import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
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
            '- Contrast the reciprocal bread-price and bread-per-dollar charts (C05A/C05B), '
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


@dataclass(frozen=True)
class SavingsPoint:
    year: int
    source: str
    observations: int
    rate_percent: Fraction
    inflation_percent: Fraction
    real_return_percent: Fraction
    baseline_year: int
    nominal_balance: Fraction
    real_balance: Fraction
    cash_balance: Fraction


@dataclass(frozen=True)
class SavingsChart:
    chart_id: str
    title: str
    y_min: Fraction
    y_max: Fraction
    panels: tuple[tuple[SavingsPoint, ...], ...]
    source: str
    caveat: str


SAVINGS_SEGMENTS = (('HUNT', 1950, 1970, 1949),
                    ('SAVNRNJ', 2010, 2020, 2009),
                    ('SNDR', 2022, 2025, 2021))


def load_savings(raw: bytes) -> tuple[SavingsPoint, ...]:
    """Load and validate the 36 frozen DS02 annual observations."""
    header = ['year', 'source', 'observations', 'rate_percent', 'inflation_percent',
              'real_return_percent', 'baseline_year', 'nominal_balance', 'real_balance', 'cash_balance']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 37 or rows[0] != header:
            raise ValueError('Unexpected DS02 schema or count')
        points = []
        offset = 1
        for source, start, end, baseline in SAVINGS_SEGMENTS:
            nominal = cash = Fraction(100)
            for year in range(start, end + 1):
                row = rows[offset]
                offset += 1
                count = 1 if source == 'HUNT' else 12 if source == 'SNDR' else 53 if year in (2012, 2018) else 52
                if len(row) != 10 or row[:3] != [str(year), source, str(count)] or row[6] != str(baseline):
                    raise ValueError(f'Invalid DS02 coverage: {year}')
                fields = row[3:6] + row[7:10]
                if not all(re.fullmatch(r'-?[0-9]+(?:/[0-9]+)?', v) for v in fields):
                    raise ValueError(f'Invalid DS02 rational: {year}')
                rate, inflation, real_return, balance, real, cash_balance = map(Fraction, fields)
                if rate < 0 or inflation <= -100:
                    raise ValueError(f'Invalid DS02 rate: {year}')
                nominal_factor = 1 + rate / 100
                price_factor = 1 + inflation / 100
                nominal *= nominal_factor
                cash /= price_factor
                if (real_return != 100 * (nominal_factor / price_factor - 1)
                        or balance != nominal or cash_balance != cash or real != nominal * cash / 100):
                    raise ValueError(f'Inconsistent DS02 balances or return: {year}')
                points.append(SavingsPoint(year, source, count, rate, inflation, real_return,
                                           baseline, balance, real, cash_balance))
        return tuple(points)
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS02 annual CSV') from exc


def c03_model(points: tuple[SavingsPoint, ...]) -> SavingsChart:
    """Build separate source panels with a common percent axis."""
    expected = tuple((y, s, b) for s, start, end, b in SAVINGS_SEGMENTS
                     for y in range(start, end + 1))
    if tuple((p.year, p.source, p.baseline_year) for p in points) != expected:
        raise ValueError('Unexpected C03 coverage')
    panels = tuple(tuple(p for p in points if p.source == s) for s, _, _, _ in SAVINGS_SEGMENTS)
    lo, hi = Fraction(-2), Fraction(10)
    if any(not lo <= value <= hi for p in points for value in (p.rate_percent, p.inflation_percent)):
        raise ValueError('C03 values exceed fixed axis')
    return SavingsChart('C03', 'Savings interest versus inflation', lo, hi, panels,
                        'Sources: Hunt Commission; FDIC and BLS CPI-U via FRED (DS01/DS02).',
                        'Missing: 1971–2009 and 2021. Different sources; 2025 CPI uses 11 months.')


def render_c03_svg(chart: SavingsChart) -> bytes:
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Annual savings interest (solid) and CPI inflation (dashed), in percent. '
        'Three independent panels: 1950–1970, 2010–2020, 2022–2025. '
        f'Identical vertical scales, different horizontal scales. {chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, 'Annual rate (%)', 38)
    colors = ('#21618c', '#9b431d')
    shape('line', x1=690, x2=775, y1=142, y2=142, stroke=colors[0], stroke_width=7)
    text(795, 154, 'Savings interest', 38)
    shape('line', x1=1280, x2=1365, y1=142, y2=142, stroke=colors[1],
          stroke_width=7, stroke_dasharray='18 12')
    text(1385, 154, 'Inflation', 38)
    top, bottom = 238, 802
    bounds = ((155, 855), (960, 1405), (1510, 1830))
    headings = ('Hunt Commission', 'FDIC weekly rates', 'FDIC monthly rates')
    ticks = ((1950, 1960, 1970), (2010, 2015, 2020), (2022, 2025))

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    for i, (panel, (left, right), heading, years) in enumerate(zip(chart.panels, bounds, headings, ticks), 1):
        def x(year):
            return Fraction(left) + Fraction(year-panel[0].year, panel[-1].year-panel[0].year)*(right-left)

        text((left+right)//2, 211, heading, 34, text_anchor='middle', font_weight='bold')
        for value in range(-2, 11, 2):
            yy = float(y(Fraction(value)))
            shape('line', x1=left, x2=right, y1=yy, y2=yy,
                  stroke='#718493' if value == 0 else '#d5dfe5', stroke_width=3 if value == 0 else 2)
            if i == 1:
                text(left-20, yy+12, f'{value}%', 32, text_anchor='end')
        shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
        shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
        for year in years:
            xx = float(x(year))
            shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
            text(xx, bottom+55, str(year), 34, text_anchor='middle')
        for field, color in zip(('rate', 'inflation'), colors):
            coords = ' '.join(f'{float(x(p.year)):.3f},{float(y(getattr(p, field+"_percent"))):.3f}' for p in panel)
            attrs = {'stroke_dasharray': '18 12'} if field == 'inflation' else {}
            shape('polyline', id=f'C03-{i}-{field}', points=coords, fill='none', stroke=color,
                  stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
        # All observations have visible markers, especially the short last panel.
        for p in panel:
            shape('circle', cx=float(x(p.year)), cy=float(y(p.rate_percent)), r=5, fill=colors[0])
            shape('circle', cx=float(x(p.year)), cy=float(y(p.inflation_percent)), r=5,
                  fill='#ffffff', stroke=colors[1], stroke_width=3)
    text(90, 912, 'Separate time scales; no observations joined across gaps.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c03_notes(chart: SavingsChart) -> bytes:
    counts = [sum(p.inflation_percent > p.rate_percent for p in panel) for panel in chart.panels]
    return (f'# {chart.chart_id} — Savings interest versus inflation\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: compare quoted nominal savings rates with annual CPI inflation.\n'
            '- The solid line is savings interest; the dashed line is inflation. All three panels '
            'have the same linear vertical scale, but different horizontal time scales.\n'
            f'- Inflation exceeds the quoted savings rate in {counts[0]} of 21 years (1950–1970), '
            f'{counts[1]} of 11 years (2010–2020), and {counts[2]} of 4 years (2022–2025). '
            'Some early years have positive real returns; do not generalize to all years or accounts.\n'
            '- Sources differ: Hunt Commission (insured commercial banks, 1950–1970); '
            'FDIC weekly SAVNRNJ (2010–2020); FDIC monthly SNDR (2022–2025). '
            'No accepted series for 1971–2008, partial 2009 excluded, 2021 excluded for the methodology change.\n'
            '- The rates are representative quoted rates; treating them as annual returns is '
            'illustrative, not a realized account return, before taxes and fees.\n'
            '- Inflation is the change in annual-average CPI-U (CPIAUCNS), not December-to-December '
            'inflation. 2025 CPI average uses 11 months; October is missing.\n'
            '- When inflation exceeds the savings rate, the illustrative real return is negative. '
            'C04 will show cumulative effects separately for each segment, not compound across gaps.\n\n'
            f'{chart.source}\n'
            'https://fraser.stlouisfed.org/files/docs/historical/presidents_commission/hunt_commission_report_1971.pdf#page=155\n'
            'https://fred.stlouisfed.org/series/SAVNRNJ\n'
            'https://fred.stlouisfed.org/series/SNDR\n'
            'https://fred.stlouisfed.org/series/CPIAUCNS\n').encode('utf-8')


def c03_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS02']
    raw = (root / 'data/derived/ds02-savings-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS02 chart input SHA-256 mismatch')
    chart = c03_model(load_savings(raw))
    return {'charts/C03.svg': render_c03_svg(chart), 'charts/C03-notes.md': render_c03_notes(chart)}


@dataclass(frozen=True)
class BalancePoint:
    year: int
    nominal_balance: Fraction
    real_balance: Fraction


@dataclass(frozen=True)
class BalanceChart:
    chart_id: str
    title: str
    y_min: Fraction
    y_max: Fraction
    panels: tuple[tuple[BalancePoint, ...], ...]
    source: str
    caveat: str


def c04_model(points: tuple[SavingsPoint, ...]) -> BalanceChart:
    """Compound independently within each source segment using rational arithmetic."""
    segments = c03_model(points).panels
    panels = []
    lo, hi = Fraction(0), Fraction(200)
    for panel in segments:
        nominal = real = Fraction(100)
        plotted = [BalancePoint(panel[0].baseline_year, nominal, real)]
        for p in panel:
            if (not isinstance(p.rate_percent, Fraction)
                    or not isinstance(p.inflation_percent, Fraction)
                    or p.rate_percent < 0 or p.inflation_percent <= -100):
                raise ValueError(f'Invalid C04 rate: {p.year}')
            nominal *= 1 + p.rate_percent / 100
            real *= (1 + p.rate_percent / 100) / (1 + p.inflation_percent / 100)
            if (p.nominal_balance != nominal or p.real_balance != real
                    or not lo <= nominal <= hi or not lo <= real <= hi):
                raise ValueError(f'Invalid C04 balance: {p.year}')
            plotted.append(BalancePoint(p.year, nominal, real))
        panels.append(tuple(plotted))
    return BalanceChart('C04', 'What happened to $100 in savings?', lo, hi, tuple(panels),
                        'Sources: Hunt Commission; FDIC and BLS CPI-U via FRED (DS01/DS02).',
                        'Illustrative, before taxes/fees; 2025 CPI: 11 months.')


def render_c04_svg(chart: BalanceChart) -> bytes:
    """Draw independent balance panels with a shared zero-based dollar scale."""
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Three independent $100 starting balances. Nominal means bank account balance; '
        'real means purchasing power measured in each starting year’s dollars. '
        'Solid line is nominal; dashed line is real. Separate time scales; no compounding across gaps. '
        + '; '.join(f'{p[0].year}–{p[-1].year}: nominal ${float(p[-1].nominal_balance):.2f}, '
                    f'real ${float(p[-1].real_balance):.2f}' for p in chart.panels)
        + f'. {chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, 'Each period starts at $100', 36)
    colors = ('#21618c', '#9b431d')
    shape('line', x1=620, x2=695, y1=142, y2=142, stroke=colors[0], stroke_width=7)
    text(715, 154, 'Nominal: bank account balance', 36)
    shape('line', x1=1300, x2=1375, y1=142, y2=142, stroke=colors[1],
          stroke_width=7, stroke_dasharray='18 12')
    text(1395, 154, 'Real: purchasing power', 36)
    top, bottom = 238, 802
    bounds = ((175, 840), (950, 1375), (1490, 1830))
    headings = ('1950–1970 savings', '2010–2020 savings', '2022–2025 savings')
    ticks = ((1949, 1960, 1970), (2009, 2015, 2020), (2021, 2025))

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    for i, (panel, (left, right), heading, years) in enumerate(zip(chart.panels, bounds, headings, ticks), 1):
        def x(year):
            return Fraction(left) + Fraction(year-panel[0].year, panel[-1].year-panel[0].year)*(right-left)

        text((left+right)//2, 211, heading, 34, text_anchor='middle', font_weight='bold')
        for value in range(0, 201, 50):
            yy = float(y(Fraction(value)))
            shape('line', x1=left, x2=right, y1=yy, y2=yy,
                  stroke='#718493' if value == 100 else '#d5dfe5', stroke_width=3 if value == 100 else 2)
            if i == 1:
                text(left-20, yy+12, f'${value}', 32, text_anchor='end')
        shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
        shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
        for year in years:
            xx = float(x(year))
            shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
            text(xx, bottom+50, str(year), 34, text_anchor='middle')
        for field, color in zip(('nominal', 'real'), colors):
            coords = ' '.join(f'{float(x(p.year)):.3f},{float(y(getattr(p, field+"_balance"))):.3f}' for p in panel)
            attrs = {'stroke_dasharray': '18 12'} if field == 'real' else {}
            shape('polyline', id=f'C04-{i}-{field}', points=coords, fill='none', stroke=color,
                  stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
            last = getattr(panel[-1], field+'_balance')
            yy = 899 if field == 'nominal' else 942
            text((left+right)//2, yy, f'{field.capitalize()}: ${float(last):.2f}', 34,
                 text_anchor='middle', font_weight='bold')
        for p in (panel[0], panel[-1]):
            shape('circle', cx=float(x(p.year)), cy=float(y(p.nominal_balance)), r=6, fill=colors[0])
            shape('circle', cx=float(x(p.year)), cy=float(y(p.real_balance)), r=6,
                  fill='#ffffff', stroke=colors[1], stroke_width=3)
    text(90, 985, chart.source, 32)
    text(90, 1031, 'Real: starting-year dollars. ' + chart.caveat + ' No compounding across gaps.', 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c04_notes(chart: BalanceChart) -> bytes:
    outcomes = '\n'.join(f'- {panel[0].year} baseline → {panel[-1].year}: '
                         f'bank account balance ${float(panel[-1].nominal_balance):.2f}; '
                         f'purchasing power ${float(panel[-1].real_balance):.2f} in {panel[0].year} dollars.'
                         for panel in chart.panels)
    return (f'# {chart.chart_id} — Nominal and real savings balances\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: distinguish money in an account from what that money can buy.\n'
            '- Nominal balance means the dollar amount on your bank statement. Real balance '
            'means what those dollars can buy, expressed in the purchasing power of the starting year.\n'
            '- Everyday example: deposit $100; one year later the bank statement says $105, '
            'but groceries that cost $100 now cost $110. Your $105 buys only $95.45 worth of '
            'last year’s groceries. You gained dollars but lost purchasing power. This is an '
            'illustrative example, not historical data.\n'
            '- The solid line shows bank account balance (nominal); the dashed line shows '
            'purchasing power (real). Compare each pair with its own $100 starting value. '
            'The real balance is not a second bank account or a withdrawal amount.\n'
            '- Annual interest is reinvested and inflation adjustment compounds using exact rational '
            'arithmetic; round only for display. Each period starts separately, in 1949, 2009 '
            'or 2021 dollars. No compounding across missing 1971–2009 and 2021 rate observations. '
            'The panels have a common dollar axis but different time scales. Baseline points '
            'are illustrative starting balances, not additional rate observations.\n'
            f'{outcomes}\n'
            '- Sources differ: Hunt Commission (1950–1970); FDIC weekly SAVNRNJ (2010–2020); '
            'FDIC monthly SNDR (2022–2025). Representative rates treated as annual returns '
            'are illustrative, not actual individual account returns, before taxes and fees.\n'
            '- Inflation uses annual-average CPI-U (CPIAUCNS); 2025 CPI uses 11 months. '
            'A particular household’s expenses may differ.\n\n'
            f'{chart.source}\n'
            'https://fraser.stlouisfed.org/files/docs/historical/presidents_commission/hunt_commission_report_1971.pdf#page=155\n'
            'https://fred.stlouisfed.org/series/SAVNRNJ\n'
            'https://fred.stlouisfed.org/series/SNDR\n'
            'https://fred.stlouisfed.org/series/CPIAUCNS\n').encode('utf-8')


def c04_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS02']
    raw = (root / 'data/derived/ds02-savings-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS02 chart input SHA-256 mismatch')
    chart = c04_model(load_savings(raw))
    return {'charts/C04.svg': render_c04_svg(chart), 'charts/C04-notes.md': render_c04_notes(chart)}


@dataclass(frozen=True)
class BreadPoint:
    year: int
    source: str
    observations: int
    price_usd_per_pound: Fraction | None
    pounds_per_usd: Fraction | None
    purchasing_power_index: Fraction | None


@dataclass(frozen=True)
class BreadChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    y_label: str
    segments: tuple[tuple[ValuePoint, ...], ...]
    source: str
    caveat: str


def _validate_bread(points: tuple[BreadPoint, ...]) -> None:
    if tuple(p.year for p in points) != tuple(range(1947, 2026)):
        raise ValueError('Unexpected DS03 coverage')
    for p in points:
        if p.year in (1978, 1979):
            expected = ('', 0, None, None, None)
            actual = (p.source, p.observations, p.price_usd_per_pound,
                      p.pounds_per_usd, p.purchasing_power_index)
            if actual != expected:
                raise ValueError(f'Invalid missing DS03 observation: {p.year}')
            continue
        source, count = (('CENSUS_1975_E188', 1) if p.year <= 1970 else
                         ('CENSUS_1978_801', 1) if p.year <= 1977 else
                         ('APU0000702111', 11 if p.year == 2025 else 12))
        values = (p.price_usd_per_pound, p.pounds_per_usd, p.purchasing_power_index)
        if ((p.source, p.observations) != (source, count)
                or not all(isinstance(v, Fraction) and v > 0 for v in values)):
            raise ValueError(f'Invalid DS03 observation: {p.year}')
        price, power, index = values
        if price * power != 1 or index != Fraction(25, 2) * power:
            raise ValueError(f'Inconsistent DS03 reciprocals: {p.year}')
    if points[0].price_usd_per_pound != Fraction(1, 8):
        raise ValueError('Unexpected DS03 baseline')


def load_bread(raw: bytes) -> tuple[BreadPoint, ...]:
    """Load all 79 years and retain the two explicit missing observations."""
    header = ['year', 'source', 'observations', 'price_usd_per_pound',
              'pounds_per_usd', 'purchasing_power_index']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 80 or rows[0] != header:
            raise ValueError('Unexpected DS03 annual CSV schema or count')
        points = []
        for year, row in zip(range(1947, 2026), rows[1:]):
            if len(row) != 6 or row[0] != str(year):
                raise ValueError(f'Invalid DS03 coverage: {year}')
            if year in (1978, 1979):
                if row[1:] != ['', '0', '', '', '']:
                    raise ValueError(f'Invalid missing DS03 row: {year}')
                points.append(BreadPoint(year, '', 0, None, None, None))
                continue
            if (not re.fullmatch(r'[0-9]+', row[2])
                    or not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in row[3:])):
                raise ValueError(f'Invalid DS03 rational: {year}')
            points.append(BreadPoint(year, row[1], int(row[2]), *map(Fraction, row[3:])))
        result = tuple(points)
        _validate_bread(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS03 annual CSV') from exc


def _bread_model(points: tuple[BreadPoint, ...], price: bool) -> BreadChart:
    _validate_bread(points)
    field = 'price_usd_per_pound' if price else 'pounds_per_usd'
    hi = Fraction(5, 2) if price else Fraction(10)
    segments = tuple(tuple(ValuePoint(p.year, p.observations, getattr(p, field))
                           for p in points if start <= p.year <= end)
                     for start, end in ((1947, 1977), (1980, 2025)))
    if any(not 0 < p.value <= hi for segment in segments for p in segment):
        raise ValueError('Bread values exceed fixed axis')
    return BreadChart('C05A' if price else 'C05B',
                      'How much does a pound of white bread cost?' if price else
                      'How much white bread can one dollar buy?',
                      1947, 2025, Fraction(0), hi,
                      'USD per pound' if price else 'Pounds per dollar', segments,
                      'Sources: BLS via Census Bureau (1947–1977) and FRED (1980–2025), DS03.',
                      'No data for 1978–1979; sampling differs across sources; 2025 uses 11 months.')


def c05a_model(points: tuple[BreadPoint, ...]) -> BreadChart:
    return _bread_model(points, True)


def c05b_model(points: tuple[BreadPoint, ...]) -> BreadChart:
    return _bread_model(points, False)


def render_bread_svg(chart: BreadChart) -> bytes:
    price = chart.chart_id == 'C05A'
    first, last = chart.segments[0][0], chart.segments[-1][-1]
    first_label = f'${float(first.value):.3f}' if price else f'{float(first.value):.2f} lb'
    last_label = f'${float(last.value):.3f}' if price else f'{float(last.value):.3f} lb'
    change = (f'{float(last.value / first.value):.1f} times the price' if price else
              f'{float(100 * (1 - last.value / first.value)):.1f}% less bread per dollar')
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        f'{chart.y_label}: {first_label} in 1947; {last_label} in 2025. {change}. '
        f'77 annual observations, two separate line segments. {chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, chart.y_label, 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    shape('rect', x=float(x(Fraction(3955, 2))), y=top,
          width=float(x(Fraction(3959, 2))-x(Fraction(3955, 2))),
          height=bottom-top, fill='#edf0f2')
    for i in range(6):
        value = chart.y_max * Fraction(i, 5)
        yy = float(y(value))
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#d5dfe5', stroke_width=2)
        label = f'${float(value):.2f}' if price else str(int(value))
        text(left-24, yy+12, label, 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1947, 1960, 1980, 2000, 2025):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    for i, segment in enumerate(chart.segments, 1):
        coords = ' '.join(f'{float(x(p.year)):.3f},{float(y(p.value)):.3f}' for p in segment)
        shape('polyline', id=f'{chart.chart_id}-{i}-series', points=coords, fill='none',
              stroke='#21618c', stroke_width=7, stroke_linejoin='round', stroke_linecap='round')
    for p in (first, last):
        shape('circle', cx=float(x(p.year)), cy=float(y(p.value)), r=9, fill='#21618c')
    text(left+18, float(y(first.value))-30, first_label, 46, font_weight='bold')
    text(right-18, float(y(last.value))-28, last_label, 46, font_weight='bold', text_anchor='end')
    text(300 if price else 950, 348, change, 52, font_weight='bold')
    text(90, 912, 'White bread is one familiar good, not the general CPI basket.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_bread_notes(chart: BreadChart) -> bytes:
    return (f'# {chart.chart_id} — {chart.title}\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: relate prices and purchasing power using a familiar physical quantity.\n'
            '- In 1947, a pound of white bread cost $0.125 and one dollar bought 8.00 pounds. '
            'In 2025, a pound cost $1.870 and one dollar bought about 0.535 pounds. '
            'The price was about 15.0 times the 1947 price; bread purchasing power fell about 93.3%.\n'
            '- C05A (USD per pound) and C05B (pounds per USD) are exact reciprocal measures. '
            'Use rational arithmetic before rounding for display; the reciprocal is of the annual mean price.\n'
            '- Both charts use a linear calendar axis and show 77 annual observations. '
            'There are no accepted prices for 1978 and 1979; never interpolate across the gap.\n'
            '- Historical BLS observations are from Census Bureau Historical Statistics 1975, '
            'series E188, p. 213 (1947–1970), and Statistical Abstract 1978, table 801, p. 497 '
            '(1971–1977). Modern monthly BLS APU0000702111 (1980–2025) is averaged by calendar year; '
            '2025 uses 11 months because October is missing. Historical sampling and product definitions '
            'limit comparability. The series is not a homogeneous index.\n'
            '- Bread is one good; prices also reflect production costs, supply and demand. '
            'CPI is the broader price measure (C01/C02); do not attribute the full change to a single cause.\n\n'
            f'{chart.source}\n'
            'https://www.census.gov/library/publications/1975/compendia/hist_stats_colonial-1970.html\n'
            'https://www2.census.gov/library/publications/1978/compendia/statab/99ed/1978-06.pdf#page=62\n'
            'https://fred.stlouisfed.org/series/APU0000702111\n').encode('utf-8')


def c05_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS03']
    raw = (root / 'data/derived/ds03-bread-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS03 chart input SHA-256 mismatch')
    points = load_bread(raw)
    outputs = {}
    for chart in (c05a_model(points), c05b_model(points)):
        outputs[f'charts/{chart.chart_id}.svg'] = render_bread_svg(chart)
        outputs[f'charts/{chart.chart_id}-notes.md'] = render_bread_notes(chart)
    return outputs


@dataclass(frozen=True)
class GoldPoint:
    year: int
    source: str
    usd_per_troy_ounce: Fraction
    pounds_per_troy_ounce: Fraction | None
    purchasing_power_index: Fraction | None


def _validate_gold(points: tuple[GoldPoint, ...]) -> None:
    if tuple(p.year for p in points) != tuple(range(1975, 2025)):
        raise ValueError('Unexpected DS04 coverage')
    baseline = points[0].pounds_per_troy_ounce
    if not isinstance(baseline, Fraction) or baseline <= 0:
        raise ValueError('Invalid DS04 bread baseline')
    for p in points:
        source = 'USGS_DS140' if p.year <= 2022 else 'USGS_MCS2026'
        if (p.source != source or not isinstance(p.usd_per_troy_ounce, Fraction)
                or p.usd_per_troy_ounce <= 0):
            raise ValueError(f'Invalid DS04 price or source: {p.year}')
        if p.year in (1978, 1979):
            if p.pounds_per_troy_ounce is not None or p.purchasing_power_index is not None:
                raise ValueError(f'Unexpected DS04 bread observation: {p.year}')
        elif (not isinstance(p.pounds_per_troy_ounce, Fraction)
                or p.pounds_per_troy_ounce <= 0
                or not isinstance(p.purchasing_power_index, Fraction)
                or p.purchasing_power_index != 100 * p.pounds_per_troy_ounce / baseline):
            raise ValueError(f'Invalid DS04 bread index: {p.year}')


def load_gold(raw: bytes) -> tuple[GoldPoint, ...]:
    """Load exact DS04 annual prices; retain missing bread comparisons only."""
    header = ['year', 'source', 'usd_per_troy_ounce', 'pounds_per_troy_ounce',
              'purchasing_power_index']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 51 or rows[0] != header:
            raise ValueError('Unexpected DS04 annual CSV schema or count')
        points = []
        for year, row in zip(range(1975, 2025), rows[1:]):
            if len(row) != 5 or row[0] != str(year):
                raise ValueError(f'Invalid DS04 coverage: {year}')
            values = row[2:]
            if year in (1978, 1979):
                if values[1:] != ['', '']:
                    raise ValueError(f'Invalid DS04 bread gap: {year}')
                values = values[:1]
            if not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in values):
                raise ValueError(f'Invalid DS04 rational: {year}')
            exact = list(map(Fraction, values))
            if len(exact) == 1:
                exact += [None, None]
            points.append(GoldPoint(year, row[1], *exact))
        result = tuple(points)
        _validate_gold(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS04 annual CSV') from exc


def c06_model(points: tuple[GoldPoint, ...]) -> BasketChart:
    """Build the complete nominal price series; no bread-gap filtering."""
    _validate_gold(points)
    lo, hi = Fraction(100), Fraction(3000)
    if any(not lo <= p.usd_per_troy_ounce <= hi for p in points):
        raise ValueError('Gold prices exceed fixed logarithmic axis')
    return BasketChart('C06', 'Gold price since 1975', 1975, 2024, lo, hi,
                       'Nominal USD per troy ounce (logarithmic scale)',
                       tuple(ValuePoint(p.year, 1, p.usd_per_troy_ounce) for p in points),
                       'Sources: USGS Data Series 140 (1975–2022); MCS 2026 (2023–2024), DS04.',
                       'Annual estimates, not retail prices; preliminary 2025 data excluded.')


def render_c06_svg(chart: BasketChart) -> bytes:
    """Map positive exact prices to logarithmic display geometry."""
    first, last = chart.points[0], chart.points[-1]
    first_label, last_label = (f'${float(p.value):,.2f}' for p in (first, last))
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        f'50 annual nominal gold prices from {first_label} in 1975 to {last_label} in 2024. '
        'Logarithmic vertical scale: equal distances represent equal price ratios. '
        f'{chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, chart.y_label, 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return bottom - math.log(float(value / chart.y_min)) / math.log(float(chart.y_max / chart.y_min)) * (bottom-top)

    for value in (100, 200, 500, 1000, 2000, 3000):
        yy = y(Fraction(value))
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#d5dfe5', stroke_width=2)
        text(left-24, yy+12, f'${value:,}', 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1975, 1985, 1995, 2005, 2015, 2024):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    coords = ' '.join(f'{float(x(p.year)):.3f},{y(p.value):.3f}' for p in chart.points)
    shape('polyline', id='C06-series', points=coords, fill='none', stroke='#21618c',
          stroke_width=7, stroke_linejoin='round', stroke_linecap='round')
    for p in (first, last):
        shape('circle', cx=float(x(p.year)), cy=y(p.value), r=9, fill='#21618c')
    text(left, 211, f'{first.year}: {first_label}', 38, font_weight='bold')
    text(right, 211, f'{last.year}: {last_label}', 38, font_weight='bold', text_anchor='end')
    text(90, 912, 'Equal vertical distances represent equal price ratios (for example, doubling).', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c06_notes(chart: BasketChart) -> bytes:
    first, last = chart.points[0], chart.points[-1]
    return (f'# {chart.chart_id} — Gold price since 1975\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: distinguish the nominal dollar price of gold from its purchasing power.\n'
            f'- Annual price estimates range from ${float(first.value):,.2f} in 1975 '
            f'to ${float(last.value):,.2f} in 2024 at the endpoints (about '
            f'{float(last.value / first.value):.1f} times the starting price). '
            'The intervening series includes substantial declines; it is not a promise of returns.\n'
            '- The logarithmic axis shows equal price ratios as equal vertical distances. '
            'For example, $100 to $200 occupies the same distance as $1,000 to $2,000. '
            'Zero cannot be shown on a logarithmic scale.\n'
            '- The series begins in 1975, the first full calendar year after the removal of '
            'US restrictions on private gold ownership. All 50 annual prices are retained, '
            'including 1978 and 1979; only the bread comparison is missing those years.\n'
            '- USGS Data Series 140 covers 1975–2022: nominal unit-value estimates '
            'converted from USD per metric ton to USD per troy ounce with exact rational arithmetic. '
            'Mineral Commodity Summaries 2026 supplies the 2023 and 2024 annual prices. '
            'Preliminary 2025 data are excluded. One troy ounce is 31.1034768 grams.\n'
            '- These are annual estimates, not retail transaction prices; premiums, spreads, '
            'storage costs and taxes are not included. Gold prices are not a consumer price index. '
            'C07 compares purchasing power in bread over the common observation period.\n\n'
            f'{chart.source}\n'
            'https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140\n'
            'https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-gold.pdf\n').encode('utf-8')


def c06_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS04']
    raw = (root / 'data/derived/ds04-gold-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS04 chart input SHA-256 mismatch')
    chart = c06_model(load_gold(raw))
    return {'charts/C06.svg': render_c06_svg(chart), 'charts/C06-notes.md': render_c06_notes(chart)}


@dataclass(frozen=True)
class ComparisonPoint:
    year: int
    usd_index: Fraction
    gold_index: Fraction


@dataclass(frozen=True)
class ComparisonChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    segments: tuple[tuple[ComparisonPoint, ...], ...]
    source: str
    caveat: str


def c07_model(bread: tuple[BreadPoint, ...], gold: tuple[GoldPoint, ...]) -> ComparisonChart:
    """Join the two frozen series and compare relative bread purchasing power."""
    _validate_bread(bread)
    _validate_gold(gold)
    by_year = {p.year: p for p in bread}
    baseline = by_year[1975].price_usd_per_pound
    gold_baseline = gold[0].usd_per_troy_ounce
    lo, hi = Fraction(10), Fraction(500)
    segments = []
    current = []
    for g in gold:
        b = by_year[g.year].price_usd_per_pound
        if b is None:
            if current:
                segments.append(tuple(current))
                current = []
            continue
        usd = 100 * baseline / b
        gold_index = usd * g.usd_per_troy_ounce / gold_baseline
        if (g.pounds_per_troy_ounce != g.usd_per_troy_ounce / b
                or g.purchasing_power_index != gold_index):
            raise ValueError(f'Inconsistent DS03/DS04 join: {g.year}')
        if not (lo <= usd <= hi and lo <= gold_index <= hi):
            raise ValueError(f'C07 index exceeds fixed logarithmic axis: {g.year}')
        current.append(ComparisonPoint(g.year, usd, gold_index))
    if current:
        segments.append(tuple(current))
    return ComparisonChart('C07', 'Bread purchasing power: dollar versus gold',
                           1975, 2024, lo, hi, tuple(segments),
                           'Sources: BLS via Census Bureau and FRED; USGS DS140 and MCS 2026 (DS03/DS04).',
                           'No bread data for 1978–1979; sampling differs; gold estimates are not retail prices.')


def render_c07_svg(chart: ComparisonChart) -> bytes:
    """Render two indexed series on one log axis, breaking both at the bread gap."""
    last = chart.segments[-1][-1]
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Bread purchasable with one dollar or one troy ounce of gold, each indexed to its own '
        '1975 value of 100. Solid line is dollar; dashed line is gold. Shared logarithmic axis; '
        '48 annual observations per series, with neither line crossing 1978–1979. '
        f'In 2024, dollar index {float(last.usd_index):.1f}, gold index {float(last.gold_index):.1f}. '
        f'{chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, '1975 = 100 (logarithmic scale)', 38)
    colors = {'usd': '#21618c', 'gold': '#9b6415'}
    shape('line', x1=900, x2=985, y1=142, y2=142, stroke=colors['usd'], stroke_width=7)
    text(1005, 154, 'US dollar', 38)
    shape('line', x1=1330, x2=1415, y1=142, y2=142, stroke=colors['gold'],
          stroke_width=7, stroke_dasharray='18 12')
    text(1435, 154, 'Gold', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return bottom - math.log(float(value / chart.y_min)) / math.log(float(chart.y_max / chart.y_min)) * (bottom-top)

    shape('rect', x=float(x(Fraction(3955, 2))), y=top,
          width=float(x(Fraction(3959, 2))-x(Fraction(3955, 2))),
          height=bottom-top, fill='#edf0f2')
    for value in (10, 20, 50, 100, 200, 500):
        yy = y(Fraction(value))
        shape('line', x1=left, x2=right, y1=yy, y2=yy,
              stroke='#718493' if value == 100 else '#d5dfe5', stroke_width=3 if value == 100 else 2)
        text(left-24, yy+12, str(value), 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1975, 1985, 1995, 2005, 2015, 2024):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    for i, segment in enumerate(chart.segments, 1):
        for field, color in colors.items():
            coords = ' '.join(f'{float(x(p.year)):.3f},{y(getattr(p, field+"_index")):.3f}' for p in segment)
            attrs = {'stroke_dasharray': '18 12'} if field == 'gold' else {}
            shape('polyline', id=f'C07-{i}-{field}', points=coords, fill='none', stroke=color,
                  stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
    for field, color in colors.items():
        value = getattr(last, field+'_index')
        shape('circle', cx=float(x(last.year)), cy=y(value), r=9, fill=color)
        text(right+22, y(value)+12, f'{float(value):.1f}', 38, font_weight='bold')
    text(90, 912, '100 = starting purchasing power; equal vertical distances mean equal ratios.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c07_notes(chart: ComparisonChart) -> bytes:
    last = chart.segments[-1][-1]
    return (f'# {chart.chart_id} — Bread purchasing power: dollar versus gold\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: compare changes in what a dollar and a troy ounce of gold can buy, '
            'using one familiar good: white bread.\n'
            '- Set each asset’s own 1975 bread purchasing power to 100. This does not mean '
            'a dollar and a troy ounce bought equal amounts of bread in 1975.\n'
            f'- In 2024 the US dollar index is {float(last.usd_index):.1f} and the gold index is '
            f'{float(last.gold_index):.1f}: the dollar buys about 18% as much bread as in 1975, '
            'while a troy ounce of gold buys about 2.7 times as much. Gold’s purchasing power '
            'also fluctuates substantially between the endpoints.\n'
            '- USD index = 100 × 1975 bread price / annual bread price. Gold index = USD index '
            '× annual gold price / 1975 gold price. Join annual observations by year and use '
            'exact rational arithmetic until display. These are ratios of annual prices, not '
            'averages of daily purchasing power.\n'
            '- The solid dollar line and dashed gold line share a logarithmic axis: '
            'equal vertical distances represent equal proportional changes, not equal index-point changes.\n'
            '- 48 observations for each asset, 1975–2024. Both lines break at 1978–1979 '
            'because bread prices are missing even though gold prices exist. 1975 is the first '
            'full calendar year after removal of US restrictions on private gold ownership; '
            'preliminary 2025 gold data are excluded.\n'
            '- Bread sources: historical Census Bureau compilations of BLS prices (1975–1977); '
            'BLS APU0000702111 via FRED (1980–2024). Historical sampling comparability is limited. '
            'Gold sources: USGS Data Series 140 annual nominal unit-value estimates (1975–2022), '
            'and Mineral Commodity Summaries 2026 (2023–2024). Not retail transaction prices; '
            'premiums, spreads, storage costs and taxes are not included.\n'
            '- Bread is one commodity, not the CPI basket. Relative outcomes are sensitive to '
            'the chosen commodity and baseline; this historical comparison is not a forecast '
            'or investment recommendation.\n\n'
            f'{chart.source}\n'
            'https://www2.census.gov/library/publications/1978/compendia/statab/99ed/1978-06.pdf#page=62\n'
            'https://fred.stlouisfed.org/series/APU0000702111\n'
            'https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140\n'
            'https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-gold.pdf\n').encode('utf-8')


def c07_outputs(root: Path = ROOT) -> dict[str, bytes]:
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())
    bread = (root / 'data/derived/ds03-bread-annual.csv').read_bytes()
    gold = (root / 'data/derived/ds04-gold-annual.csv').read_bytes()
    bread_digest = hashlib.sha256(bread).hexdigest()
    if (bread_digest != manifest['DS03']['derived_sha256']
            or bread_digest != manifest['DS04']['bread_sha256']
            or hashlib.sha256(gold).hexdigest() != manifest['DS04']['derived_sha256']):
        raise ValueError('C07 chart input SHA-256 mismatch')
    chart = c07_model(load_bread(bread), load_gold(gold))
    return {'charts/C07.svg': render_c07_svg(chart), 'charts/C07-notes.md': render_c07_notes(chart)}


@dataclass(frozen=True)
class BitcoinPoint:
    year: int
    observations: int
    complete: bool
    usd_per_btc: Fraction
    sats_per_usd: Fraction
    pounds_per_btc: Fraction | None


@dataclass(frozen=True)
class BitcoinRateChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    quote_date: str
    quote_sats_per_usd: Fraction
    partial: BitcoinPoint
    points: tuple[BitcoinPoint, ...]
    source: str
    caveat: str


def _validate_bitcoin(points: tuple[BitcoinPoint, ...]) -> None:
    if tuple(p.year for p in points) != tuple(range(2010, 2026)):
        raise ValueError('Unexpected DS05 annual coverage')
    for p in points:
        complete = p.year != 2010
        count = 365 + calendar.isleap(p.year) if complete else 167
        if p.complete is not complete or p.observations != count:
            raise ValueError(f'Invalid DS05 coverage: {p.year}')
        if (not isinstance(p.usd_per_btc, Fraction) or p.usd_per_btc <= 0
                or not isinstance(p.sats_per_usd, Fraction) or p.sats_per_usd <= 0
                or p.usd_per_btc * p.sats_per_usd != 100_000_000):
            raise ValueError(f'Invalid DS05 reciprocal: {p.year}')
        if complete:
            if not isinstance(p.pounds_per_btc, Fraction) or p.pounds_per_btc <= 0:
                raise ValueError(f'Invalid DS05 bread comparison: {p.year}')
        elif p.pounds_per_btc is not None:
            raise ValueError('Unexpected partial-year bread comparison')


def load_bitcoin(raw: bytes) -> tuple[BitcoinPoint, ...]:
    """Validate the frozen annual exchange rates without inventing a 2009 observation."""
    header = ['year', 'observations', 'complete', 'usd_per_btc', 'sats_per_usd', 'pounds_per_btc']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 17 or rows[0] != header:
            raise ValueError('Unexpected DS05 annual CSV schema or count')
        points = []
        for year, row in zip(range(2010, 2026), rows[1:]):
            complete = year != 2010
            count = 365 + calendar.isleap(year) if complete else 167
            if len(row) != 6 or row[:3] != [str(year), str(count), str(complete)]:
                raise ValueError(f'Invalid DS05 coverage: {year}')
            values = row[3:] if complete else row[3:5]
            if (not complete and row[5] != '') or not all(
                    re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in values):
                raise ValueError(f'Invalid DS05 rational: {year}')
            exact = list(map(Fraction, values))
            if not complete:
                exact.append(None)
            points.append(BitcoinPoint(year, count, complete, *exact))
        result = tuple(points)
        _validate_bitcoin(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS05 annual CSV') from exc


def c08_model(points: tuple[BitcoinPoint, ...]) -> BitcoinRateChart:
    """Keep the dated quotation, partial year and full-year series distinct."""
    _validate_bitcoin(points)
    quote = Fraction(130903, 100) * 100_000_000
    lo, hi = Fraction(100), Fraction(10**12)
    if not all(lo <= v <= hi for v in (quote, *(p.sats_per_usd for p in points))):
        raise ValueError('C08 values exceed fixed logarithmic axis')
    return BitcoinRateChart('C08', 'How many satoshis can one dollar buy?', 2009, 2025,
                            lo, hi, '2009-10-05', quote, points[0], points[1:],
                            'Data: Coin Metrics PriceUSD (DS05), CC BY-NC 4.0; annual means, reciprocals.',
                            '2009 New Liberty Standard cost quote; 2010 partial (167 days); early markets thin.')


def render_c08_svg(chart: BitcoinRateChart) -> bytes:
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    last = chart.points[-1]
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Satoshis per US dollar on a logarithmic scale. An isolated 2009 New Liberty Standard '
        'electricity-cost quotation, an isolated 2010 partial-year observation, then 15 complete '
        'annual observations from 2011 through 2025. The last value is '
        f'{float(last.sats_per_usd):,.0f} satoshis per dollar. {chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, 'Satoshis per US dollar (logarithmic scale)', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return bottom - math.log(float(value / chart.y_min)) / math.log(float(chart.y_max / chart.y_min)) * (bottom-top)

    for value, label in ((100, '100'), (10**4, '10 thousand'), (10**6, '1 million'),
                         (10**8, '100 million'), (10**10, '10 billion'), (10**12, '1 trillion')):
        yy = y(Fraction(value))
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#d5dfe5', stroke_width=2)
        text(left-24, yy+12, label, 32, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (2009, 2011, 2015, 2020, 2025):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    coords = ' '.join(f'{float(x(p.year)):.3f},{y(p.sats_per_usd):.3f}' for p in chart.points)
    shape('polyline', id='C08-series', points=coords, fill='none', stroke='#21618c',
          stroke_width=7, stroke_linejoin='round', stroke_linecap='round')
    shape('circle', id='C08-quote', cx=float(x(2009)), cy=y(chart.quote_sats_per_usd),
          r=11, fill='#9b431d')
    shape('circle', id='C08-partial', cx=float(x(2010)), cy=y(chart.partial.sats_per_usd),
          r=11, fill='#ffffff', stroke='#21618c', stroke_width=5)
    text(float(x(2009))+30, y(chart.quote_sats_per_usd)-15,
         '2009 quote: 130.9 billion', 38, font_weight='bold')
    text(float(x(2010))+30, y(chart.partial.sats_per_usd)-15,
         f'2010 partial: {float(chart.partial.sats_per_usd)/1e6:.1f} million', 34)
    shape('circle', cx=float(x(last.year)), cy=y(last.sats_per_usd), r=9, fill='#21618c')
    text(right-16, y(last.sats_per_usd)-65, f'2025: {float(last.sats_per_usd):,.0f}', 42,
         text_anchor='end', font_weight='bold')
    text(90, 912, '2011–2025 line: complete annual observations; equal distances mean equal ratios.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c08_notes(chart: BitcoinRateChart) -> bytes:
    first, last = chart.points[0], chart.points[-1]
    return (f'# {chart.chart_id} — Satoshis per US dollar\n\n'
            'Placement: Part I, I.7. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: show the historical bitcoin/dollar exchange rate in smaller bitcoin units. '
            'One bitcoin equals 100,000,000 satoshis. A lower number of satoshis per dollar '
            'means a dollar buys less bitcoin, not necessarily less of everything.\n'
            '- On 2009-10-05 New Liberty Standard quoted 1,309.03 BTC per USD, equivalent to '
            '130,903,000,000 satoshis per dollar, using estimated electricity costs. '
            'The original archived page was not directly verified; the dated quotation is '
            'corroborated by the historical sources below. This is a single published quote, '
            'not an annual market observation or evidence of a completed trade at that rate.\n'
            '- Coin Metrics daily UTC PriceUSD begins 2010-07-18 in DS05. The 2010 partial '
            f'year has 167 observations ({float(chart.partial.sats_per_usd):,.0f} sats/USD); '
            'the complete annual series starts in 2011. The early markets were thin; '
            'the two early markers are not joined to each other or to the complete series.\n'
            f'- The complete series runs from {float(first.sats_per_usd):,.0f} sats/USD in 2011 '
            f'to {float(last.sats_per_usd):,.0f} in 2025. Use exact rational arithmetic: '
            '100,000,000 divided by the annual mean USD/BTC price, not the annual mean '
            'of daily reciprocal prices. Round only for display.\n'
            '- The logarithmic scale uses equal vertical distances for equal price ratios; '
            'zero is not representable. Years, not exact dates, determine horizontal positions.\n'
            '- This is an exchange rate, not general consumer purchasing power or a forecast. '
            'Trading fees, spreads and taxes are not included. C09 compares bread purchasing power.\n\n'
            'Sources and rights:\n\n'
            '- New Liberty Standard quotation, historical account: '
            'https://atlasofmoney.org/entry/sl-bitcoin-s-first-exchange-rate-new-libert\n'
            '- Corroboration: https://bitcoin-research.jp/en/new-liberty-standard-first-bitcoin-price/\n'
            '- Coin Metrics Community API, PriceUSD, retained DS05: https://coinmetrics.io/\n'
            '- Coin Metrics data licensed CC BY-NC 4.0: https://creativecommons.org/licenses/by-nc/4.0/\n'
            '- Modifications: daily prices averaged by calendar year, reciprocal converted to '
            'satoshis per dollar; chart visualization and isolated historical quotation added. '
            'The quotation is not part of the Coin Metrics series.\n').encode('utf-8')


def c08_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS05']
    name = 'data/derived/ds05-bitcoin-annual.csv'
    raw = (root / name).read_bytes()
    expected = next(o['sha256'] for o in ds['outputs'] if o['path'] == name)
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('DS05 chart input SHA-256 mismatch')
    chart = c08_model(load_bitcoin(raw))
    return {'charts/C08.svg': render_c08_svg(chart), 'charts/C08-notes.md': render_c08_notes(chart)}


@dataclass(frozen=True)
class ThreeAssetPoint:
    year: int
    usd_index: Fraction
    gold_index: Fraction
    btc_index: Fraction


@dataclass(frozen=True)
class ThreeAssetChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    points: tuple[ThreeAssetPoint, ...]
    source: str
    caveat: str


def _validate_common(points: tuple[ThreeAssetPoint, ...]) -> None:
    if tuple(p.year for p in points) != tuple(range(2011, 2025)):
        raise ValueError('Unexpected DS05 common comparison coverage')
    for p in points:
        values = (p.usd_index, p.gold_index, p.btc_index)
        if not all(isinstance(v, Fraction) and v > 0 for v in values):
            raise ValueError(f'Invalid comparison index: {p.year}')
        if p.year == 2011 and values != (Fraction(100),) * 3:
            raise ValueError('Invalid 2011 comparison baseline')


def load_common_comparison(raw: bytes) -> tuple[ThreeAssetPoint, ...]:
    """Load the frozen exact common-period indices."""
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 15 or rows[0] != ['year', 'usd_index', 'gold_index', 'btc_index']:
            raise ValueError('Unexpected DS05 common comparison schema or count')
        points = []
        for year, row in zip(range(2011, 2025), rows[1:]):
            if len(row) != 4 or row[0] != str(year):
                raise ValueError(f'Invalid comparison year: {year}')
            if not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in row[1:]):
                raise ValueError(f'Invalid comparison rational: {year}')
            points.append(ThreeAssetPoint(year, *map(Fraction, row[1:])))
        result = tuple(points)
        _validate_common(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS05 common comparison CSV') from exc


def c09_model(bread: tuple[BreadPoint, ...], gold: tuple[GoldPoint, ...],
              btc: tuple[BitcoinPoint, ...], common: tuple[ThreeAssetPoint, ...]) -> ThreeAssetChart:
    """Recalculate every common index from the exact annual source prices."""
    _validate_bread(bread)
    _validate_gold(gold)
    _validate_bitcoin(btc)
    _validate_common(common)
    b = {p.year: p for p in bread}
    g = {p.year: p for p in gold}
    t = {p.year: p for p in btc}
    lo, hi = Fraction(10), Fraction(10**6)
    for p in common:
        year = p.year
        price = b[year].price_usd_per_pound
        gold_price = g[year].usd_per_troy_ounce
        btc_price = t[year].usd_per_btc
        if (g[year].pounds_per_troy_ounce != gold_price / price
                or t[year].pounds_per_btc != btc_price / price):
            raise ValueError(f'Inconsistent bread purchasing power: {year}')
        usd = 100 * b[2011].price_usd_per_pound / price
        expected = (usd, usd * gold_price / g[2011].usd_per_troy_ounce,
                    usd * btc_price / t[2011].usd_per_btc)
        if (p.usd_index, p.gold_index, p.btc_index) != expected:
            raise ValueError(f'Inconsistent common comparison index: {year}')
        if not all(lo <= value <= hi for value in expected):
            raise ValueError(f'C09 values exceed fixed logarithmic axis: {year}')
    return ThreeAssetChart('C09', 'Bread purchasing power: dollar, gold and Bitcoin',
                           2011, 2024, lo, hi, common,
                           'Sources: BLS, USGS, Coin Metrics (DS03–05); Coin Metrics CC BY-NC 4.0.',
                           'Annual price ratios; one commodity, not CPI. Preliminary 2025 gold excluded.')


def render_c09_svg(chart: ThreeAssetChart) -> bytes:
    last = chart.points[-1]
    labels = (f'{float(last.usd_index):.1f}', f'{float(last.gold_index):.1f}',
              f'{float(last.btc_index):,.0f}')
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Fourteen annual observations per asset, 2011–2024, each normalized to 100 in 2011. '
        'Shared logarithmic scale. Dollar solid, gold dashed, Bitcoin dot-dash. '
        f'2024 indices: dollar {labels[0]}, gold {labels[1]}, Bitcoin {labels[2]}. '
        f'{chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, 'Purchasing-power index (2011 = 100; logarithmic scale)', 38)
    styles = (('usd', 'Dollar', '#21618c', ''), ('gold', 'Gold', '#94651a', '20 12'),
              ('btc', 'Bitcoin', '#9b431d', '24 10 5 10'))
    text(90, 211, '2024:', 36, font_weight='bold')
    for (field, name, color, dash), label, start in zip(styles, labels, (250, 750, 1220)):
        attrs = {'stroke_dasharray': dash} if dash else {}
        shape('line', x1=start, x2=start+85, y1=198, y2=198, stroke=color, stroke_width=7, **attrs)
        text(start+105, 211, f'{name}: {label}', 36, font_weight='bold')
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return bottom - math.log(float(value / chart.y_min)) / math.log(float(chart.y_max / chart.y_min)) * (bottom-top)

    for value in (10, 100, 1000, 10000, 100000, 1000000):
        yy = y(Fraction(value))
        shape('line', x1=left, x2=right, y1=yy, y2=yy,
              stroke='#718493' if value == 100 else '#d5dfe5', stroke_width=3 if value == 100 else 2)
        text(left-24, yy+12, f'{value:,}', 32, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (2011, 2014, 2017, 2020, 2024):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 36, text_anchor='middle')
    for field, _, color, dash in styles:
        coords = ' '.join(f'{float(x(p.year)):.3f},{y(getattr(p, field+"_index")):.3f}' for p in chart.points)
        attrs = {'stroke_dasharray': dash} if dash else {}
        shape('polyline', id=f'C09-{field}', points=coords, fill='none', stroke=color,
              stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
        shape('circle', cx=float(x(last.year)), cy=y(getattr(last, field+'_index')), r=8, fill=color)
    text(90, 912, '100 = starting purchasing power; equal vertical distances mean equal ratios.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c09_notes(chart: ThreeAssetChart) -> bytes:
    last = chart.points[-1]
    return (f'# {chart.chart_id} — Bread purchasing power: dollar, gold and Bitcoin\n\n'
            'Placement: Part I, I.7. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: compare changes in the amount of white bread purchasable with one dollar, '
            'one troy ounce of gold and one bitcoin. Set each asset’s own 2011 purchasing power '
            'to 100; equal baseline indices do not mean equal starting amounts of bread.\n'
            f'- In 2024 the dollar index is {float(last.usd_index):.2f}, gold '
            f'{float(last.gold_index):.2f}, and Bitcoin {float(last.btc_index):,.2f}. '
            f'The dollar buys {float(last.usd_index):.1f}% as much bread as at the baseline; '
            f'gold buys {float(last.gold_index / 100):.2f} times as much and Bitcoin '
            f'{float(last.btc_index / 100):,.0f} times as much. These are historical endpoint '
            'comparisons, not a forecast. Bitcoin also experienced large declines and early thin markets.\n'
            '- The common logarithmic axis uses equal vertical distances for equal ratios. '
            'The dollar and gold lines are compressed by Bitcoin’s much larger range; use C07 '
            'for more detail about those two assets (different 1975 baseline and period).\n'
            '- USD index = 100 × 2011 bread price / annual bread price. Gold and BTC indices '
            'multiply that index by the corresponding annual asset price / its 2011 price. '
            'Join by year, independently verify retained common indices, and use exact rational arithmetic '
            'until display. Ratios of annual mean prices are not averages of daily purchasing power.\n'
            '- 14 matched annual observations from 2011 through 2024. Exclude 2010 partial Bitcoin '
            'coverage and the separate 2009 cost quotation. Exclude 2025 because preliminary gold '
            'data are not accepted into DS04.\n'
            '- White bread is one commodity, not a general CPI basket. Outcomes depend on the '
            'selected period, baseline and commodity; annual averages obscure within-year volatility. '
            'USGS unit-value estimates are not retail prices. Trading fees, spreads, storage costs '
            'and taxes are not included.\n\n'
            'Sources and rights:\n\n'
            '- BLS white bread prices via FRED, DS03: https://fred.stlouisfed.org/series/APU0000702111\n'
            '- USGS DS04 Data Series 140: https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140\n'
            '- USGS Mineral Commodity Summaries 2026: https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-gold.pdf\n'
            '- Coin Metrics Community API, PriceUSD, DS05: https://coinmetrics.io/\n'
            '- Coin Metrics data licensed CC BY-NC 4.0: https://creativecommons.org/licenses/by-nc/4.0/\n'
            '- Modifications: annual means of daily Bitcoin prices, annual bread price ratios, '
            'common-period normalization to 2011 = 100 and chart visualization.\n').encode('utf-8')


def c09_outputs(root: Path = ROOT) -> dict[str, bytes]:
    manifest = json.loads((root / 'data/MANIFEST.json').read_text())
    ds = manifest['DS05']
    names = tuple('data/derived/' + name for name in (
        'ds03-bread-annual.csv', 'ds04-gold-annual.csv',
        'ds05-bitcoin-annual.csv', 'ds05-common-comparison.csv'))
    bread, gold, btc, common = ((root / name).read_bytes() for name in names)
    hashes = [hashlib.sha256(raw).hexdigest() for raw in (bread, gold, btc, common)]
    if (hashes[:2] != [manifest['DS03']['derived_sha256'], manifest['DS04']['derived_sha256']]
            or hashes[:2] != [ds['bread_sha256'], ds['gold_sha256']]
            or hashes[2:] != [next(o['sha256'] for o in ds['outputs'] if o['path'] == name)
                              for name in names[2:]]):
        raise ValueError('C09 chart input SHA-256 mismatch')
    chart = c09_model(load_bread(bread), load_gold(gold), load_bitcoin(btc), load_common_comparison(common))
    return {'charts/C09.svg': render_c09_svg(chart), 'charts/C09-notes.md': render_c09_notes(chart)}


@dataclass(frozen=True)
class IssuanceEra:
    era: int
    start_height: int
    end_height: int | None
    subsidy_sats: int
    era_subsidy_sats: int
    cumulative_subsidy_sats: int
    cumulative_excluding_genesis_sats: int
    nominal_elapsed_days_at_start: Fraction


@dataclass(frozen=True)
class SubsidyStepPoint:
    height: int
    subsidy_btc: Fraction


@dataclass(frozen=True)
class SubsidyChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    eras: tuple[IssuanceEra, ...]
    points: tuple[SubsidyStepPoint, ...]
    source: str
    caveat: str


ISSUANCE_INTERVAL = 210_000
ISSUANCE_INITIAL = 5_000_000_000


def _validate_issuance(eras: tuple[IssuanceEra, ...]) -> None:
    if len(eras) != 34:
        raise ValueError('Unexpected DS06 era count')
    total = 0
    for i, era in enumerate(eras):
        start = i * ISSUANCE_INTERVAL
        subsidy = ISSUANCE_INITIAL >> i
        era_total = subsidy * ISSUANCE_INTERVAL
        total += era_total
        expected = IssuanceEra(i, start, start + ISSUANCE_INTERVAL - 1 if i < 33 else None,
                               subsidy, era_total, total, total - ISSUANCE_INITIAL,
                               Fraction(start, 144))
        integers = (era.era, era.start_height, era.subsidy_sats, era.era_subsidy_sats,
                    era.cumulative_subsidy_sats, era.cumulative_excluding_genesis_sats)
        if (any(type(v) is not int for v in integers)
                or (era.end_height is not None and type(era.end_height) is not int)
                or not isinstance(era.nominal_elapsed_days_at_start, Fraction)
                or era != expected):
            raise ValueError(f'Inconsistent DS06 era: {i}')


def load_issuance(raw: bytes) -> tuple[IssuanceEra, ...]:
    """Load and independently validate the complete frozen issuance schedule."""
    header = ['era', 'start_height', 'end_height', 'subsidy_sats', 'era_subsidy_sats',
              'cumulative_subsidy_sats', 'cumulative_excluding_genesis_sats',
              'nominal_elapsed_days_at_start']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 35 or rows[0] != header:
            raise ValueError('Unexpected DS06 CSV schema or count')
        eras = []
        for i, row in enumerate(rows[1:]):
            if len(row) != 8 or (row[2] == '') != (i == 33):
                raise ValueError(f'Invalid DS06 coverage: {i}')
            fields = row[:2] + (row[2:3] if i < 33 else []) + row[3:7]
            if (not all(re.fullmatch(r'[0-9]+', v) for v in fields)
                    or not re.fullmatch(r'[0-9]+(?:/[0-9]+)?', row[7])):
                raise ValueError(f'Invalid DS06 integer or rational: {i}')
            eras.append(IssuanceEra(int(row[0]), int(row[1]), int(row[2]) if row[2] else None,
                                    *map(int, row[3:7]), Fraction(row[7])))
        result = tuple(eras)
        _validate_issuance(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS06 CSV') from exc


def c10_model(eras: tuple[IssuanceEra, ...]) -> SubsidyChart:
    """Exact horizontal steps with vertical transitions at halving boundaries."""
    _validate_issuance(eras)
    points = tuple(SubsidyStepPoint(height, Fraction(era.subsidy_sats, 100_000_000))
                   for era in eras
                   for height in (era.start_height, era.start_height + ISSUANCE_INTERVAL))
    return SubsidyChart('C10', 'Bitcoin block subsidy: the halving schedule',
                        0, 7_140_000, Fraction(0), Fraction(50), eras, points,
                        'Source: Bitcoin mainnet consensus rules; independently calculated (DS06).',
                        'Tiny positive subsidies fall below linear display resolution; fees are separate.')


def render_c10_svg(chart: SubsidyChart) -> bytes:
    """Render the 2009–2050 window of the complete exact-height subsidy schedule."""
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Scheduled new bitcoin per block, starting at 50 BTC, halved every 210,000 blocks '
        'with integer satoshi truncation. There are 33 positive-subsidy eras. '
        'The last positive subsidy is 1 satoshi; zero starts at block 6,930,000 and continues '
        f'indefinitely. The bottom calendar axis is approximate, anchored at 2009-01-03 '
        f'with 144 blocks per day, not actual historical dates. Display ends at 2050-01-01; the full schedule remains in the model. {chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, 'New bitcoin per block (BTC)', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    origin = date(2009, 1, 3)
    display_end = (date(2050, 1, 1) - origin).days * 144

    def x(height):
        return Fraction(left) + Fraction(height, display_end)*(right-left)

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    for value in range(0, 51, 10):
        yy = float(y(Fraction(value)))
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#d5dfe5', stroke_width=2)
        text(left-24, yy+12, str(value), 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    # Exact heights on top; nominal dates below. Both axes use the same map.
    text(right, 154, 'Block height (millions)', 34, text_anchor='end')
    shape('line', x1=left, x2=right, y1=top, y2=top, stroke='#172b3a', stroke_width=3)
    heights = ET.SubElement(root, 'g', id='C10-height-axis')
    for height in range(0, display_end + 1, 250_000):
        xx = f'{float(x(height)):.3f}'
        ET.SubElement(heights, 'line', {'x1': xx, 'x2': xx, 'y1': str(top-12),
                                        'y2': str(top), 'stroke': '#172b3a', 'stroke-width': '3'})
        ET.SubElement(heights, 'text', {'x': xx, 'y': str(top-24), 'font-size': '34',
                                        'font-family': 'Arial, sans-serif', 'fill': '#172b3a',
                                        'text-anchor': 'middle'}).text = f'{height / 1_000_000:g}'
    calendar_label = 'Approximate calendar year (10 min/block)'
    axis = ET.SubElement(root, 'g', id='C10-calendar-axis')
    ET.SubElement(axis, 'title').text = calendar_label
    for year in (2009, 2015, 2020, 2025, 2030, 2035, 2040, 2045, 2050):
        height = 0 if year == 2009 else (date(year, 1, 1) - origin).days * 144
        xx = f'{float(x(height)):.3f}'
        ET.SubElement(axis, 'line', {'x1': xx, 'x2': xx, 'y1': str(bottom),
                                     'y2': str(bottom+12), 'stroke': '#172b3a', 'stroke-width': '3'})
        ET.SubElement(axis, 'text', {'x': xx, 'y': str(bottom+54), 'font-size': '34',
                                     'font-family': 'Arial, sans-serif', 'fill': '#172b3a',
                                     'text-anchor': 'middle'}).text = str(year)
    # Clip the displayed data at the requested endpoint, not the exact model.
    visible = tuple(p for p in chart.points if p.height <= display_end)
    if visible[-1].height != display_end:
        visible += (SubsidyStepPoint(display_end, visible[-1].subsidy_btc),)
    coords = ' '.join(f'{float(x(p.height)):.3f},{float(y(p.subsidy_btc)):.3f}' for p in visible)
    shape('polyline', id='C10-series', points=coords, fill='none', stroke='#21618c',
          stroke_width=7, stroke_linejoin='round', stroke_linecap='round')
    text(985, 900, calendar_label, 36, text_anchor='middle')
    shape('rect', x=645, y=270, width=1080, height=270, fill='#ffffff')
    text(665, 325, 'Halves every 210,000 blocks', 46, font_weight='bold')
    text(665, 385, '50 → 25 → 12.5 → 6.25 → 3.125 BTC', 38)
    text(665, 470, 'Final 1 satoshi; zero from block 6,930,000', 35)
    text(665, 522, '(around 2140; outside the displayed range)', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c10_notes(chart: SubsidyChart) -> bytes:
    return (f'# {chart.chart_id} — Bitcoin block subsidy\n\n'
            'Placement: Part II, II.3. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: explain the difference between newly issued bitcoin (block subsidy) '
            'and transaction fees paid from existing bitcoin. A miner may claim up to the '
            'scheduled subsidy plus transaction fees. Fees do not create new bitcoin.\n'
            '- Starting subsidy: 50 BTC per block. The subsidy is halved every 210,000 blocks '
            'with integer satoshi truncation. The first reductions are to 25, 12.5, 6.25 and '
            '3.125 BTC. Use integer satoshis and exact rational arithmetic until rendering.\n'
            '- There are 33 positive-subsidy eras. At block 6,929,999 the scheduled subsidy '
            'is still 1 satoshi; from block 6,930,000 it is zero indefinitely under current '
            'consensus rules. The display ends at the nominal start of 2050, well before the open-ended '
            'zero-subsidy era; the model retains all 34 eras. Zero subsidy does not end block production.\n'
            '- The linear scale emphasizes the early halvings. Very small positive subsidies '
            'appear indistinguishable from zero at chart resolution; the exact values are retained '
            'in DS06 and the model. The first zero subsidy is outside the plotted range. '
            'The step changes at the starting height of each new era, not gradually.\n'
            '- Block height is authoritative. At the target ten-minute average block interval, '
            '210,000 blocks take approximately 4 years. The lower axis uses the genesis date '
            '2009-01-03 and a nominal 144 blocks per day. These are not actual historical dates '
            'or predictions of future halving dates. The first zero subsidy falls around 2140 '
            'on this nominal calendar scale. Actual calendar dates vary. The upper axis retains exact block heights. The first labeled year is 2009, followed by five-year ticks from 2015.\n'
            '- This is the maximum scheduled subsidy, not circulating supply, actual claimed '
            'rewards or spendable balances. The genesis block subsidy is unspendable. '
            'C11 illustrates cumulative scheduled issuance and its limit.\n\n'
            f'{chart.source}\n'
            'https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp\n'
            'https://github.com/bitcoin/bitcoin/blob/master/src/kernel/chainparams.cpp\n'
            'https://github.com/bitcoin/bips/blob/master/bip-0042.mediawiki (BIP 42)\n').encode('utf-8')


def c10_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS06']
    raw = (root / 'data/derived/ds06-issuance-eras.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS06 chart input SHA-256 mismatch')
    chart = c10_model(load_issuance(raw))
    return {'charts/C10.svg': render_c10_svg(chart), 'charts/C10-notes.md': render_c10_notes(chart)}


@dataclass(frozen=True)
class CumulativePoint:
    height: int
    cumulative_sats: int


@dataclass(frozen=True)
class CumulativeChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    display_end: int
    eras: tuple[IssuanceEra, ...]
    points: tuple[CumulativePoint, ...]
    source: str
    caveat: str


def c11_cumulative_sats(eras: tuple[IssuanceEra, ...], height: int) -> int:
    """Maximum scheduled subsidy of blocks strictly before height (includes genesis)."""
    _validate_issuance(eras)
    if type(height) is not int or height < 0:
        raise ValueError('Block height must be a nonnegative integer')
    return sum(era.subsidy_sats * max(0, min(ISSUANCE_INTERVAL, height-era.start_height))
               for era in eras)


def c11_model(eras: tuple[IssuanceEra, ...]) -> CumulativeChart:
    _validate_issuance(eras)
    points = tuple(CumulativePoint(height, c11_cumulative_sats(eras, height))
                   for height in range(0, 7_140_001, ISSUANCE_INTERVAL))
    return CumulativeChart('C11', 'Bitcoin issuance: new coins and total issued',
                           0, 7_140_000, Fraction(0), Fraction(22_000_000),
                           (date(2050, 1, 1)-date(2009, 1, 3)).days * 144, eras, points,
                           'Source: Bitcoin mainnet consensus rules (DS06). Scheduled maximum issuance, including genesis.',
                           'Not circulating supply; fees excluded. Calendar dates are nominal estimates, not actual halving dates.')


def render_c11_svg(chart: CumulativeChart) -> bytes:
    """Shared height axis; independent linear subsidy and cumulative scales."""
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Solid blue steps show the scheduled new BTC per block (left scale). Dashed brown '
        'line shows cumulative maximum scheduled issuance, in millions of BTC (right scale). '
        'Each halving decreases the slope of cumulative issuance. Cumulative values count '
        'subsidies of blocks strictly before the indicated height. The connecting lines '
        'represent per-block accumulation at chart resolution. The unlabeled vertical guide marks '
        'the nominal start of 2027, not a protocol event. Upper block height is exact; '
        'lower years assume 144 blocks per day from 2009-01-03 through 2050-01-01. '
        f'{chart.source} {chart.caveat}')
    blue, brown, ink = '#21618c', '#9b431d', '#172b3a'
    left, right, top, bottom = 230, 1690, 238, 802
    end = chart.display_end

    def shape(tag, parent=root, **attrs):
        return ET.SubElement(parent, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, color=ink, parent=root, **attrs):
        shape('text', parent, x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill=color, **attrs).text = value

    def x(height):
        return Fraction(left) + Fraction(height, end)*(right-left)

    def y(value, maximum):
        return Fraction(bottom)-Fraction(value)/maximum*(bottom-top)

    def cumulative_y(sats):
        return y(Fraction(sats, 100_000_000), chart.y_max)

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 88, chart.title, 58, font_weight='bold')
    shape('line', x1=90, x2=165, y1=143, y2=143, stroke=blue, stroke_width=7)
    text(185, 155, 'New BTC per block (left)', 36, blue, font_weight='bold')
    shape('line', x1=950, x2=1025, y1=143, y2=143, stroke=brown, stroke_width=7,
          stroke_dasharray='18 12')
    text(1045, 155, 'Cumulative BTC (right, millions)', 36, brown, font_weight='bold')
    text((left+right)//2, 191, 'Block height (millions)', 30, text_anchor='middle')
    subsidy_axis = ET.SubElement(root, 'g', id='C11-subsidy-axis')
    for value in range(0, 51, 10):
        yy = float(y(value, 50))
        shape('line', subsidy_axis, x1=left, x2=right, y1=yy, y2=yy,
              stroke='#d5dfe5', stroke_width=2)
        text(left-24, yy+12, str(value), 36, blue, subsidy_axis, text_anchor='end')
    cumulative_axis = ET.SubElement(root, 'g', id='C11-cumulative-axis')
    for value in (0, 5, 10, 15, 20):
        yy = float(cumulative_y(value*1_000_000*100_000_000))
        shape('line', cumulative_axis, x1=right, x2=right+12, y1=yy, y2=yy,
              stroke=brown, stroke_width=3)
        text(right+24, yy+12, str(value), 36, brown, cumulative_axis)
    for a, b, c, d, color in ((left, top, left, bottom, blue), (right, top, right, bottom, brown),
                               (left, bottom, right, bottom, ink), (left, top, right, top, ink)):
        shape('line', x1=a, y1=b, x2=c, y2=d, stroke=color, stroke_width=3)
    heights = ET.SubElement(root, 'g', id='C11-height-axis')
    for height in range(0, end+1, 250_000):
        xx = f'{float(x(height)):.3f}'
        shape('line', heights, x1=xx, x2=xx, y1=top-10, y2=top, stroke=ink, stroke_width=3)
        text(xx, top-15, f'{height/1_000_000:g}', 30, parent=heights, text_anchor='middle')
    years = ET.SubElement(root, 'g', id='C11-calendar-axis')
    calendar_label = 'Approximate calendar year (10 min/block)'
    ET.SubElement(years, 'title').text = calendar_label
    for year in (2009, 2015, 2020, 2025, 2030, 2035, 2040, 2045, 2050):
        height = 0 if year == 2009 else (date(year, 1, 1)-date(2009, 1, 3)).days*144
        xx = f'{float(x(height)):.3f}'
        shape('line', years, x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke=ink, stroke_width=3)
        text(xx, bottom+54, str(year), 34, parent=years, text_anchor='middle')
    steps = tuple(SubsidyStepPoint(h, Fraction(era.subsidy_sats, 100_000_000))
                  for era in chart.eras if era.start_height < end
                  for h in (era.start_height, min(end, era.start_height+ISSUANCE_INTERVAL)))
    visible = tuple(p for p in chart.points if p.height <= end)
    if visible[-1].height != end:
        visible += (CumulativePoint(end, c11_cumulative_sats(chart.eras, end)),)
    reference_height = (date(2027, 1, 1)-date(2009, 1, 3)).days*144
    reference_x = f'{float(x(reference_height)):.3f}'
    shape('line', id='C11-reference-2027', x1=reference_x, x2=reference_x,
          y1=top, y2=bottom, stroke='#64748b', stroke_width=3, stroke_dasharray='8 8')
    cap_y = float(cumulative_y(chart.points[-1].cumulative_sats))
    shape('line', id='C11-cap', x1=left, x2=right, y1=cap_y, y2=cap_y, stroke=brown,
          stroke_width=2, stroke_dasharray='5 9', stroke_opacity='.65')
    shape('polyline', id='C10-series',
          points=' '.join(f'{float(x(p.height)):.3f},{float(y(p.subsidy_btc, 50)):.3f}' for p in steps),
          fill='none', stroke=blue, stroke_width=7, stroke_linejoin='round')
    shape('polyline', id='C11-series',
          points=' '.join(f'{float(x(p.height)):.3f},{float(cumulative_y(p.cumulative_sats)):.3f}'
                          for p in visible),
          fill='none', stroke=brown, stroke_width=7, stroke_dasharray='18 12', stroke_linejoin='round')
    total = visible[-1].cumulative_sats
    text(right-15, float(cumulative_y(total))+55,
         f'2050: {float(Fraction(total, 100_000_000*1_000_000)):.2f} million BTC',
         34, brown, text_anchor='end', font_weight='bold')
    text(420, cap_y+38, '21 million limit (rounded)', 30, brown)
    text((left+right)//2, 910, calendar_label, 36, text_anchor='middle')
    text(90, 961, chart.source, 31)
    text(90, 1010, chart.caveat, 31)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c11_notes(chart: CumulativeChart) -> bytes:
    total = c11_cumulative_sats(chart.eras, chart.display_end)
    return (f'# {chart.chart_id} — Bitcoin issuance: new coins and total issued\n\n'
            'Placement: Part II, II.3. Chart interpretation draft, not a timed slide.\n\n'
            '- Preferred presentation view: combined incremental and cumulative issuance. '
            'C10 remains available as the separately approved subsidy-only chart.\n'
            '- Solid blue steps use the left axis, new BTC per block. Dashed brown line uses '
            'the right axis, total scheduled issuance in millions of BTC. Each halving reduces '
            'the slope of the cumulative curve: fewer new bitcoin are added per block. '
            'The crossing of the curves has no physical meaning because the scales differ.\n'
            '- The cumulative amount at height h counts the maximum scheduled subsidy for '
            'blocks strictly before h, including the genesis block for h greater than zero. '
            'Thus height zero has zero accumulated subsidy; at height one it is 50 BTC. '
            'Each era contributes its integer satoshi subsidy times the number of completed '
            'blocks in that era. Use exact integer and rational arithmetic until rendering. '
            'The piecewise linear line represents discrete per-block increments at chart resolution.\n'
            f'- The nominal start of 2050 corresponds to height {chart.display_end:,} '
            f'and approximately {float(Fraction(total, 100_000_000)):,.0f} BTC of scheduled issuance. '
            'The exact cap under current consensus rules is 20,999,999.9769 BTC, including '
            'the unspendable 50 BTC genesis subsidy, or 20,999,949.9769 BTC excluding genesis. '
            'The guide marks the exact scheduled cap; 21 million is its rounded description. '
            'The full model retains all 33 paying eras and the open-ended zero-subsidy era '
            'starting at height 6,930,000 (around 2140).\n'
            '- Block height is authoritative. Calendar labels assume 144 blocks per day '
            'from 2009-01-03, not actual historical dates or precise future predictions. '
            'The chart ends at the nominal start of 2050; omission of later eras is only a display choice.\n'
            '- The unlabeled vertical line at 2027-01-01 is a nominal calendar reference, '
            'not a protocol event or a measured chain height.\n'
            '- This is maximum scheduled issuance, not circulating supply or actual spendable '
            'bitcoin. Miners may claim less than the maximum; lost coins do not change the '
            'scheduled limit. Transaction fees are transfers of existing bitcoin and do not '
            'create additional issuance.\n\n'
            f'{chart.source}\n'
            'https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp\n'
            'https://github.com/bitcoin/bitcoin/blob/master/src/kernel/chainparams.cpp\n'
            'https://github.com/bitcoin/bips/blob/master/bip-0042.mediawiki (BIP 42)\n').encode('utf-8')


def c11_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS06']
    raw = (root / 'data/derived/ds06-issuance-eras.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS06 chart input SHA-256 mismatch')
    chart = c11_model(load_issuance(raw))
    return {'charts/C11.svg': render_c11_svg(chart), 'charts/C11-notes.md': render_c11_notes(chart)}


@dataclass(frozen=True)
class MoneyPoint:
    year: int
    m1_definition: str
    m1_billions: Fraction | None
    m2_billions: Fraction


@dataclass(frozen=True)
class MoneyChartPoint:
    year: int
    m1_trillions: Fraction | None
    m2_trillions: Fraction


@dataclass(frozen=True)
class MoneyChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    points: tuple[MoneyChartPoint, ...]
    source: str
    caveat: str


def _validate_money(points: tuple[MoneyPoint, ...]) -> None:
    if tuple(p.year for p in points) != tuple(range(1959, 2026)):
        raise ValueError('Unexpected DS07 annual coverage')
    for p in points:
        definition = 'old' if p.year < 2020 else 'new' if p.year > 2020 else 'transition'
        if (p.m1_definition != definition or not isinstance(p.m2_billions, Fraction)
                or p.m2_billions <= 0):
            raise ValueError(f'Invalid DS07 monetary aggregate: {p.year}')
        if p.year == 2020:
            if p.m1_billions is not None:
                raise ValueError('M1 transition year must be missing')
        elif (not isinstance(p.m1_billions, Fraction)
                or not 0 < p.m1_billions <= p.m2_billions):
            raise ValueError(f'Invalid DS07 M1 observation: {p.year}')


def load_money(raw: bytes) -> tuple[MoneyPoint, ...]:
    """Read the nominal aggregate fields of the frozen DS07 annual CSV."""
    header = ['year', 'm1_definition', 'm1_billions', 'm1_index', 'm1_growth_pct',
              'm2_billions', 'm2_index', 'm2_growth_pct', 'matched_months',
              'matched_m2_billions', 'matched_m2_index', 'cpi', 'cpi_index',
              'real_m2_billions_1959', 'real_m2_index', 'matched_m2_growth_pct',
              'cpi_growth_pct']
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != 68 or rows[0] != header:
            raise ValueError('Unexpected DS07 CSV schema or count')
        points = []
        for year, row in zip(range(1959, 2026), rows[1:]):
            if len(row) != len(header) or row[0] != str(year):
                raise ValueError(f'Invalid DS07 coverage: {year}')
            if (year == 2020 and row[2:5] != ['', '', '']):
                raise ValueError('M1 transition fields must be missing')
            values = (row[5],) if year == 2020 else (row[2], row[5])
            if not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in values):
                raise ValueError(f'Invalid DS07 nominal rational: {year}')
            points.append(MoneyPoint(year, row[1], Fraction(row[2]) if row[2] else None,
                                     Fraction(row[5])))
        result = tuple(points)
        _validate_money(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS07 annual CSV') from exc


def c12_model(points: tuple[MoneyPoint, ...]) -> MoneyChart:
    _validate_money(points)
    if any(p.m2_billions > 25_000 for p in points):
        raise ValueError('Monetary aggregates exceed fixed axis')
    return MoneyChart('C12', 'US money supply: M1 and M2', 1959, 2025,
                      Fraction(0), Fraction(25),
                      tuple(MoneyChartPoint(p.year, None if p.m1_billions is None else
                                            p.m1_billions / 1000, p.m2_billions / 1000)
                            for p in points),
                      'Source: Federal Reserve via FRED (M1SL, M2SL), DS07.',
                      'May 2020 M1 definition change; annual M1 omitted for 2020.')


def render_c12_svg(chart: MoneyChart) -> bytes:
    last = chart.points[-1]
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Annual nominal M1 and M2 in trillions of US dollars, 1959–2025. '
        'M1 has two disconnected segments because of its May 2020 definition change. '
        'M2 is continuous. In 2025 M1 is 18.75 trillion and M2 is 21.94 trillion. '
        f'{chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 58, font_weight='bold')
    text(90, 154, 'Trillions of US dollars (nominal)', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    # Shade only the omitted annual observation; M2 remains continuous.
    shape('rect', x=float(x(Fraction(4039, 2))), y=top,
          width=float(x(Fraction(4041, 2))-x(Fraction(4039, 2))),
          height=bottom-top, fill='#edf0f2')
    for value in range(0, 26, 5):
        yy = float(y(Fraction(value)))
        shape('line', x1=left, x2=right, y1=yy, y2=yy, stroke='#d5dfe5', stroke_width=2)
        text(left-24, yy+12, f'${value}', 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1959, 1970, 1980, 1990, 2000, 2010, 2020, 2025):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 34, text_anchor='middle')
    for ident, points, field, color in (
            ('C12-m1-old', chart.points[:61], 'm1_trillions', '#9b431d'),
            ('C12-m1-new', chart.points[62:], 'm1_trillions', '#9b431d'),
            ('C12-m2', chart.points, 'm2_trillions', '#21618c')):
        coords = ' '.join(f'{float(x(p.year)):.3f},{float(y(getattr(p, field))):.3f}'
                          for p in points)
        attrs = {'stroke_dasharray': '18 12'} if field == 'm1_trillions' else {}
        shape('polyline', id=ident, points=coords, fill='none', stroke=color,
              stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
    for field, name, color, xpos in (('m1_trillions', 'M1', '#9b431d', 230),
                                      ('m2_trillions', 'M2', '#21618c', 870)):
        attrs = {'stroke_dasharray': '18 12'} if name == 'M1' else {}
        shape('line', x1=xpos, x2=xpos+85, y1=198, y2=198, stroke=color, stroke_width=7, **attrs)
        text(xpos+105, 211, f'{name} (2025): ${float(getattr(last, field)):.2f}T', 36, font_weight='bold')
    text(290, 328, 'May 2020: M1 definition changed', 44, font_weight='bold')
    text(290, 388, 'Savings deposits moved into M1;', 36)
    text(290, 438, 'already included in M2.', 36)
    text(90, 912, 'Annual averages of seasonally adjusted monthly values; 2025 uses 12 months.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c12_notes(chart: MoneyChart) -> bytes:
    last = chart.points[-1]
    return (f'# {chart.chart_id} — US money supply: M1 and M2\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: illustrate changes in the measured quantity of US money. '
            'M1 is a narrower measure of money available for transactions; M2 includes M1 '
            'and additional deposit and retail money-market balances. The two measures overlap; '
            'do not add them together.\n'
            '- In May 2020 the Federal Reserve changed the definition of M1 to include savings '
            'deposits, which were already included in M2. The reclassification is not itself '
            'new money creation. M1 uses two separate segments (1959–2019 and 2021–2025); '
            'the transition year 2020 is omitted from the M1 annual series. M2 retains all 67 years.\n'
            '- Each annual mean uses 12 months of seasonally adjusted M1SL or M2SL observations '
            'where the definition is consistent. Convert billions to trillions by dividing by '
            '1,000 using exact rational arithmetic until rendering. Both 2025 monetary aggregates '
            'use all 12 months; the CPI-matched series is a different measure for C13.\n'
            f'- In 2025 M1 averaged ${float(last.m1_trillions):.2f} trillion and M2 '
            f'${float(last.m2_trillions):.2f} trillion. The dashed M1 segments and solid M2 line '
            'share a zero-based linear scale.\n'
            '- These are nominal aggregates, not inflation-adjusted purchasing power, '
            'physical currency alone or federal debt. Changes in M2 and consumer prices '
            'need not be proportional; do not infer causation from this chart.\n\n'
            f'{chart.source}\n'
            'https://fred.stlouisfed.org/series/M1SL\n'
            'https://fred.stlouisfed.org/series/M2SL\n').encode('utf-8')


def c12_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS07']
    raw = (root / 'data/derived/ds07-money-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS07 chart input SHA-256 mismatch')
    chart = c12_model(load_money(raw))
    return {'charts/C12.svg': render_c12_svg(chart), 'charts/C12-notes.md': render_c12_notes(chart)}


@dataclass(frozen=True)
class MoneyGrowthPoint:
    year: int
    matched_months: int
    m2_growth_pct: Fraction
    cpi_growth_pct: Fraction


@dataclass(frozen=True)
class MoneyGrowthChart:
    chart_id: str
    title: str
    x_min: int
    x_max: int
    y_min: Fraction
    y_max: Fraction
    points: tuple[MoneyGrowthPoint, ...]
    source: str
    caveat: str


def _validate_money_growth(points: tuple[MoneyGrowthPoint, ...]) -> None:
    if tuple(p.year for p in points) != tuple(range(1960, 2026)):
        raise ValueError('Unexpected DS07 growth coverage')
    for p in points:
        if p.matched_months != (11 if p.year == 2025 else 12):
            raise ValueError(f'Invalid DS07 matched month count: {p.year}')
        if not all(isinstance(v, Fraction) and v > -100
                   for v in (p.m2_growth_pct, p.cpi_growth_pct)):
            raise ValueError(f'Invalid DS07 growth rate: {p.year}')


def load_money_growth(raw: bytes) -> tuple[MoneyGrowthPoint, ...]:
    """Read matched annual growth rates; verify full-year ratios exactly."""
    load_money(raw)  # Reuse the frozen schema and annual coverage checks.
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode('ascii')), strict=True))
        points = []
        previous = None
        for year, row in zip(range(1959, 2026), rows):
            months = 11 if year == 2025 else 12
            if row['matched_months'] != str(months):
                raise ValueError(f'Invalid DS07 matched month count: {year}')
            levels = []
            for field in ('matched_m2_billions', 'cpi'):
                value = row[field]
                if not re.fullmatch(r'[0-9]+(?:/[0-9]+)?', value):
                    raise ValueError(f'Invalid DS07 matched level: {year}')
                level = Fraction(value)
                if level <= 0:
                    raise ValueError(f'Invalid DS07 matched level: {year}')
                levels.append(level)
            rate_fields = ('matched_m2_growth_pct', 'cpi_growth_pct')
            if previous is None:
                if any(row[field] != '' for field in rate_fields):
                    raise ValueError('DS07 baseline growth must be missing')
            else:
                rates = []
                for field in rate_fields:
                    value = row[field]
                    if not re.fullmatch(r'-?[0-9]+(?:/[0-9]+)?', value):
                        raise ValueError(f'Invalid DS07 growth rational: {year}')
                    rates.append(Fraction(value))
                # In 2025, the preceding-year denominator excludes October too.
                # Its matched level is not stored in the annual CSV. Do not use
                # the full-year 2024 level; the frozen fingerprint protects rates.
                if months == 12 and any(rate != 100 * (cur / prev - 1)
                                        for rate, cur, prev in zip(rates, levels, previous)):
                    raise ValueError(f'Inconsistent DS07 growth rate: {year}')
                points.append(MoneyGrowthPoint(year, months, *rates))
            previous = levels
        result = tuple(points)
        _validate_money_growth(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS07 growth CSV') from exc


def c13_model(points: tuple[MoneyGrowthPoint, ...]) -> MoneyGrowthChart:
    _validate_money_growth(points)
    if any(not -5 <= rate <= 20 for p in points
           for rate in (p.m2_growth_pct, p.cpi_growth_pct)):
        raise ValueError('Growth rates exceed fixed axis')
    return MoneyGrowthChart('C13', 'US money supply growth and consumer price inflation',
                            1960, 2025, Fraction(-5), Fraction(20), points,
                            'Source: Federal Reserve, FRED (M2SL); BLS (CPIAUCNS), DS07.',
                            '2025: 11 months in both 2024 and 2025; October excluded.')


def render_c13_svg(chart: MoneyGrowthChart) -> bytes:
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Annual percentage changes in seasonally adjusted M2 and CPI-U, 1960–2025, '
        'with a shared linear axis and zero reference line. M2 growth peaks in 2020 '
        'and is negative in 2023; CPI inflation peaks in 1980. '
        f'{chart.source} {chart.caveat}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 56, font_weight='bold')
    text(90, 154, 'Annual change (%)', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(year):
        return Fraction(left) + Fraction(year-chart.x_min, chart.x_max-chart.x_min)*(right-left)

    def y(value):
        return Fraction(bottom) - (value-chart.y_min)/(chart.y_max-chart.y_min)*(bottom-top)

    for value in range(-5, 21, 5):
        yy = float(y(Fraction(value)))
        attrs = {'id': 'C13-zero'} if value == 0 else {}
        shape('line', x1=left, x2=right, y1=yy, y2=yy,
              stroke='#657782' if value == 0 else '#d5dfe5',
              stroke_width=3 if value == 0 else 2, **attrs)
        text(left-24, yy+12, f'{value}%', 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025):
        xx = float(x(year))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 34, text_anchor='middle')
    for ident, field, color, label, xpos in (
            ('C13-m2', 'm2_growth_pct', '#21618c', 'M2 growth', 230),
            ('C13-cpi', 'cpi_growth_pct', '#9b431d', 'CPI inflation', 870)):
        coords = ' '.join(f'{float(x(p.year)):.3f},{float(y(getattr(p, field))):.3f}'
                          for p in chart.points)
        attrs = {'stroke_dasharray': '18 12'} if field == 'cpi_growth_pct' else {}
        shape('polyline', id=ident, points=coords, fill='none', stroke=color,
              stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
        shape('line', x1=xpos, x2=xpos+85, y1=198, y2=198, stroke=color, stroke_width=7, **attrs)
        text(xpos+105, 211, label, 36, font_weight='bold')
    text(90, 912, 'Percentage change in annual averages, comparing the same months.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, chart.caveat, 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c13_notes(chart: MoneyGrowthChart) -> bytes:
    points = {p.year: p for p in chart.points}
    return (f'# {chart.chart_id} — US money supply growth and consumer price inflation\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: compare rates of monetary expansion and consumer price inflation '
            'on one linear percentage axis. M2 is the seasonally adjusted nominal monetary '
            'aggregate M2SL. CPI-U is the unadjusted all-items index CPIAUCNS. '
            'Growth in M2 is not itself CPI inflation.\n'
            '- Each rate is 100 times (current annual mean divided by previous annual mean '
            'minus one), using the same months in each year. The 1959 baseline has no '
            'growth observation; 1960–2025 supplies 66 paired observations. '
            'Keep exact rational arithmetic until rendering.\n'
            '- October 2025 CPI is missing. For both M2 and CPI, the 2025 rates compare '
            '11 months in 2025 against the same 11 months in 2024, excluding October '
            'in both years. All earlier growth rates use 12 months. C12 instead '
            'uses all 12 months of nominal M2 in 2025.\n'
            f'- Examples: in 2020 M2 grew {float(points[2020].m2_growth_pct):.2f}% '
            f'while CPI rose {float(points[2020].cpi_growth_pct):.2f}%; '
            f'in 2023 M2 changed {float(points[2023].m2_growth_pct):.2f}% '
            f'while CPI rose {float(points[2023].cpi_growth_pct):.2f}%. '
            f'In 2025 the matched rates were {float(points[2025].m2_growth_pct):.2f}% '
            f'and {float(points[2025].cpi_growth_pct):.2f}%, respectively.\n'
            '- The zero reference line distinguishes growth from contraction. '
            'Lower positive inflation still means prices rise; falling inflation is not '
            'necessarily falling prices. The M2 line is solid and the CPI line dashed.\n'
            '- Co-movement does not establish causation or a fixed lag. Output, money '
            'velocity, supply constraints, demand and other factors can influence prices. '
            'Annual-average growth is not December-to-December growth.\n\n'
            f'{chart.source}\n'
            'Board of Governors of the Federal Reserve System (US) via FRED: '
            'https://fred.stlouisfed.org/series/M2SL\n'
            'US Bureau of Labor Statistics via FRED: '
            'https://fred.stlouisfed.org/series/CPIAUCNS\n').encode('utf-8')


def c13_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS07']
    raw = (root / 'data/derived/ds07-money-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS07 chart input SHA-256 mismatch')
    chart = c13_model(load_money_growth(raw))
    return {'charts/C13.svg': render_c13_svg(chart), 'charts/C13-notes.md': render_c13_notes(chart)}


@dataclass(frozen=True)
class DebtPoint:
    period: str
    period_end: date
    gross_trillions: Fraction
    public_trillions: Fraction


@dataclass(frozen=True)
class DebtChart:
    chart_id: str
    title: str
    x_min: date
    x_max: date
    y_min: Fraction
    y_max: Fraction
    points: tuple[DebtPoint, ...]
    source: str


DEBT_PERIODS = tuple(map(str, range(1945, 1977))) + ('TQ',) + tuple(map(str, range(1977, 2026)))
DEBT_HEADER = ('period,period_end,months_since_previous_fy,gross_millions,government_millions,'
               'public_millions,fed_millions,other_millions,gross_gdp_pct,government_gdp_pct,'
               'public_gdp_pct,fed_gdp_pct,other_gdp_pct,cpi,real_gross_millions_1945,'
               'real_public_millions_1945,gross_growth_pct,real_gross_growth_pct').split(',')


def _debt_period_end(period: str) -> date:
    if period == 'TQ':
        return date(1976, 9, 30)
    year = int(period)
    return date(year, 6, 30) if year <= 1976 else date(year, 9, 30)


def _validate_debt(points: tuple[DebtPoint, ...]) -> None:
    if tuple(p.period for p in points) != DEBT_PERIODS:
        raise ValueError('Unexpected DS08 fiscal periods')
    for p in points:
        if p.period_end != _debt_period_end(p.period):
            raise ValueError(f'Unexpected DS08 fiscal date: {p.period}')
        if not all(isinstance(v, Fraction) and v > 0
                   for v in (p.gross_trillions, p.public_trillions)):
            raise ValueError(f'Invalid DS08 nominal debt: {p.period}')
        if p.public_trillions > p.gross_trillions:
            raise ValueError(f'DS08 public debt exceeds gross debt: {p.period}')


def load_debt(raw: bytes) -> tuple[DebtPoint, ...]:
    """Validate fiscal coverage and nominal components; convert millions to trillions."""
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if len(rows) != len(DEBT_PERIODS) + 1 or rows[0] != DEBT_HEADER:
            raise ValueError('Unexpected DS08 annual CSV schema or count')
        points = []
        for period, row in zip(DEBT_PERIODS, rows[1:]):
            end = _debt_period_end(period)
            months = {'1945': '', 'TQ': '3', '1977': '15'}.get(period, '12')
            if len(row) != len(DEBT_HEADER) or row[:3] != [period, end.isoformat(), months]:
                raise ValueError(f'Invalid DS08 fiscal coverage: {period}')
            if not all(re.fullmatch(r'[0-9]+', v) for v in row[3:8]):
                raise ValueError(f'Invalid DS08 nominal integer: {period}')
            gross, government, public, fed, other = map(int, row[3:8])
            if (min(gross, public) <= 0 or public > gross
                    or abs(gross - government - public) > 1
                    or abs(public - fed - other) > 1):
                raise ValueError(f'Inconsistent DS08 nominal components: {period}')
            points.append(DebtPoint(period, end, Fraction(gross, 1_000_000),
                                    Fraction(public, 1_000_000)))
        result = tuple(points)
        _validate_debt(result)
        return result
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid DS08 annual CSV') from exc


def c14_model(points: tuple[DebtPoint, ...]) -> DebtChart:
    _validate_debt(points)
    lower, upper = Fraction(1, 10), Fraction(100)
    if any(not lower <= v <= upper for p in points
           for v in (p.gross_trillions, p.public_trillions)):
        raise ValueError('Nominal debt exceeds fixed logarithmic axis')
    return DebtChart('C14', 'US federal debt, 1945–2025', points[0].period_end,
                     points[-1].period_end, lower, upper, points,
                     'Source: OMB FY 2027 Historical Tables, Table 7.1 (DS08).')


def render_c14_svg(chart: DebtChart) -> bytes:
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Gross federal debt and debt held by the public, in nominal US dollars, '
        'on a base-10 logarithmic axis. All 82 fiscal period observations, '
        f'including the 1976 transition quarter. {chart.source}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 56, font_weight='bold')
    text(90, 154, 'Nominal US dollars (trillions) · logarithmic scale', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(day):
        return left + float(Fraction((day-chart.x_min).days,
                                     (chart.x_max-chart.x_min).days))*(right-left)

    log_min = math.log10(float(chart.y_min))
    log_span = math.log10(float(chart.y_max)) - log_min

    def y(value):
        return bottom - (math.log10(float(value))-log_min)/log_span*(bottom-top)

    for value in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100):
        yy = y(value)
        major = value in (0.1, 1, 10, 100)
        shape('line', x1=left, x2=right, y1=yy, y2=yy,
              stroke='#b5c4cc' if major else '#e2e9ed', stroke_width=2.5 if major else 1.5)
        text(left-24, yy+12, f'${value:g}', 36 if major else 30, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1945, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025):
        xx = x(_debt_period_end(str(year)))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 34, text_anchor='middle')
    for ident, field, color, label, xpos in (
            ('C14-gross', 'gross_trillions', '#21618c', 'Gross federal debt', 230),
            ('C14-public', 'public_trillions', '#9b431d', 'Debt held by the public', 930)):
        coords = ' '.join(f'{x(p.period_end):.3f},{y(getattr(p, field)):.3f}' for p in chart.points)
        attrs = {'stroke_dasharray': '18 12'} if field == 'public_trillions' else {}
        shape('polyline', id=ident, points=coords, fill='none', stroke=color,
              stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
        shape('line', x1=xpos, x2=xpos+85, y1=198, y2=198, stroke=color, stroke_width=7, **attrs)
        text(xpos+105, 211, label, 36, font_weight='bold')
    text(90, 912, 'Fiscal-year-end observations; includes the September 1976 transition quarter.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, 'Nominal values, not adjusted for inflation. Equal vertical distances represent equal ratios.', 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c14_notes(chart: DebtChart) -> bytes:
    first, last = chart.points[0], chart.points[-1]
    return (f'# {chart.chart_id} — US federal debt, 1945–2025\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: distinguish gross federal debt from debt held by the public. '
            'Gross debt includes intragovernmental holdings as well as debt held by the public; '
            'the latter includes Federal Reserve holdings. The two lines are not additive.\n'
            '- OMB Table 7.1 records 81 fiscal year ends and the September 1976 transition quarter. '
            'Fiscal years ended in June through 1976 and in September from 1977 onward. '
            'The 1976 transition quarter is retained at its actual date. Horizontal spacing '
            'uses elapsed days, not equally spaced observations.\n'
            '- Nominal amounts are converted exactly from millions to trillions of US dollars '
            'and are not adjusted for inflation. The base-10 logarithmic axis spans '
            '$0.1–$100 trillion: equal vertical distances represent equal ratios, '
            'and a steeper upward slope corresponds to faster percentage growth. '
            'Zero cannot be represented on this axis.\n'
            f'- Gross debt was ${float(first.gross_trillions):.3f} trillion in 1945 and '
            f'${float(last.gross_trillions):.2f} trillion in 2025. Debt held by the public '
            f'was ${float(first.public_trillions):.3f} trillion and '
            f'${float(last.public_trillions):.2f} trillion, respectively.\n'
            '- The chart measures outstanding debt, not annual deficits, money creation, '
            'or consumer price inflation. It does not by itself measure debt affordability '
            'or establish causal relationships.\n'
            '- Gross debt is solid; debt held by the public is dashed. The values are independently '
            'rounded to millions in the source; components may differ from totals by $1 million.\n\n'
            f'{chart.source}\n'
            'https://www.govinfo.gov/app/details/BUDGET-2027-TAB/BUDGET-2027-TAB-8-1\n').encode('utf-8')


def c14_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS08']
    raw = (root / 'data/derived/ds08-debt-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS08 chart input SHA-256 mismatch')
    chart = c14_model(load_debt(raw))
    return {'charts/C14.svg': render_c14_svg(chart), 'charts/C14-notes.md': render_c14_notes(chart)}


@dataclass(frozen=True)
class RealDebtPoint(DebtPoint):
    cpi: Fraction


def load_real_debt(raw: bytes) -> tuple[RealDebtPoint, ...]:
    """Validate DS08 real amounts against fiscal-year-end CPI and nominal debt."""
    nominal = load_debt(raw)
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode('ascii')), strict=True))
        points = []
        baseline = Fraction(181, 10)
        for point, row in zip(nominal, rows):
            values = [row[field] for field in ('cpi', 'real_gross_millions_1945',
                                               'real_public_millions_1945')]
            if not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in values):
                raise ValueError(f'Invalid DS08 real debt rational: {point.period}')
            cpi, gross, public = map(Fraction, values)
            if min(cpi, gross, public) <= 0 or (point.period == '1945' and cpi != baseline):
                raise ValueError(f'Invalid DS08 real debt or CPI: {point.period}')
            gross /= 1_000_000
            public /= 1_000_000
            if (gross != point.gross_trillions * baseline / cpi
                    or public != point.public_trillions * baseline / cpi):
                raise ValueError(f'Inconsistent DS08 real debt: {point.period}')
            points.append(RealDebtPoint(point.period, point.period_end, gross, public, cpi))
        result = tuple(points)
        _validate_debt(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS08 real debt CSV') from exc


def c15_model(points: tuple[RealDebtPoint, ...]) -> DebtChart:
    _validate_debt(points)
    lower, upper = Fraction(1, 10), Fraction(10)
    if any(not isinstance(p.cpi, Fraction) or p.cpi <= 0 for p in points):
        raise ValueError('Invalid fiscal-year-end CPI')
    if points[0].cpi != Fraction(181, 10):
        raise ValueError('Invalid June 1945 CPI baseline')
    if any(not lower <= v <= upper for p in points
           for v in (p.gross_trillions, p.public_trillions)):
        raise ValueError('Real debt exceeds fixed logarithmic axis')
    return DebtChart('C15', 'Inflation-adjusted US federal debt, 1945–2025',
                     points[0].period_end, points[-1].period_end, lower, upper, points,
                     'Source: OMB FY 2027 Historical Tables, Table 7.1; BLS CPI-U via FRED (DS08).')


def render_c15_svg(chart: DebtChart) -> bytes:
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Gross federal debt and debt held by the public, in constant June 1945 US dollars, '
        'on a base-10 logarithmic axis. All 82 fiscal period observations, '
        f'including the 1976 transition quarter. {chart.source}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 56, font_weight='bold')
    text(90, 154, 'June 1945 US dollars (trillions) · logarithmic scale', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(day):
        return left + float(Fraction((day-chart.x_min).days,
                                     (chart.x_max-chart.x_min).days))*(right-left)

    log_min = math.log10(float(chart.y_min))
    log_span = math.log10(float(chart.y_max)) - log_min

    def y(value):
        return bottom - (math.log10(float(value))-log_min)/log_span*(bottom-top)

    for value in (0.1, 0.2, 0.5, 1, 2, 5, 10):
        yy = y(value)
        major = value in (0.1, 1, 10)
        shape('line', x1=left, x2=right, y1=yy, y2=yy,
              stroke='#b5c4cc' if major else '#e2e9ed', stroke_width=2.5 if major else 1.5)
        text(left-24, yy+12, f'${value:g}', 36 if major else 30, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1945, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025):
        xx = x(_debt_period_end(str(year)))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 34, text_anchor='middle')
    for ident, field, color, label, xpos in (
            ('C15-gross', 'gross_trillions', '#21618c', 'Gross federal debt', 230),
            ('C15-public', 'public_trillions', '#9b431d', 'Debt held by the public', 930)):
        coords = ' '.join(f'{x(p.period_end):.3f},{y(getattr(p, field)):.3f}' for p in chart.points)
        attrs = {'stroke_dasharray': '18 12'} if field == 'public_trillions' else {}
        shape('polyline', id=ident, points=coords, fill='none', stroke=color,
              stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
        shape('line', x1=xpos, x2=xpos+85, y1=198, y2=198, stroke=color, stroke_width=7, **attrs)
        text(xpos+105, 211, label, 36, font_weight='bold')
    text(90, 912, 'Fiscal-year-end observations; includes the September 1976 transition quarter.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, 'Inflation-adjusted using fiscal-year-end CPI-U; equal vertical distances represent equal ratios.', 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c15_notes(chart: DebtChart) -> bytes:
    first, last = chart.points[0], chart.points[-1]
    return (f'# {chart.chart_id} — Inflation-adjusted US federal debt, 1945–2025\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: distinguish changes in the real value of federal debt from '
            'changes in nominal dollars (C14). Gross federal debt includes intragovernmental '
            'holdings and debt held by the public, including Federal Reserve holdings. '
            'The two lines are not additive.\n'
            '- OMB Table 7.1 records 81 fiscal year ends and the September 1976 transition quarter. '
            'Fiscal years ended in June through 1976 and in September from 1977 onward. '
            'Horizontal spacing uses actual elapsed days.\n'
            '- All amounts are in trillions of June 1945 US dollars. Multiply the nominal '
            'amount by June 1945 CPI-U (18.1) and divide by fiscal-year-end monthly CPI-U '
            '(324.8 in September 2025). This uses the monthly index, not an annual average. '
            'The exact rational results are retained until SVG geometry is calculated.\n'
            f'- Real gross debt was ${float(first.gross_trillions):.3f} trillion in 1945 '
            f'and ${float(last.gross_trillions):.2f} trillion in 2025. Real debt held by '
            f'the public was ${float(first.public_trillions):.3f} trillion and '
            f'${float(last.public_trillions):.2f} trillion, respectively.\n'
            '- The base-10 logarithmic axis spans $0.1–$10 trillion, compared with '
            '$0.1–$100 trillion in C14. Equal vertical distances within a chart represent '
            'equal ratios. Do not compare slopes visually between charts without accounting '
            'for the different vertical ranges. Gross debt is solid; public debt is dashed.\n'
            '- CPI-U measures consumer price change; this is not a measure of debt '
            'relative to GDP, debt service costs, affordability, annual deficits, or money creation.\n\n'
            f'{chart.source}\n'
            'https://www.govinfo.gov/app/details/BUDGET-2027-TAB/BUDGET-2027-TAB-8-1\n'
            'US Bureau of Labor Statistics via FRED (CPIAUCNS): '
            'https://fred.stlouisfed.org/series/CPIAUCNS\n').encode('utf-8')


def c15_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS08']
    raw = (root / 'data/derived/ds08-debt-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS08 chart input SHA-256 mismatch')
    if ds['real_baseline'] != '1945-06-01':
        raise ValueError('Unexpected DS08 real baseline')
    chart = c15_model(load_real_debt(raw))
    return {'charts/C15.svg': render_c15_svg(chart), 'charts/C15-notes.md': render_c15_notes(chart)}


@dataclass(frozen=True)
class DebtGDPPoint:
    period: str
    period_end: date
    gross_gdp_pct: Fraction
    public_gdp_pct: Fraction


@dataclass(frozen=True)
class DebtGDPChart:
    chart_id: str
    title: str
    x_min: date
    x_max: date
    y_min: Fraction
    y_max: Fraction
    points: tuple[DebtGDPPoint, ...]
    source: str


def _validate_debt_gdp(points: tuple[DebtGDPPoint, ...]) -> None:
    if tuple(p.period for p in points) != DEBT_PERIODS:
        raise ValueError('Unexpected DS08 fiscal periods')
    for p in points:
        if p.period_end != _debt_period_end(p.period):
            raise ValueError(f'Unexpected DS08 fiscal date: {p.period}')
        if not all(isinstance(v, Fraction) and v > 0 and (10*v).denominator == 1
                   for v in (p.gross_gdp_pct, p.public_gdp_pct)):
            raise ValueError(f'Invalid DS08 debt/GDP ratio: {p.period}')
        if p.public_gdp_pct > p.gross_gdp_pct:
            raise ValueError(f'DS08 public debt/GDP exceeds gross debt/GDP: {p.period}')


def load_debt_gdp(raw: bytes) -> tuple[DebtGDPPoint, ...]:
    """Retain published OMB ratios, including independent rounding."""
    nominal = load_debt(raw)
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode('ascii')), strict=True))
        points = []
        for point, row in zip(nominal, rows):
            fields = ('gross_gdp_pct', 'government_gdp_pct', 'public_gdp_pct',
                      'fed_gdp_pct', 'other_gdp_pct')
            values = [row[field] for field in fields]
            if not all(re.fullmatch(r'[0-9]+(?:/[0-9]+)?', v) for v in values):
                raise ValueError(f'Invalid DS08 ratio rational: {point.period}')
            gross, government, public, fed, other = map(Fraction, values)
            if any(v < 0 or (10*v).denominator != 1
                   for v in (gross, government, public, fed, other)):
                raise ValueError(f'Invalid DS08 ratio precision: {point.period}')
            if (abs(gross-government-public) > Fraction(1, 10)
                    or abs(public-fed-other) > Fraction(1, 10)):
                raise ValueError(f'Inconsistent DS08 ratio components: {point.period}')
            points.append(DebtGDPPoint(point.period, point.period_end, gross, public))
        result = tuple(points)
        _validate_debt_gdp(result)
        return result
    except (UnicodeError, csv.Error, ZeroDivisionError) as exc:
        raise ValueError('Invalid DS08 debt/GDP CSV') from exc


def c16_model(points: tuple[DebtGDPPoint, ...]) -> DebtGDPChart:
    _validate_debt_gdp(points)
    if any(p.gross_gdp_pct > 140 for p in points):
        raise ValueError('Debt/GDP exceeds fixed percentage axis')
    return DebtGDPChart('C16', 'US federal debt as a percentage of GDP, 1945–2025',
                        points[0].period_end, points[-1].period_end,
                        Fraction(0), Fraction(140), points,
                        'Source: OMB FY 2027 Historical Tables, Table 7.1 (DS08).')


def render_c16_svg(chart: DebtGDPChart) -> bytes:
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '1920',
                              'height': '1080', 'viewBox': '0 0 1920 1080', 'role': 'img',
                              'aria-labelledby': 'chart-title chart-description'})
    ET.SubElement(root, 'title', id='chart-title').text = chart.title
    ET.SubElement(root, 'desc', id='chart-description').text = (
        'Gross federal debt and debt held by the public as percentages of GDP, '
        'on a linear axis with a 100% reference line. All 82 fiscal period observations, '
        f'including the 1976 transition quarter. {chart.source}')

    def shape(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=36, **attrs):
        shape('text', x=x, y=y, font_size=size, font_family='Arial, sans-serif',
              fill='#172b3a', **attrs).text = value

    shape('rect', width=1920, height=1080, fill='#ffffff')
    text(90, 92, chart.title, 56, font_weight='bold')
    text(90, 154, 'Percentage of gross domestic product (GDP)', 38)
    left, right, top, bottom = 230, 1740, 238, 802

    def x(day):
        return left + float(Fraction((day-chart.x_min).days,
                                     (chart.x_max-chart.x_min).days))*(right-left)

    def y(value):
        return bottom - float((value-chart.y_min)/(chart.y_max-chart.y_min))*(bottom-top)

    for value in range(0, 141, 20):
        yy = y(value)
        reference = value == 100
        attrs = {'id': 'C16-100'} if reference else {}
        shape('line', x1=left, x2=right, y1=yy, y2=yy,
              stroke='#657782' if reference else '#d5dfe5',
              stroke_width=4 if reference else 2, **attrs)
        text(left-24, yy+12, f'{value}%', 36, text_anchor='end')
    shape('line', x1=left, x2=left, y1=top, y2=bottom, stroke='#172b3a', stroke_width=3)
    shape('line', x1=left, x2=right, y1=bottom, y2=bottom, stroke='#172b3a', stroke_width=3)
    for year in (1945, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025):
        xx = x(_debt_period_end(str(year)))
        shape('line', x1=xx, x2=xx, y1=bottom, y2=bottom+12, stroke='#172b3a', stroke_width=3)
        text(xx, bottom+55, str(year), 34, text_anchor='middle')
    for ident, field, color, label, xpos in (
            ('C16-gross', 'gross_gdp_pct', '#21618c', 'Gross federal debt', 230),
            ('C16-public', 'public_gdp_pct', '#9b431d', 'Debt held by the public', 930)):
        coords = ' '.join(f'{x(p.period_end):.3f},{y(getattr(p, field)):.3f}' for p in chart.points)
        attrs = {'stroke_dasharray': '18 12'} if field == 'public_gdp_pct' else {}
        shape('polyline', id=ident, points=coords, fill='none', stroke=color,
              stroke_width=7, stroke_linejoin='round', stroke_linecap='round', **attrs)
        shape('line', x1=xpos, x2=xpos+85, y1=198, y2=198, stroke=color, stroke_width=7, **attrs)
        text(xpos+105, 211, label, 36, font_weight='bold')
    text(90, 912, 'Fiscal-year-end observations; includes the September 1976 transition quarter.', 32)
    text(90, 961, chart.source, 32)
    text(90, 1010, 'Published OMB ratios; 100% equals one year of economic output, not an insolvency threshold.', 32)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def render_c16_notes(chart: DebtGDPChart) -> bytes:
    first, last = chart.points[0], chart.points[-1]
    return (f'# {chart.chart_id} — US federal debt as a percentage of GDP, 1945–2025\n\n'
            'Placement: Part I, I.4. Chart interpretation draft, not a timed slide.\n\n'
            '- Objective: compare outstanding federal debt with annual economic output (GDP), '
            'rather than nominal dollars (C14) or inflation-adjusted dollars (C15). Gross debt '
            'includes intragovernmental holdings and debt held by the public, including Federal '
            'Reserve holdings; the two series are not additive.\n'
            '- OMB Table 7.1 provides 81 fiscal year ends and the September 1976 transition quarter. '
            'Fiscal years ended in June through 1976 and September from 1977 onward. '
            'Horizontal spacing uses actual elapsed days.\n'
            '- Use published OMB debt/GDP percentages directly, at one-decimal-place precision; '
            'do not recompute them from CPI or substitute another GDP series. Independent rounding '
            'can cause component totals to differ by 0.1 percentage point.\n'
            f'- Gross debt was {float(first.gross_gdp_pct):.1f}% of GDP in 1945 and '
            f'{float(last.gross_gdp_pct):.1f}% in 2025. Debt held by the public was '
            f'{float(first.public_gdp_pct):.1f}% and {float(last.public_gdp_pct):.1f}%, respectively.\n'
            '- The linear axis spans 0–140%; the 100% reference line indicates debt equal '
            'to one year of economic output, not a threshold of insolvency. GDP is an annual '
            'flow; debt is a stock. Gross debt is solid; public debt is dashed.\n'
            '- The ratio is not a complete measure of debt affordability, debt service costs, '
            'annual deficits, money creation or consumer price inflation. Changes may reflect '
            'changes in debt, GDP, or both.\n\n'
            f'{chart.source}\n'
            'https://www.govinfo.gov/app/details/BUDGET-2027-TAB/BUDGET-2027-TAB-8-1\n').encode('utf-8')


def c16_outputs(root: Path = ROOT) -> dict[str, bytes]:
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS08']
    raw = (root / 'data/derived/ds08-debt-annual.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ds['derived_sha256']:
        raise ValueError('DS08 chart input SHA-256 mismatch')
    chart = c16_model(load_debt_gdp(raw))
    return {'charts/C16.svg': render_c16_svg(chart), 'charts/C16-notes.md': render_c16_notes(chart)}


def chart_outputs(root: Path = ROOT) -> dict[str, bytes]:
    """Return all chart artifacts for the offline generation/check gate."""
    return c01_outputs(root) | c02_outputs(root) | c03_outputs(root) | c04_outputs(root) | c05_outputs(root) | c06_outputs(root) | c07_outputs(root) | c08_outputs(root) | c09_outputs(root) | c10_outputs(root) | c11_outputs(root) | c12_outputs(root) | c13_outputs(root) | c14_outputs(root) | c15_outputs(root) | c16_outputs(root)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify generated output without writing')
    args = parser.parse_args()
    outputs = chart_outputs()
    if args.check:
        check_outputs(ROOT, outputs)
        print('C01: PASS')
        print('C02: PASS')
        print('C03: PASS')
        print('C04: PASS')
        print('C05A: PASS')
        print('C05B: PASS')
        print('C06: PASS')
        print('C07: PASS')
        print('C08: PASS')
        print('C09: PASS')
        print('C10: PASS')
        print('C11: PASS')
        print('C12: PASS')
        print('C13: PASS')
        print('C14: PASS')
        print('C15: PASS')
        print('C16: PASS')
    else:
        for name, content in outputs.items():
            path = ROOT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            print(f'Generated {name}')


if __name__ == '__main__':
    main()
