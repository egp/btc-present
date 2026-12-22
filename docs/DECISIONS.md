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
| D20 | Offline standard-library validator of staged Git content; read-only Actions workflow | Implemented and verified in GitHub Actions run #1 |
| D22 | Initial bibliography: Alden, Ammous and Nakamoto | Presenter-selected foundational reading; claim-level references maintained separately |
| D23 | Approve requirements v1.0 with email-based error reporting | Presenter approved scope and acceptance criteria on 2026-12-13; corrections distributed through GitHub |
| D24 | Finalize Part II before Part I | Part I includes a preview of the approved Part II outline; retain milestone IDs |
| D25 | Review and update project metadata before each push | Keep status, decisions and other affected metadata consistent with the staged work |
| D26 | Distribute Part I handout before starting and reserve questions for Q&A | Protect the 40-minute presentation budget |
| D27 | Include suggested FAQ prompts and develop question bank early | Facilitate Q&A and prepare answers ranked by accessibility and presenter readiness |
| D28 | Presenter permits publication of reporting email | Exact address to be confirmed before insertion; do not infer from Git metadata |
| D29 | Include gift cards, real estate and savings interest versus inflation | Connect monetary and custody concepts to everyday experience |
| D30 | Approve Part II outline v1.0 | Presenter approved narrative and timing; Part I can now preview Part II |
| D31 | Investigate historical savings interest and a common-good USD/gold/BTC comparison from 1947 | Presenter requests empirical purchasing-power comparisons; retain the 1945 CPI baseline |
| D34 | Stable FAQ identifiers shared by questions, handouts, answer slides and speaker notes | Enable rapid navigation during Q&A |
| D35 | Approve Part I outline v1.0 from review draft v0.5 | Presenter approved narrative and timing on 2026-12-13; both outline baselines are now approved |
| D36 | KeepItSimple: only public-domain or openly licensed data permitting redistribution; exclude permission-dependent sources and derived charts | Avoid permission requests and licensing uncertainty |
| D37 | Preserve documented gaps and methodology changes; no incompatible proxies or fabricated continuity | Historical integrity |
| D38 | Begin DS02 analytical coverage in 1950; retain DS01 baseline and original Hunt transcription | Exclude the early postwar period and printed-year defect from analysis |
| D39 | Add DS07 monetary aggregates and DS08 federal debt candidate charts | Distinguish money supply, borrowing and price inflation |
| D40 | Gold analysis begins in 1975 | First full calendar year following removal of US private gold ownership restrictions; USD-only bread baseline remains 1947 |
| D41 | Add Rosenbaum, Grokking Bitcoin, to advanced bibliography | Presenter requested technical reading |
| D42 | Record source-specific licensing in root LICENSE | Preserve Coin Metrics noncommercial restrictions without restricting public-domain data; original project license remains open |

| D43 | Develop speaker notes concurrently with each main and supplementary slide | Presenter-directed paired deliverables; keep notes synchronized and preserve timed budgets |
| D44 | Add U.S. Debt Clock to supplementary resources | Independent changing estimates; official OMB data remain DS08 source |
| D45 | Implement a pre-presentation DS09 refresh script (superseded by D54) | Dated institutional holdings become stale; retain provenance and review before publication |

| D46 | Audience-facing root README with six presentation resource links | Keep development documentation separate; publish only approved audience materials |
| D15 | GitHub Pages audience landing page and one shared QR code | Stable high-SNR destination https://egp.github.io/btc-present/; initial setup during M05, final resource links at M17; deployment and public HTTPS content verification (see D49) |
| D48 | Keep repository public on GitHub Free; publish approved PDFs within site/; retain supplied assets/QRcode.png | No paid GitHub plan; attendees remain on Pages without repository navigation; preserve original QR bytes and destination |
| D49 | Six replaceable placeholder PDFs with stable relative URLs; automatic Pages deployment on relevant main pushes, retaining manual trigger | Presenter requests link validation before final content; verify each deployed file by HTTP status, media type and SHA-256; publish only reviewed site files |
| D50 | Prefer combined incremental and cumulative issuance chart C11; retain frozen C10 as supplementary | Presenter visual approval; piecewise linear cumulative curve, independent vertical axes, shared block-height and approximate calendar axes, unlabeled 2027 reference marker |
| D47 | Retain broad CPI purchasing power and pair bread price (C05A) with its reciprocal (C05B) | Presenter requested reciprocal charts and C05A identifier; familiar commodity complements broad CPI measure |

| D51 | Use logarithmic vertical axis for C14 nominal federal debt | Presenter approved; percentage growth rates are more apparent over the full historical period |

| D54 | Withdraw DS09 and C17 from the presentation | Presenter excludes material with unresolved provenance or redistribution concerns. Supersedes D45. D52 and D53 development retained only in the local archive. |

| D55 | Skip separate RED checkpoints for G01–G14; retain automated GREEN tests and presenter visual approval | Conceptual diagram development workflow |
| D56 | Defer M07 wallet screenshots; reconsider for Part II | Presenter-directed scope reduction; no live wallet demonstrations |
| D57 | Skip separate RED checkpoints for remaining presentation work. Reserve RED/GREEN for coding tasks. | Presenter direction after M06. Retain automated tests, local GREEN, presenter review, commit and remote CI. |

## Proposed implementation decisions — pending review

| ID | Proposal | Rationale |
|---|---|---|
| D10 | Dedicated Signet wallet for screenshots | Avoid real funds and private financial information |
| D11 | Markdown canonical source; Google Slides authoring; versioned PDF release snapshots hosted on GitHub | Version history and portable publication |
| D12 | CPI-U principal long-run consumer price metric; individual goods supplementary | Comparability over time |
| D13 | Explain UTXO concept using banknote/change analogy; acronym optional | Accuracy without unnecessary jargon |
| D14 | Describe multisignature as a safe with multiple keys, e.g. 2-of-3 | Accessible model of shared signing authority |
| D16 | Standard-library Python SVG chart generation with retained data and tests; separate PNG export | Reproducibility without additional CI dependencies |
| D18 | Extra technical topics in Part II supplementary slides and Q&A | Keep 40-minute presentation accessible |
| D32 | One indexed supplementary slide per FAQ, optional separate FAQ handout | Presenter favors prepared visual answers; keep main handout legible and timed presentation unchanged |
| D33 | Use a pound of white bread as common-good anchor if comparable data are available | Familiar standardized quantity; alternatives milk or gasoline; final selection at M04 |

## Open decisions

Original project license and other third-party asset permissions; presentation dates and interval; exact chart sources and date granularity; final slide count; physical device configuration; GitHub release layout and landing-page implementation; exact public reporting email address and final FAQ shortlist. No public release license is selected yet.
