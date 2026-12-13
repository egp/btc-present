# Historical data candidates — M04 research notes

Candidate sources identified 2026-12-13. DS01 has been acquired and independently validated; see [dataset documentation](../data/README.md). Other candidates are not accepted datasets. Validate definitions, coverage, data provenance, reuse terms and transformation methodology before retaining or publishing data.

| Series | Candidate source | Coverage and caveat |
|---|---|---|
| All-items CPI-U | [FRED CPIAUCNS](https://fred.stlouisfed.org/series/CPIAUCNS) | DS01 retained monthly snapshot 1945–2025; exact monthly means; October 2025 missing |
| Savings account rates | [1971 President's Commission report](https://fraser.stlouisfed.org/files/docs/historical/presidents_commission/hunt_commission_report_1971.pdf) | Annual rates by institution type 1945–1970; archival extraction and verification pending |
| Passbook savings | [Federal Reserve Bulletin May 1971](https://fraser.stlouisfed.org/title/federal-reserve-bulletin-62/may-1971-21437/fulltext) | Candidate archival surveys for earlier decades; continuity and definitions not established |
| Savings account APY | [Bankrate BRMSA0101](https://fred.stlouisfed.org/series/BRMSA0101) | Annual 1987 onward; survey methodology and data redistribution rights require review |
| FDIC savings | [SAVNRNJ](https://fred.stlouisfed.org/series/SAVNRNJ), [SNDR](https://fred.stlouisfed.org/series/SNDR) | 2009–2021 and 2021 onward; methodology changes must not be hidden |
| White bread per pound | [BLS historical CPI article](https://www.bls.gov/opub/mlr/2014/article/one-hundred-years-of-price-change-the-consumer-price-index-and-the-american-inflation-experience.htm), [1946–1947 BLS bulletin](https://fraser.stlouisfed.org/title/retail-prices-food-3963/retail-prices-food-1946-1947-494945/fulltext), [APU0000702111](https://fred.stlouisfed.org/series/APU0000702111) | 1947 historical observations; modern series starts 1980; earlier continuity and definition comparability unknown |
| Gasoline | [EIA historical prices](https://www.eia.gov/totalenergy/data/annual/showtext.php?t=ptb0524) | 1949–2011; earlier and later comparable sources needed |
| Gold | [MeasuringWorth historical gold prices](https://www.measuringworth.com/datasets/gold/result.php), [World Gold Council](https://www.gold.org/goldhub/data/gold-prices) | Distinguish official from market prices, historical US ownership restrictions, unit (troy ounce), and market/aggregation definitions |
| Bitcoin USD price | Archived early quotations and exchange histories | No pre-2009 observations; early quoted rates not necessarily representative traded prices; select and verify dataset at M04 |

## Proposed transformations

For a reference good with USD price P(t), and an asset with USD price A(t) per standard unit, the number of units of the good purchasable per asset unit is A(t)/P(t). Use USD per dollar = 1, gold per troy ounce, BTC per bitcoin. Compare normalized indices on common valid observation dates, with a 1947 baseline for USD/gold and a separately identified common baseline for all three when possible. Show missing observations as missing rather than zero. Retain original units and consider logarithmic axes for large ranges. A single good is not equivalent to CPI; price observations may reflect changes in quality, regional coverage and product definitions.

For a nominal savings return r(t) and CPI inflation i(t), real return is (1+r(t))/(1+i(t))-1. Compound aligned period factors to compare cumulative balances. Do not assert that sampled quoted APY equals the realized return of an actual account. Document whether annual rates and CPI are aligned to calendar-year or annual-average conventions; use latest complete periods consistently. Present exclusions of taxes, fees and withdrawals explicitly.
