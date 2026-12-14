# Current Status

As of 2026-12-14. Requirements and both presentation outlines v1.0 approved; both outline freezes verified; M04 data acquisition closed; M05 chart development next.

## Repository

- Remote: https://github.com/egp/btc-present (public).
- SSH origin: `git@github.com:egp/btc-present.git`.
- Branch: `main`.
- Independent local repository root, metadata, origin and branch verified.
- Parent repository does not track the presentation directory.

## Milestones

| ID | Status |
|---|---|
| M00 | CLOSED — repository isolation and parent exclusion verified; baseline `970dda6` committed and pushed |
| M01a | CLOSED — local tests 22/22; [GitHub Actions run #1](https://github.com/egp/btc-present/actions/runs/49138465528) at `b1fd434`: nine checks pass, 22 tests pass, traceability deferred |
| M01 | CLOSED — presenter approved v1.0, including revised R35; commit `1a9f14a`, [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49141052408) |
| M03 | CLOSED — Part II outline v1.0; local GREEN and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49152044488) at `43df6aa` |
| M02 | CLOSED — Part I v1.0; local GREEN and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49152814983) at `4302f02`; 41-row traceability matrix established |
| M04 | CLOSED — DS01 CLOSED at `552410d`, local GREEN (40 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49157161530); DS02 CLOSED at `c35f468`, local GREEN (57 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49161039268); DS03 CLOSED at `aab6263`, local GREEN (72 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49316156288); DS04 CLOSED at `72c9261`, local GREEN (86 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49340307651); DS05 CLOSED at `6d62adc`, local GREEN (102 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49347261942); DS06 CLOSED at `81a538f`, local GREEN (116 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49349216062); DS07 CLOSED at `211b0ba`, local GREEN (132 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49352802061); DS08 CLOSED at `157d646`, local GREEN (148 tests, 10 CI checks) and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49355997913); DS09 CLOSED at `4e40c03`, local GREEN (170 tests, 10 CI checks), live refresh verified on Zephyr and [remote CI GREEN](https://github.com/egp/btc-present/actions/runs/49363107381) |
| M05 | NEXT — chart development |
| M06–M18 | Pending |

## Next checkpoint

M04 CLOSED. Next: M05 chart development. Use public-domain or openly licensed data only; exclude permission-dependent sources and retain documented gaps. Traceability is a coverage plan, not release evidence; complete substantive coverage review before release. Develop speaker notes in parallel with every main and supplementary slide (D43); preserve the 40-minute budgets. Prepare an indexed supplementary slide per FAQ and consider a separate FAQ handout. Run local validation and tests and review/update metadata before every push.

## Known limitations

DS01 retains exact monthly-derived annual means and one documented missing month. DS02 uses separate 1950–1970, 2010–2020 and 2022–2025 segments; no accepted 1971–2008 series, partial 2009 and transition 2021 excluded. Savings returns are illustrative. Bankrate excluded. DS03 retains 1947–1977 and 1980–2025 prices with explicit missing years 1978–1979 and 11 contributing months in 2025; historical sampling comparability is limited. DS04 uses USGS gold unit-value estimates for 1975–2022 and compatible published prices for 2023–2024; excludes preliminary 2025 and permission-dependent World Bank data. Bread purchasing power is missing in 1978–1979. DS05 retains daily prices from 2010-07-18 through 2025-12-31; 2010 is partial and excluded from bread comparison; 2009 quotation is separate historical context, not a market series. Common comparison 2011–2024; 2025 bread uses 11 months. DS06 generates the theoretical mainnet subsidy schedule by block height; nominal time projections are approximate and scheduled totals are not measured circulating or spendable supply. DS07 uses separate M1 definition segments (1959–2019 and 2021–2025), excludes transition 2020 from comparable annual M1 fields, retains all nominal M2 months and aligns M2/CPI comparisons to 11 months in 2025, including the same 2024 months for matched growth. DS08 uses OMB fiscal-year debt and published GDP ratios for 1945–2025 with 1976 transition quarter; real amounts use fiscal-year-end monthly CPI in June 1945 dollars. No annual growth for 1945, TQ or 1977. DS09 ranks a deliberately incomplete sample of identified institutional holdings; source dates vary, stale observations and lower bounds are disclosed, and custody-only and unverified third-party balances are excluded. Same-date conflicts fail validation; differing dates use latest observations. Live refresh requires presenter review of source rights, coverage and slide/notes before publication; local candidates and selected snapshots remain outside CI and Git. Historical claims, pricing data, active-node estimates, software details and public resource links require verification. Part II is dense; use supplementary Q&A slides rather than rushing delivery. GitHub public distribution is established as a requirement; GitHub Pages is optional and not yet configured. The initial bibliography is drafted; further sources and claim-level citations are pending. Root LICENSE records third-party rights, including Coin Metrics CC BY-NC 4.0; original project material license remains undecided. Presenter authorizes publishing their reporting email; confirm exact address before insertion rather than inferring it from Git metadata. Question-bank priorities are provisional; presenter readiness for the original 40 questions has been assessed privately, and Q41 remains unassessed. Answer drafts are not yet incorporated into repository materials. Other candidate historical sources are identified but their data and reuse terms are not yet validated. Both outlines are approved; neither presentation is approved for release.
