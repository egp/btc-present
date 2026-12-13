# Decision Log

## Established by the presenter

| ID | Decision | Rationale |
|---|---|---|
| D01 | Two sessions, each 40 minutes plus 20 minutes Q&A | Reduce technical density |
| D02 | Educational, not promotional | Avoid any impression of solicitation |
| D03 | Prepared screenshots rather than live demonstration | Control timing and reduce presentation failure risk |
| D04 | Google Slides | Presentation authoring platform |
| D05 | One double-sided sheet per session | Concise printed reference |
| D06 | Historical baseline of 1945; include sats/USD | Relate monetary change to attendees' lifetimes |
| D07 | Include digital custody, trust, consensus changes, double-spending and multisignature | Explain the economic and technical foundations |
| D08 | Public resources and QR codes | Make materials accessible after the sessions |
| D09 | Repository egp/btc-present | Presenter-selected project identity |
| D17 | Local exclusion in parent repository | Implemented and verified; prevents inadvertent staging |
| D19 | Establish CI before requirements freeze | Presenter approved sequencing; structural gate supports subsequent milestones |
| D21 | GitHub for public distribution; Google Slides for authoring | Public presentation PDFs, handouts and bibliography accessible without Google account or public Google document sharing |
| D22 | Initial bibliography: Alden, Ammous and Nakamoto | Presenter-selected foundational reading; claim-level references maintained separately |

## Proposed implementation decisions — pending review

| ID | Proposal | Rationale |
|---|---|---|
| D10 | Dedicated Signet wallet for screenshots | Avoid real funds and private financial information |
| D11 | Markdown canonical source; Google Slides authoring; versioned PDF release snapshots hosted on GitHub | Version history and portable publication |
| D12 | CPI-U principal long-run consumer price metric; individual goods supplementary | Comparability over time |
| D13 | Explain UTXO concept using banknote/change analogy; acronym optional | Accuracy without unnecessary jargon |
| D14 | Describe multisignature as a safe with multiple keys, e.g. 2-of-3 | Accessible model of shared signing authority |
| D15 | Optional GitHub Pages landing page and one shared QR code | Stable single entry point; proposed URL https://egp.github.io/btc-present/ |
| D16 | Python chart generation with retained data and tests | Reproducibility |
| D18 | Extra technical topics in Part II supplementary slides and Q&A | Keep 40-minute presentation accessible |
| D20 | Offline standard-library validator of staged Git content; read-only Actions workflow | Minimal dependency footprint; reproducible structural checks |

## Open decisions

License and third-party asset permissions; presentation dates and interval; exact chart sources and date granularity; final slide count; final scope of Part II; physical device configuration; GitHub release layout and landing-page implementation. No public release license is selected yet.
