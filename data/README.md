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
