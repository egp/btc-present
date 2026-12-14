# Historical data candidates — M04 research notes

Candidate sources identified 2026-12-13. DS01–DS08 are frozen; DS09 candidate source snapshots are retained; see [dataset documentation](../data/README.md). Other candidates are not accepted datasets. Validate definitions, coverage, data provenance, reuse terms and transformation methodology before retaining or publishing data.

| Series | Candidate source | Coverage and caveat |
|---|---|---|
| All-items CPI-U | [FRED CPIAUCNS](https://fred.stlouisfed.org/series/CPIAUCNS) | DS01 retained monthly snapshot 1945–2025; exact monthly means; October 2025 missing |
| Savings account rates | [1971 President's Commission report](https://fraser.stlouisfed.org/files/docs/historical/presidents_commission/hunt_commission_report_1971.pdf) | Insured commercial-bank rates 1945–1970 transcribed; analysis 1950–1970 only; printed 1948 label correction documented |
| Passbook savings | [Federal Reserve Bulletin May 1971](https://fraser.stlouisfed.org/title/federal-reserve-bulletin-62/may-1971-21437/fulltext) | Research discontinued under KeepItSimple; no accepted 1971–2008 annual series |
| Savings account APY | [Bankrate BRMSA0101](https://fred.stlouisfed.org/series/BRMSA0101) | EXCLUDED: copyrighted; no permission requests or derived charts |
| FDIC savings | [SAVNRNJ](https://fred.stlouisfed.org/series/SAVNRNJ), [SNDR](https://fred.stlouisfed.org/series/SNDR) | Retained weekly and monthly snapshots; analytical years 2010–2020 and 2022–2025; partial 2009 and transition 2021 excluded |
| White bread per pound (DS03) | [Census Historical Statistics, E188](https://www.census.gov/library/publications/1975/compendia/hist_stats_colonial-1970.html), [Census Statistical Abstract 1978, Table 801](https://www2.census.gov/library/publications/1978/compendia/statab/99ed/1978-06.pdf#page=62), [APU0000702111](https://fred.stlouisfed.org/series/APU0000702111) | Retained 1947–1977 and 1980–2025; 1978–1979 not accepted; historical and modern sampling definitions may differ; 2025 uses 11 months |
| Gasoline | [EIA historical prices](https://www.eia.gov/totalenergy/data/annual/showtext.php?t=ptb0524) | 1949–2011; earlier and later comparable sources needed |
| Gold (DS04) | [USGS DS140](https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140), [MCS 2026 Gold](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-gold.pdf) | 1975–2024; market-price-based estimates; 2025 preliminary estimate excluded; World Bank series excluded under licensing policy |
| Bitcoin USD price | [Coin Metrics Community Data](https://github.com/coinmetrics/data) | DS05 daily 2010-07-18–2025-12-31; CC BY-NC 4.0; isolated 2009 quotation separate; common comparison 2011–2024 |
| Bitcoin monetary issuance (DS06) | [Bitcoin Core subsidy rules](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp), [mainnet parameters](https://github.com/bitcoin/bitcoin/blob/master/src/kernel/chainparams.cpp), [BIP 42](https://github.com/bitcoin/bips/blob/master/bip-0042.mediawiki) | Deterministic 33 paying eras plus open-ended zero era; scheduled upper bound, not circulating supply; nominal time only |
| M1/M2 (DS07) | [M1SL](https://fred.stlouisfed.org/series/M1SL), [M2SL](https://fred.stlouisfed.org/series/M2SL) | Retained monthly 1959–2025; public domain, citation requested; M1 definition break May 2020; omit 2020 annual M1; matched M2/CPI months in 2025 |
| Federal debt (DS08) | [OMB FY 2027 Table 7.1](https://www.govinfo.gov/app/details/BUDGET-2027-TAB/BUDGET-2027-TAB-8-1) | Retained workbook, 1940–2025; analysis 1945–2025 plus TQ; fiscal-year-end CPI; published GDP ratios |
| Institutional Bitcoin holdings (DS09) | [Godric](https://godric.io/bitcoin-treasuries), [CoinBucha](https://coinbucha.com/data) | Dated scoped sample; retained 2026-12-14 fixtures; incomplete population and mixed observation dates; source-specific attribution and reuse terms; refresh and presenter review required |

Only public-domain or openly licensed data permitting redistribution are eligible. Leave gaps and exclude permission-dependent sources.

## Proposed transformations

For a reference good with USD price P(t), and an asset with USD price A(t) per standard unit, the number of units of the good purchasable per asset unit is A(t)/P(t). Use USD per dollar = 1, gold per troy ounce, BTC per bitcoin. Compare normalized indices on common valid observation dates, with a 1975 baseline for USD/gold (USD-only bread comparison retains 1947) and a separately identified common baseline for all three when possible. Show missing observations as missing rather than zero. Retain original units and consider logarithmic axes for large ranges. A single good is not equivalent to CPI; price observations may reflect changes in quality, regional coverage and product definitions.

For a nominal savings return r(t) and CPI inflation i(t), real return is (1+r(t))/(1+i(t))-1. Compound aligned period factors to compare cumulative balances. Do not assert that sampled quoted APY equals the realized return of an actual account. Document whether annual rates and CPI are aligned to calendar-year or annual-average conventions; use latest complete periods consistently. Present exclusions of taxes, fees and withdrawals explicitly.
