# Historical data candidates — M04 research notes

Candidate sources identified 2026-12-13. DS01 is frozen; DS02 accepted sources are retained with documented gaps; see [dataset documentation](../data/README.md). Other candidates are not accepted datasets. Validate definitions, coverage, data provenance, reuse terms and transformation methodology before retaining or publishing data.

| Series | Candidate source | Coverage and caveat |
|---|---|---|
| All-items CPI-U | [FRED CPIAUCNS](https://fred.stlouisfed.org/series/CPIAUCNS) | DS01 retained monthly snapshot 1945–2025; exact monthly means; October 2025 missing |
| Savings account rates | [1971 President's Commission report](https://fraser.stlouisfed.org/files/docs/historical/presidents_commission/hunt_commission_report_1971.pdf) | Insured commercial-bank rates 1945–1970 transcribed; analysis 1950–1970 only; printed 1948 label correction documented |
| Passbook savings | [Federal Reserve Bulletin May 1971](https://fraser.stlouisfed.org/title/federal-reserve-bulletin-62/may-1971-21437/fulltext) | Research discontinued under KeepItSimple; no accepted 1971–2008 annual series |
| Savings account APY | [Bankrate BRMSA0101](https://fred.stlouisfed.org/series/BRMSA0101) | EXCLUDED: copyrighted; no permission requests or derived charts |
| FDIC savings | [SAVNRNJ](https://fred.stlouisfed.org/series/SAVNRNJ), [SNDR](https://fred.stlouisfed.org/series/SNDR) | Retained weekly and monthly snapshots; analytical years 2010–2020 and 2022–2025; partial 2009 and transition 2021 excluded |
| White bread per pound | [BLS historical CPI article](https://www.bls.gov/opub/mlr/2014/article/one-hundred-years-of-price-change-the-consumer-price-index-and-the-american-inflation-experience.htm), [1946–1947 BLS bulletin](https://fraser.stlouisfed.org/title/retail-prices-food-3963/retail-prices-food-1946-1947-494945/fulltext), [APU0000702111](https://fred.stlouisfed.org/series/APU0000702111) | 1947 historical observations; modern series starts 1980; earlier continuity and definition comparability unknown |
| Gasoline | [EIA historical prices](https://www.eia.gov/totalenergy/data/annual/showtext.php?t=ptb0524) | 1949–2011; earlier and later comparable sources needed |
| Gold | [MeasuringWorth historical gold prices](https://www.measuringworth.com/datasets/gold/result.php), [World Gold Council](https://www.gold.org/goldhub/data/gold-prices) | Distinguish official from market prices, historical US ownership restrictions, unit (troy ounce), and market/aggregation definitions |
| Bitcoin USD price | Archived early quotations and exchange histories | No pre-2009 observations; early quoted rates not necessarily representative traded prices; select and verify dataset at M04 |
| M1/M2 (DS07) | [M1SL](https://fred.stlouisfed.org/series/M1SL), [M2SL](https://fred.stlouisfed.org/series/M2SL) | Candidate; document May 2020 M1 redefinition |
| Federal debt (DS08) | [Treasury historical debt](https://fiscaldata.treasury.gov/datasets/historical-debt-outstanding/), [GFDEGDQ188S](https://fred.stlouisfed.org/series/GFDEGDQ188S) | Candidate; align fiscal-year dates and GDP definitions |

Only public-domain or openly licensed data permitting redistribution are eligible. Leave gaps and exclude permission-dependent sources.

## Proposed transformations

For a reference good with USD price P(t), and an asset with USD price A(t) per standard unit, the number of units of the good purchasable per asset unit is A(t)/P(t). Use USD per dollar = 1, gold per troy ounce, BTC per bitcoin. Compare normalized indices on common valid observation dates, with a 1947 baseline for USD/gold and a separately identified common baseline for all three when possible. Show missing observations as missing rather than zero. Retain original units and consider logarithmic axes for large ranges. A single good is not equivalent to CPI; price observations may reflect changes in quality, regional coverage and product definitions.

For a nominal savings return r(t) and CPI inflation i(t), real return is (1+r(t))/(1+i(t))-1. Compound aligned period factors to compare cumulative balances. Do not assert that sampled quoted APY equals the realized return of an actual account. Document whether annual rates and CPI are aligned to calendar-year or annual-average conventions; use latest complete periods consistently. Present exclusions of taxes, fees and withdrawals explicitly.
