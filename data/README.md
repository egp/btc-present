# Historical datasets

`MANIFEST.json` records retained inputs and derived output fingerprints. Raw files are immutable snapshots; a changed source requires a new, reviewed snapshot and updated provenance. All transformations and checks run offline using the Python standard library.

## DS01 — CPI-U

Source: U.S. Bureau of Labor Statistics, Consumer Price Index for All Urban Consumers: All Items in U.S. City Average (CPIAUCNS), retrieved from [FRED](https://fred.stlouisfed.org/series/CPIAUCNS), Federal Reserve Bank of St. Louis, 2026-12-13. Underlying BLS data are public domain; see [BLS copyright policy](https://www.bls.gov/opub/copyright-information.htm) and [FRED attribution guidance](https://fred.stlouisfed.org/help/graphs/share-my-fred-graph/cite/).

The original monthly CSV covers January 1945 through December 2025. October 2025 is missing; the 2025 mean uses 11 observations, not an estimate for the missing month. Other years use 12 observations. The annual values are computed from published monthly values and may differ slightly from rounded published annual indices. CPI measures a representative urban consumer basket, not every household's experience.

The derived CSV has year, contributing month count, annual CPI, purchasing power of $1 in 1945 dollars, and nominal cost of a $100 CPI-indexed basket from 1945. Numerical measures are exact rational strings (integer or numerator/denominator); use `Fraction` to read them. Round only for presentation. A ratio of annual means is not a December-to-December inflation measure.

From the repository root, reproduce or verify the derived file:

```sh
python3 scripts/transform_cpi.py
python3 scripts/transform_cpi.py --check
python3 -m unittest discover -s tests -q
```

The unit tests also verify the retained raw and derived bytes against the manifest and recompute the derived CSV. No network refresh occurs in CI.

## DS02 — Savings interest

Three government sources: [Hunt Commission report](https://fraser.stlouisfed.org/files/docs/historical/presidents_commission/hunt_commission_report_1971.pdf#page=155), Appendix Table 4, printed page 146, insured commercial banks (transcription); FDIC [SAVNRNJ](https://fred.stlouisfed.org/series/SAVNRNJ) and [SNDR](https://fred.stlouisfed.org/series/SNDR) via FRED. Numerical data are public domain; attribute original providers and FRED. Bankrate is excluded; no redistribution permission is sought.

The raw Hunt transcription retains 1945–1970, including a separately recorded inferred correction of a printed 1945 label to 1948. Analysis begins in 1950. The FDIC weekly series is validated by Monday–Sunday coverage, retaining actual dates including holiday shifts; the annual mean groups observations by their recorded calendar year. The monthly series retains the original decimal strings including apparent serialization artifacts. No numerical normalization is applied. The FDIC revised its weighting and institutional coverage in April 2021. Exclude partial 2009 and transition 2021; no accepted 1971–2008 series. Do not connect or compound across gaps or changes of source.

The 36 analytical rows cover 1950–1970, 2010–2020 and 2022–2025. For each contiguous segment, start a hypothetical $100 balance at the preceding year's annual-average CPI (1949, 2009 or 2021); apply each year's rate as an illustrative annual return before taxes, fees and withdrawals. FDIC rates are arithmetic averages of quoted annual rates, not realized returns. Inflation uses ratios of annual CPI means (including the 11-month 2025 exception), not end-of-year CPI. Real and cash balances are expressed in each segment's own baseline-year dollars. Compare periods separately, not as a single investment history. All numerical outputs are exact rational strings.

```sh
python3 scripts/transform_savings.py
python3 scripts/transform_savings.py --check
```

DS02 regression tests verify retained source and output fingerprints and deterministic regeneration offline.

## DS03 — White bread prices

Historical BLS observations are transcribed from US Census Bureau [Historical Statistics, 1975](https://www.census.gov/library/publications/1975/compendia/hist_stats_colonial-1970.html), series E188, printed page 213 (1947–1970), and [Statistical Abstract, 1978](https://www2.census.gov/library/publications/1978/compendia/statab/99ed/1978-06.pdf#page=62), table 801, printed page 497 (1971–1977). The source tables agree in the overlapping years 1965 and 1970. Historical prices are retained in cents per pound with a row-level source identifier. Modern BLS white pan bread monthly prices in USD per pound are retained from [FRED APU0000702111](https://fred.stlouisfed.org/series/APU0000702111), 1980–2025. These BLS government observations are public domain; attribute BLS, Census Bureau and FRED.

The derived CSV covers 1947–2025 with 79 rows, 77 valid annual prices and explicit missing rows for 1978 and 1979. No accepted observations for those two years are used; no interpolation or zero-valued prices. Historical rows count as one annual observation, not one month; modern rows count contributing months (12 except 2025, which uses 11 because October is missing). Source identifiers mark the historical and modern boundaries. Changes in sampling and product definitions limit comparability; do not portray the series as a homogeneous long-run price index or connect a chart across the missing years. Bread is a single-good purchasing-power reference, not a measure of general inflation.

Prices use USD per pound; pounds per USD is the reciprocal of the price, and the purchasing-power index is 100 times the 1947 price divided by the annual price. All numerical measures are exact rational strings. Missing price and index fields are empty, with zero contributing observations. Gold and BTC comparisons remain deferred to DS04/DS05.

```sh
python3 scripts/transform_bread.py
python3 scripts/transform_bread.py --check
```

DS03 tests verify source fingerprints, coverage, exact transformations, and retained output bytes offline.

## DS04 — Gold prices

Sources: USGS [Data Series 140](https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140), Gold worksheet column G (1975–2022), and [Mineral Commodity Summaries 2026, Gold](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-gold.pdf) (2023–2024). The USGS government-produced numerical estimates are attributed to USGS; the source CSV preserves the original units and source identifiers. DS140 nominal unit values are market-price-based estimates using Engelhard quotations, not retail bullion prices. Overlap checks for 2021 and 2022 agree within 0.1%. Original workbook fingerprint is in the manifest. World Bank data are excluded because unrestricted third-party redistribution rights were not established.

The 50 annual observations run from 1975 (approved starting year) through 2024. The preliminary 2025 estimate based on January–November is excluded. Convert USD per metric ton to USD per troy ounce using exactly 31.1034768 grams per troy ounce and one million grams per metric ton. Original source precision remains limited. Join the verified DS03 annual price by year to calculate pounds of bread per troy ounce and normalize to 1975 = 100. Gold prices remain present in 1978–1979, but bread-based values are blank. Do not interpolate or connect across these gaps. When comparing USD and gold indices, rebase USD to 1975; the DS03 standalone index remains 1947 = 100. All derived numerical fields are rational strings.

```sh
python3 scripts/transform_gold.py
python3 scripts/transform_gold.py --check
```

DS04 checks verify the raw and derived fingerprints and the retained DS03 dependency, including regeneration from its original inputs.

## Licensing notices

See the root [LICENSE](../LICENSE) for source-specific rights. DS05 Coin Metrics Community API data is subject to CC BY-NC 4.0; applicable transformations and published charts must preserve attribution and identify changes. DS01–DS04 and DS07 public-domain source data are not subject to this noncommercial restriction.

## DS05 — Bitcoin exchange rates

Source: Coin Metrics, Inc., [Community API](https://community-api.coinmetrics.io/v4/timeseries/asset-metrics), btc PriceUSD daily UTC, retrieved 2026-12-14. CC BY-NC 4.0; see root LICENSE. Modifications: annual aggregation, reciprocal exchange rates, bread purchasing power and normalized comparison. The raw snapshot contains 5,646 consecutive daily prices from July 18, 2010 through December 31, 2025. The isolated 2009 quotation is historical context, not part of the market series; its citation must be verified before publication.

Annual prices are exact arithmetic means; sats/USD is 100 million divided by the annual mean, not a mean of daily reciprocals. The 167-day partial 2010 aggregate is retained but excluded from bread purchasing power. Complete BTC years 2011–2025 use annual bread prices (2025 uses 11 bread months). The separate common comparison covers 2011–2024, with USD, gold and BTC bread purchasing-power indices each normalized to 2011 = 100. Do not infer constant purchasing power or future returns. All numerical price and index fields are exact rational strings.

```sh
python3 scripts/transform_bitcoin.py
python3 scripts/transform_bitcoin.py --check
```

## DS06 — Bitcoin theoretical monetary issuance

Sources: [Bitcoin Core `GetBlockSubsidy`](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp), [mainnet consensus parameters](https://github.com/bitcoin/bitcoin/blob/master/src/kernel/chainparams.cpp), and [BIP 42](https://github.com/bitcoin/bips/blob/master/bip-0042.mediawiki). DS06 is an independent calculation of consensus rules, not imported blockchain observations or copied implementation. BIP 42 is public domain; the original project material license remains undecided. No Coin Metrics input or restriction applies to this calculation.

Start with 5,000,000,000 satoshis per block at height zero. Halve using integer truncation every 210,000 blocks. The last positive subsidy is one satoshi at height 6,929,999; the subsidy is zero at and after 6,930,000. The theoretical cumulative cap including genesis is 2,099,999,997,690,000 satoshis (20,999,999.9769 BTC). Subtracting the unspendable 50 BTC genesis subsidy gives an upper bound of 20,999,949.9769 BTC; this is not measured spendable or circulating supply. Unclaimed subsidies, provably unspendable outputs and lost keys can further reduce usable supply. Transaction fees transfer existing coins and are not new issuance.

The derived CSV contains 33 finite paying eras and one open-ended zero-subsidy era (empty end height). Start and end heights are inclusive. Cumulative columns describe the end of each era (for the zero era, the fixed terminal total). Nominal elapsed days at the start of an era equal its start height divided by 144, assuming 600 seconds per block; the field is an exact rational string. Actual block production varies, so calendar projections, including approximately 2140, are not consensus deadlines. Use block height as the primary independent variable. For a cumulative chart starting before genesis, use zero at the pre-genesis boundary; do not label an era-end cumulative total as its start-height value. Predictable issuance does not imply stable purchasing power.

```sh
python3 scripts/transform_issuance.py
python3 scripts/transform_issuance.py --check
```

DS06 tests verify halving boundaries, integer truncation, inclusive cumulative totals, genesis exclusion, nominal time, deterministic serialization, manifest digest and retained output integrity. No raw source file, third-party package or network access is required.

## DS07 — Monetary aggregates

Source: Board of Governors of the Federal Reserve System (US), [M1SL](https://fred.stlouisfed.org/series/M1SL) and [M2SL](https://fred.stlouisfed.org/series/M2SL) via FRED, retrieved 2026-12-14. Public domain: citation requested. Both snapshots contain 804 consecutive monthly observations (January 1959–December 2025), in billions of USD, seasonally adjusted. The M1 definition changed in May 2020 to include savings deposits; reclassification alone did not create money or increase M2. Retain the original observations; exclude 2020 from annual M1 analytical fields. Do not calculate M1 growth across the definition break. Old M1 segment baseline 1959 = 100; new M1 segment baseline 2021 = 100.

The 67 annual rows include full-year nominal M2 means, indices (1959 = 100) and annual-average growth. For M2/CPI comparisons use matching months from DS01, which is not seasonally adjusted. All years through 2024 use 12 months; 2025 excludes October for both M2 and CPI. Matched annual growth in 2025 uses the same 11 months in 2024, not the retained full-year 2024 mean. CPI and matched M2 indices use 1959 = 100. Real M2 is matched nominal M2 times 1959 CPI divided by current CPI, expressed in billions of 1959 USD; real M2 index uses the 1959 M2 baseline. This is an aggregate deflated stock, not household purchasing power. Annual-average growth is not December-to-December growth. No causal or proportional relationship between monetary expansion and inflation is assumed. Numerical measures are exact rational strings; missing M1 and initial growth fields are empty.

```sh
python3 scripts/transform_money.py
python3 scripts/transform_money.py --check
```

DS07 tests verify retained source and output digests, DS01 input and derived dependency integrity, exact arithmetic and deterministic regeneration offline.

## DS08 — Federal debt

Source: [OMB FY 2027 Historical Tables, Table 7.1](https://www.govinfo.gov/app/details/BUDGET-2027-TAB/BUDGET-2027-TAB-8-1), acquired 2026-12-14; US government public-domain observations. Retain original workbook (1940–2025 and 1976 transition quarter); extract with standard-library ZIP/XML. Amounts are millions of USD; independently rounded components may differ from published totals by $1 million. GDP ratios are retained at published 0.1 percentage-point precision, not binary serialization artifacts.

Analysis includes 81 fiscal-year observations (1945–2025) and the transition quarter (TQ). June 30 through FY 1976, September 30 for TQ and from FY 1977. Real gross and public debt use corresponding DS01 monthly CPI, expressed in June 1945 USD. TQ is three months after FY 1976; FY 1977 is 15 months after FY 1976, not an ordinary annual interval. Annual nominal and real gross growth are blank for 1945, TQ and 1977. `months_since_previous_fy` refers to the preceding fiscal-year end, not the preceding CSV row. Published debt/GDP ratios use OMB definitions. Debt is not money supply. All numerical calculations use exact rational arithmetic.

```sh
python3 scripts/transform_debt.py
python3 scripts/transform_debt.py --check
```

The independent [U.S. Debt Clock](https://www.usdebtclock.org/) is a supplementary link, not a source for DS08.

## DS09 — Identified institutional Bitcoin holdings

Source snapshots dated 2026-12-14: [Godric Bitcoin treasuries](https://godric.io/bitcoin-treasuries) and [CoinBucha spot ETF holdings](https://coinbucha.com/data). Source files, output files and SHA-256 fingerprints are recorded in the manifest. Godric original JSON has no final LF; CI03 permits only its exact audited digest so the raw bytes are not rewritten. Godric permits reuse of its published data with credit and links, including the source citation and original sources (see [terms](https://godric.io/terms) and [reuse guidance](https://godric.io/data#reuse)); its price fields credit Kraken and are not used in the ranking. CoinBucha permits reuse of its own work with attribution, observation dates and original-source links; third-party terms continue to apply (see [data rights](https://coinbucha.com/data) and [terms](https://coinbucha.com/methodology)). Recheck rights before publication of each new snapshot; omit ineligible material rather than seek permission.

The initial candidate covers 38 distinct tracked institutions, not global ownership. Keep counted companies, funds and governments; omit custody-only balances and unverified third-party address attributions. Reconcile fund tickers by latest provider-reported observation date; matching-date conflicting amounts are rejected. Exact satoshis and rational percentages use the DS06 theoretical maximum of 2,099,999,997,690,000 satoshis. Do not infer beneficial ownership or voting power. The provider's exclusions, mixed reporting dates, lower bounds and observations older than 30 days are disclosed. Some excluded names may be covered by the other source. Parent/subsidiary or cross-entity overlap cannot be completely ruled out. Do not infer an audited aggregate or comprehensive ranking. Generated chart and speaker notes share one snapshot.

### Controlled pre-presentation refresh

Run within 24 hours before Part I, from the repository root:

```sh
python3 scripts/refresh_holdings.py --refresh
```

The command downloads both approved endpoints without credentials, validates data, and creates a content-addressed local candidate directory in `data/holdings-local/`. Inspect its `manifest.json`, `report.json`, `chart.csv` and `speaker-notes.md`. The manifest records UTC acquisition time and hashes; observation dates can be substantially earlier. Check terms, omissions, stale observations and overlaps, and confirm that the chart and notes convey the limitations. A failed download or invalid source leaves the selected snapshot unchanged. The refresh requires the Strategy, IBIT, GBTC and FBTC reference keys to detect major source regressions. If coverage changes legitimately, review the adapter and its tests rather than bypass the gate.

Select the reviewed candidate using its printed SHA-256 identifier:

```sh
python3 scripts/refresh_holdings.py --accept SNAPSHOT_SHA256
python3 scripts/refresh_holdings.py --check
```

Replace `SNAPSHOT_SHA256` with the actual printed identifier. Acceptance atomically updates a local selection pointer and preserves prior directories. It does not update Google Slides, commit or publish data. Use the selected chart and notes together when updating Part I and supplementary materials, retaining attribution and the date. Local refresh directories are Git-ignored; any publication requires separate reviewed changes. The original regression fixtures remain unchanged and `--check` needs no network. Live refresh verified on Zephyr on 2026-12-14.
