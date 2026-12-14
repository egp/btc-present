"""DS09: scoped institutional holdings; offline checks and explicit local refresh."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import tempfile
from datetime import date, datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

if __package__:
    from .transform_issuance import cumulative_subsidy_sats, HALVING_INTERVAL, PAYING_ERAS
else:
    from transform_issuance import cumulative_subsidy_sats, HALVING_INTERVAL, PAYING_ERAS

ROOT = Path(__file__).resolve().parents[1]
MAX_SATOSHIS = 2_099_999_997_690_000
STALE_DAYS = 30
URLS = {'Godric': 'https://godric.io/bitcoin-treasuries.json',
        'CoinBucha': 'https://coinbucha.com/etf-history.json'}
PAGES = {'Godric': 'https://godric.io/bitcoin-treasuries',
         'CoinBucha': 'https://coinbucha.com/data'}
RAW_NAMES = {'Godric': 'ds09-godric.json', 'CoinBucha': 'ds09-coinbucha-etf.json'}
RIGHTS = {'Godric': 'https://godric.io/terms', 'CoinBucha': 'https://coinbucha.com/methodology'}
DISCLAIMER = ('Largest identified institutional Bitcoin holdings among tracked entities. '
              'Coverage is incomplete; observations have different dates and may be stale. '
              'Custody-only balances and unverified third-party address attributions are excluded. '
              'A lower bound is not a complete holding; ranking is by reported amounts, not global ownership.')
FUND_NAMES = {'ARKB': 'ARK 21Shares Bitcoin ETF', 'BITB': 'Bitwise Bitcoin ETF',
              'BRRR': 'CoinShares Bitcoin ETF', 'BTC': 'Grayscale Bitcoin Mini Trust',
              'BTCO': 'Invesco Galaxy Bitcoin ETF', 'BTCW': 'WisdomTree Bitcoin Fund',
              'EZBC': 'Franklin Bitcoin ETF', 'FBTC': 'Fidelity Wise Origin Bitcoin Fund',
              'GBTC': 'Grayscale Bitcoin Trust', 'HODL': 'VanEck Bitcoin ETF',
              'IBIT': 'iShares Bitcoin Trust'}


class Holding(NamedTuple):
    key: str
    name: str
    category: str
    satoshis: int
    observed: date
    provider: str
    source_url: str
    lower_bound: bool


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f'Invalid JSON constant: {value}')


def _load(raw):
    try:
        d = json.loads(raw, parse_float=Decimal, object_pairs_hook=_pairs,
                       parse_constant=_constant)
    except (UnicodeError, ValueError) as exc:
        raise ValueError('Invalid source JSON') from exc
    if not isinstance(d, dict):
        raise ValueError('Expected JSON object')
    return d


def _text(value):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError('Invalid text field')
    return value.strip()


def _url(value):
    value = _text(value)
    p = urlsplit(value)
    if p.scheme != 'https' or not p.hostname or p.username or p.password:
        raise ValueError('Expected HTTPS source URL')
    return value


def _date(value, as_of):
    value = _text(value)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Expected ISO date')
    observed = date.fromisoformat(value)
    if observed > as_of:
        raise ValueError('Future observation')
    return observed


def _sats(value):
    if type(value) not in (int, Decimal):
        raise ValueError('Expected numeric BTC quantity')
    amount = Fraction(value) * 100_000_000
    if amount.denominator != 1 or not 0 < amount <= MAX_SATOSHIS:
        raise ValueError('Invalid or fractional satoshi quantity')
    return int(amount)


def _ticker(value):
    value = _text(value).upper()
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9.\-]{0,15}', value):
        raise ValueError('Invalid ticker')
    return value


def parse_godric(raw: bytes, as_of: date) -> tuple[Holding, ...]:
    d = _load(raw)
    if type(d.get('schema_version')) is not int or d['schema_version'] != 1:
        raise ValueError('Unsupported Godric schema version')
    if d.get('tool') != 'Bitcoin treasuries' or d.get('url') != PAGES['Godric']:
        raise ValueError('Unexpected Godric dataset')
    _date(d.get('as_of'), as_of)
    _date(d.get('holdings_scan'), as_of)
    _date(d.get('newest_row'), as_of)
    if not isinstance(d.get('holders'), list) or not d['holders']:
        raise ValueError('Missing Godric holders')
    rows, seen = [], set()
    for r in d['holders']:
        if not isinstance(r, dict):
            raise ValueError('Invalid holder object')
        category, name = r.get('group'), _text(r.get('holder'))
        counted, lower_bound = r.get('counted'), r.get('at_least')
        if category not in ('company', 'fund', 'gov', 'custodian') or type(counted) is not bool or type(lower_bound) is not bool:
            raise ValueError('Invalid holder classification')
        ticker = None if r.get('ticker') is None else _ticker(r['ticker'])
        if category == 'fund' and ticker is None:
            raise ValueError('Missing fund ticker')
        key = f'{category}:{ticker or name.casefold()}'
        if key in seen:
            raise ValueError('Duplicate Godric holder')
        seen.add(key)
        sats, observed = _sats(r.get('btc')), _date(r.get('as_of'), as_of)
        source_url = _url(r.get('filing_url') or PAGES['Godric'])
        if category == 'custodian' and counted:
            raise ValueError('Counted custody balance')
        if counted:
            rows.append(Holding(key, name, category, sats, observed, 'Godric', source_url, lower_bound))
    if {r.category for r in rows} != {'company', 'fund', 'gov'}:
        raise ValueError('Incomplete Godric categories')
    return tuple(rows)


def parse_coinbucha(raw: bytes, as_of: date) -> tuple[Holding, ...]:
    d = _load(raw)
    funds = d.get('funds')
    if d.get('series') != 'Spot bitcoin ETF holdings' or not isinstance(funds, dict) or not funds:
        raise ValueError('Unexpected CoinBucha dataset')
    rows, keys = [], set()
    for symbol, observations in funds.items():
        ticker = _ticker(symbol)
        if ticker in keys or not isinstance(observations, list) or not observations:
            raise ValueError('Duplicate or empty fund series')
        keys.add(ticker)
        seen, history = set(), []
        for r in observations:
            if not isinstance(r, dict):
                raise ValueError('Invalid fund observation')
            observed = _date(r.get('date'), as_of)
            if observed in seen:
                raise ValueError('Duplicate fund date')
            seen.add(observed)
            history.append(Holding('fund:' + ticker, FUND_NAMES.get(ticker, ticker), 'fund',
                                   _sats(r.get('btc_held')), observed, 'CoinBucha',
                                   _url(r.get('source_url')), False))
        rows.append(max(history, key=lambda r: r.observed))
    return tuple(rows)


def merge_holdings(godric: tuple[Holding, ...], coinbucha: tuple[Holding, ...]) -> tuple[Holding, ...]:
    result = {}
    for rows in (godric, coinbucha):
        seen = set()
        for r in rows:
            if r.key in seen:
                raise ValueError('Duplicate holder within source')
            seen.add(r.key)
            previous = result.get(r.key)
            if previous is not None:
                if r.category != previous.category:
                    raise ValueError('Conflicting category')
                if r.observed == previous.observed:
                    if (r.satoshis, r.lower_bound) != (previous.satoshis, previous.lower_bound):
                        raise ValueError(f'Same-date holdings conflict: {r.key}')
                    continue
                if r.observed < previous.observed:
                    continue
            result[r.key] = r
    return tuple(result[k] for k in sorted(result))


def top_ten(holdings: tuple[Holding, ...]) -> tuple[Holding, ...]:
    if len(holdings) < 10 or len({r.key for r in holdings}) != len(holdings):
        raise ValueError('Incomplete or duplicate ranking population')
    if sum(r.satoshis for r in holdings) > MAX_SATOSHIS:
        raise ValueError('Sample exceeds maximum scheduled issuance')
    return tuple(sorted(holdings, key=lambda r: (-r.satoshis, r.key))[:10])


def percent_of_max(satoshis: int) -> Fraction:
    if type(satoshis) is not int or not 0 <= satoshis <= MAX_SATOSHIS:
        raise ValueError('Invalid satoshi quantity')
    return Fraction(100 * satoshis, MAX_SATOSHIS)


def _json(value):
    return (json.dumps(value, indent=2, ensure_ascii=True, sort_keys=True) + '\n').encode('ascii')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def candidate_report(godric_raw: bytes, coinbucha_raw: bytes, as_of: date) -> bytes:
    g, c = parse_godric(godric_raw, as_of), parse_coinbucha(coinbucha_raw, as_of)
    merged = merge_holdings(g, c)
    d = _load(godric_raw)
    exclusions = sorted(set(d.get('not_counted', [])) | {r['holder'] for field in ('named_by_others', 'left_out') for r in d.get(field, [])})
    records = []
    for rank, row in enumerate(top_ten(merged), 1):
        age = (as_of - row.observed).days
        records.append(dict(row._asdict(), rank=rank, observed=row.observed.isoformat(),
                            age_days=age, stale=age > STALE_DAYS,
                            percent_of_max=str(percent_of_max(row.satoshis))))
    return _json({'status': 'candidate', 'global_ranking': False, 'as_of': as_of.isoformat(),
                  'population_count': len(merged), 'population_keys': [r.key for r in merged],
                  'coverage_limitations': exclusions, 'disclaimer': DISCLAIMER,
                  'source_sha256': {'Godric': _sha(godric_raw), 'CoinBucha': _sha(coinbucha_raw)},
                  'source_urls': PAGES, 'rights_urls': RIGHTS,
                  'source_credit': {'Godric': _text(d.get('cite')), 'CoinBucha': 'CoinBucha (coinbucha.com); individual observation dates and primary source URLs retained.'},
                  'max_satoshis': MAX_SATOSHIS, 'stale_after_days': STALE_DAYS, 'top_ten': records})


def presentation_outputs(report: bytes) -> dict[str, bytes]:
    d = json.loads(report)
    out = io.StringIO(newline='')
    fields = ['rank', 'name', 'category', 'satoshis', 'percent_of_max', 'observed', 'age_days', 'stale', 'lower_bound', 'provider', 'source_url']
    writer = csv.DictWriter(out, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
    writer.writeheader()
    for row in d['top_ten']:
        if row['name'].startswith(('=', '+', '-', '@')):
            raise ValueError('Unsafe spreadsheet label')
        writer.writerow(row)
    notes = ['# DS09 — candidate slide and speaker notes', '', d['disclaimer'], '',
             f"Snapshot reference date: {d['as_of']}; {d['population_count']} tracked institutions.", '',
             'Percentages use the exact maximum scheduled issuance, not circulating supply. Fund assets belong economically to fund investors; institutional holdings do not give proportional protocol voting power.', '',
             'Observation dates are provider-reported dates, not necessarily independently verified effective holdings dates. A stale flag means more than 30 days old; a recent download does not guarantee current holdings. Same-date numerical conflicts are rejected. Different-date observations are reconciled by latest date, not added. Parent/subsidiary and cross-entity overlaps may remain; do not infer an audited aggregate.', '',
             'Provider exclusions (some may be supplied by the other feed): ' + ', '.join(d['coverage_limitations']) + '.', '', '## Row provenance', '']
    for r in d['top_ten']:
        flags = ('; lower bound' if r['lower_bound'] else '') + ('; stale' if r['stale'] else '')
        notes.append(f"- {r['name']}: {r['observed']}, {r['provider']} ({r['source_url']}){flags}.")
    notes += ['', '## Attribution', '', d['source_credit']['Godric'], '', d['source_credit']['CoinBucha'], '',
              'Godric terms: https://godric.io/terms; CoinBucha rights: https://coinbucha.com/data and https://coinbucha.com/methodology. Original sources retain their rights. Godric source file also credits Kraken for price fields, which are not used in the ranking.', '',
              'Presenter review required: check source rights, scope, reporting dates, overlaps and chart/notes synchronization before publication.', '']
    return {'chart.csv': out.getvalue().encode('utf-8'), 'speaker-notes.md': '\n'.join(notes).encode('utf-8')}


def download(url):
    with urlopen(Request(url, headers={'User-Agent': 'btc-present/DS09 educational refresh'}), timeout=30) as response:
        if response.geturl() != url:
            raise ValueError('Unexpected source redirect')
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError('Source exceeds size limit')
        return raw


def _bundle(g, c, acquired):
    if acquired.tzinfo is None or acquired.utcoffset() is None:
        raise ValueError('UTC acquisition timestamp required')
    acquired = acquired.astimezone(timezone.utc)
    report = candidate_report(g, c, acquired.date())
    files = {RAW_NAMES['Godric']: g, RAW_NAMES['CoinBucha']: c, 'report.json': report, **presentation_outputs(report)}
    manifest = _json({'acquired_utc': acquired.isoformat(), 'files': {n: _sha(v) for n, v in files.items()}})
    return _sha(manifest), dict(files, **{'manifest.json': manifest})


def refresh(local: Path, acquired=None, fetch=download):
    g, c = (fetch(URLS[p]) for p in ('Godric', 'CoinBucha'))
    ident, files = _bundle(g, c, acquired or datetime.now(timezone.utc))
    # Keep the accepted pointer unchanged; validate before creating a candidate.
    population = set(json.loads(files['report.json'])['population_keys'])
    if not {'company:MSTR', 'fund:IBIT', 'fund:GBTC', 'fund:FBTC'} <= population:
        raise ValueError('Major reference holdings missing; inspect sources before refresh')
    local.mkdir(parents=True, exist_ok=True)
    destination = local / ident
    if destination.exists():
        verify_bundle(destination)
        return ident
    with tempfile.TemporaryDirectory(dir=local) as tmp:
        staging = Path(tmp) / 'bundle'
        staging.mkdir()
        for name, raw in files.items():
            (staging / name).write_bytes(raw)
        staging.rename(destination)
    return ident


def verify_bundle(path):
    if not re.fullmatch(r'[0-9a-f]{64}', path.name):
        raise ValueError('Invalid snapshot identifier')
    manifest = (path / 'manifest.json').read_bytes()
    if _sha(manifest) != path.name:
        raise ValueError('Snapshot manifest digest mismatch')
    acquired = datetime.fromisoformat(json.loads(manifest)['acquired_utc'])
    ident, files = _bundle((path / RAW_NAMES['Godric']).read_bytes(),
                           (path / RAW_NAMES['CoinBucha']).read_bytes(), acquired)
    if ident != path.name or any((path / name).read_bytes() != raw for name, raw in files.items()):
        raise ValueError('Snapshot regeneration mismatch')
    return ident


def accept(local: Path, ident: str):
    if not re.fullmatch(r'[0-9a-f]{64}', ident):
        raise ValueError('Invalid snapshot identifier')
    verify_bundle(local / ident)
    # Atomic pointer replacement, retaining every previous snapshot directory.
    with tempfile.NamedTemporaryFile(dir=local, delete=False) as f:
        pending = Path(f.name)
        f.write((ident + '\n').encode('ascii'))
    try:
        os.replace(pending, local / 'accepted.txt')
    finally:
        pending.unlink(missing_ok=True)


def check(root=ROOT):
    ds = json.loads((root / 'data/MANIFEST.json').read_text())['DS09']
    if cumulative_subsidy_sats(PAYING_ERAS * HALVING_INTERVAL) != MAX_SATOSHIS:
        raise ValueError('DS06 issuance denominator mismatch')
    g, c = ((root / ds['sources'][p]['path']).read_bytes() for p in ('Godric', 'CoinBucha'))
    for provider, raw in (('Godric', g), ('CoinBucha', c)):
        if _sha(raw) != ds['sources'][provider]['sha256']:
            raise ValueError('DS09 source digest mismatch')
    report = candidate_report(g, c, date.fromisoformat(ds['as_of']))
    outputs = {'report.json': report, **presentation_outputs(report)}
    for name, raw in outputs.items():
        entry = ds['outputs'][name]
        if _sha(raw) != entry['sha256'] or (root / entry['path']).read_bytes() != raw:
            raise ValueError('DS09 retained output mismatch')
    local = root / 'data/holdings-local'
    if (local / 'accepted.txt').exists():
        ident = (local / 'accepted.txt').read_text().strip()
        if not re.fullmatch(r'[0-9a-f]{64}', ident):
            raise ValueError('Invalid accepted pointer')
        verify_bundle(local / ident)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument('--refresh', action='store_true')
    actions.add_argument('--accept', metavar='SNAPSHOT_SHA256')
    actions.add_argument('--check', action='store_true')
    args = parser.parse_args()
    local = ROOT / 'data/holdings-local'
    if args.refresh:
        ident = refresh(local)
        print(f'Candidate: {local / ident}')
        print(f'Review report.json, chart.csv and speaker-notes.md; then --accept {ident}')
    elif args.accept:
        accept(local, args.accept)
        print('Local snapshot selected; nothing published.')
    else:
        check()
        print('DS09: PASS')


if __name__ == '__main__':
    main()
