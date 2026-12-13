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
