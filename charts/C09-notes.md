# C09 — Bread purchasing power: dollar, gold and Bitcoin

Placement: Part I, I.7. Chart interpretation draft, not a timed slide.

- Objective: compare changes in the amount of white bread purchasable with one dollar, one troy ounce of gold and one bitcoin. Set each asset’s own 2011 purchasing power to 100; equal baseline indices do not mean equal starting amounts of bread.
- In 2024 the dollar index is 73.32, gold 111.25, and Bitcoin 857,412.94. The dollar buys 73.3% as much bread as at the baseline; gold buys 1.11 times as much and Bitcoin 8,574 times as much. These are historical endpoint comparisons, not a forecast. Bitcoin also experienced large declines and early thin markets.
- The common logarithmic axis uses equal vertical distances for equal ratios. The dollar and gold lines are compressed by Bitcoin’s much larger range; use C07 for more detail about those two assets (different 1975 baseline and period).
- USD index = 100 × 2011 bread price / annual bread price. Gold and BTC indices multiply that index by the corresponding annual asset price / its 2011 price. Join by year, independently verify retained common indices, and use exact rational arithmetic until display. Ratios of annual mean prices are not averages of daily purchasing power.
- 14 matched annual observations from 2011 through 2024. Exclude 2010 partial Bitcoin coverage and the separate 2009 cost quotation. Exclude 2025 because preliminary gold data are not accepted into DS04.
- White bread is one commodity, not a general CPI basket. Outcomes depend on the selected period, baseline and commodity; annual averages obscure within-year volatility. USGS unit-value estimates are not retail prices. Trading fees, spreads, storage costs and taxes are not included.

Sources and rights:

- BLS white bread prices via FRED, DS03: https://fred.stlouisfed.org/series/APU0000702111
- USGS DS04 Data Series 140: https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140
- USGS Mineral Commodity Summaries 2026: https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-gold.pdf
- Coin Metrics Community API, PriceUSD, DS05: https://coinmetrics.io/
- Coin Metrics data licensed CC BY-NC 4.0: https://creativecommons.org/licenses/by-nc/4.0/
- Modifications: annual means of daily Bitcoin prices, annual bread price ratios, common-period normalization to 2011 = 100 and chart visualization.
