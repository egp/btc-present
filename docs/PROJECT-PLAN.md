# Project Plan — v0.17 (Working plan)

## Purpose

Develop two independent, accessible, technically accurate educational presentations about money and Bitcoin. The audience is a retirement community with attendees approximately ages 65–95. Do not assume that attendees have technical expertise or any particular allocation of assets.

## Deliverables

- Two Google Slides presentations, each 40 minutes, followed by 20 minutes of Q&A.
- Speaker notes developed in parallel with every main and supplementary slide; indexed supplementary Q&A slides for each session, with at least one slide per assigned question and diagrams or charts where useful.
- One US Letter, double-sided primary handout per session; a separate public FAQ for each session.
- Reproducible historical charts, conceptual diagrams and prepared demonstration screenshots.
- Annotated bibliography, claim-level references and glossary.
- GitHub-hosted public distribution of approved presentation PDFs, handouts, bibliography and supporting resources; QR code and readable URL. GitHub Pages is the selected audience portal and shared QR destination: https://egp.github.io/btc-present/. Initial portal deployed during M05. Keep the repository public on GitHub Free. Include approved PDFs directly in the site/ deployment, with relative audience resource links; establish and test six stable PDF URLs with explicitly labeled placeholders during M05; replace them with approved materials and remove placeholder labels at M17. Retain the supplied QR PNG at assets/QRcode.png and verify printed and projected readability before release.

## Development milestones

| ID | Milestone | Exit criterion |
|---|---|---|
| M00 | Establish repository | Correct local root and origin; parent isolation verified; initial documentation committed and pushed |
| M01a | Establish continuous integration | Local validation and tests pass; GitHub Actions green; CI coverage documented |
| M01 | Freeze requirements | Presenter approves scope and acceptance criteria |
| M03 | Freeze Part II outline | Presenter approves narrative and 40-minute allocation; precedes M02 |
| M02 | Freeze Part I outline | Presenter approves narrative and 40-minute allocation, including preview of approved Part II; traceability coverage plan established |
| M04 | Acquire historical data | Sources, acquisition dates, definitions and limitations documented |
| M05 | Generate charts | Retained inputs, reproducible transformations and automated tests |
| M06 | Develop diagrams | Technical accuracy and legibility reviewed |
| M07 | Prepare wallet screenshots | Dedicated test environment; privacy and accuracy reviewed |
| M08 | Develop Part I slides and speaker notes | Each slide and its notes reviewed together against approved outline and timing |
| M09 | Develop Part II slides and speaker notes | Each slide and its notes reviewed together against approved outline and timing |
| M10 | Create Google Slides | Both decks accessible to presenter with corresponding speaker notes |
| M11 | Review speaker notes and slide synchronization | Notes match slides and support timed delivery; no missing notes |
| M12 | Create handouts | Each fits one double-sided US Letter sheet; legible in grayscale |
| M13 | Prepare Q&A | Question bank initiated during M02/M03; sourced answers, indexed supplementary slides with corresponding answer notes, readiness review and audience-facing prompts completed |
| M14 | Review | Accuracy, balance, accessibility and privacy checks pass |
| M15 | Rehearse Part I | Delivery fits 40 minutes without rushing |
| M16 | Rehearse Part II | Delivery fits 40 minutes without rushing |
| M17 | Prepare public distribution | GitHub-hosted PDFs, handouts, FAQs, bibliography, six audience-facing README and Pages links, unauthenticated HTTPS access and QR code verified |
| M18 | Freeze and publish v1.0 | Presenter approves release and public materials |

## Historical chart work

1. Dollar purchasing power since 1945 using annual CPI-U, normalized to 1945.
2. Cost of a CPI-indexed basket originally costing $100 in 1945 (inverse of chart 1).
3. Prices of familiar goods where comparable historical series exist. C05A is the price of a pound of white bread; C05B is its reciprocal (pounds per dollar). Consider introducing this familiar example before the broader CPI charts C01/C02 in I.4, preserving the approved timing and 1945 CPI baseline. Do not splice incompatible price series without documenting limitations.
4. Satoshis per US dollar from the earliest defensible 2009 quotation, with logarithmic scale and early thin-market data clearly distinguished. Do not imply that a Bitcoin exchange rate measures general consumer purchasing power.
5. Bitcoin's theoretical monetary issuance schedule, distinguishing block-height rules from approximate calendar projections. Prefer combined incremental and cumulative issuance chart C11; retain C10 as supplementary. Display 2009–2050 with an unlabeled nominal 2027 reference line (D50).
6. Historical annual savings-account interest versus CPI inflation, and cumulative nominal and real savings balances with interest reinvested. Retain illustrative examples if useful. Research comparable deposit rates; document breaks, gaps, timing and account definitions; never substitute policy rates, Treasury yields or CD rates without identifying a different instrument.
7. Common-good purchasing power: USD from 1947, gold from 1975, and BTC from the earliest defensible quotation. Normalize USD/gold comparisons to 1975 and three-asset comparisons to a common observation year. Candidate anchor: one pound of white bread, with milk or gasoline alternatives. Keep CPI as the broad purchasing-power metric. Compare physical quantities per unit of each asset and normalized indices over a shared observation period; do not fabricate pre-Bitcoin observations or equate historical official gold prices with freely accessible retail prices. Use consistent time aggregation, units, and logarithmic scales where needed. See [candidate historical sources](HISTORICAL-DATA-CANDIDATES.md).

8. M1/M2 money supply (DS07), including the May 2020 M1 definition break; consider M2/CPI normalized comparison and annual growth rates.
9. US federal debt (DS08), nominal, real and relative to GDP where compatible coverage exists; distinguish debt from money creation.
10. DS09: dated top-ten identified institutional Bitcoin holdings snapshot, using eligible sources. Separate corporate, fund and government holdings; exclude custody-only balances and avoid double counting. Implement a manually invoked, tested refresh script before presentation; preserve source dates, attribution, license and prior snapshot, reject invalid or incomplete refreshes, and require presenter review before replacing slides or publishing. Run shortly before each relevant presentation, outside offline CI. No claim of comprehensive global beneficial ownership.

Historical data policy: use public-domain or openly licensed data permitting redistribution. Exclude permission-dependent datasets and derived charts; do not fabricate, silently splice incompatible measurements, interpolate undocumented gaps, or compound across gaps or source changes. DS02 begins in 1950; DS01 remains 1945.

Candidate sources: BLS and FRED for CPI; archived early Bitcoin quotations and documented exchange-rate series; Bitcoin Core source and protocol documentation for issuance. No datasets or preliminary numerical charts are accepted until independently checked.

## Demonstration approach

Use prepared Sparrow Wallet screenshots and a physical Trezor Safe 7. Prefer a dedicated Signet demonstration wallet and label it as test-network Bitcoin with no intended monetary value. Show viewing, receiving, preparing, verifying, signing and broadcasting a transaction, and independently inspecting it. No live transaction is required. Do not use production wallets or reveal signing credentials, wallet identifiers or personal transaction history.

## Workflow

Maintain Markdown as the canonical written source; generate deterministic standalone SVG charts and tests using the Python standard library; render PNG separately for presentation use; author decks in Google Slides and export approved snapshots as PDFs for distribution through GitHub. Public Google Slides or Google Docs sharing is not required. Work in discrete review checkpoints. Before every push, review and update CURRENT-STATUS.md and other affected metadata (decision log, project plan and traceability), stage them with the substantive changes, and confirm that milestone state and evidence are accurate. Record pending remote validation honestly; update its verified outcome at the next checkpoint. Run the local staged-snapshot gate before public pushes; see [CI specification](CI-SPECIFICATION.md). Add directories and files as needed, rather than creating empty placeholders. The root README is an audience-facing landing page with six links: slides, handouts/notes and FAQ for each presentation. Mark unpublished materials as forthcoming; activate links only when their approved targets exist. Exclude development metadata and dataset documentation from the root README. Maintain a matching accessible static landing page in site/index.html with no client-side JavaScript or external assets. A separate main-only GitHub Actions workflow publishes only the site directory after offline validation and tests, automatically on relevant site or deployment-code changes and on manual request; a post-deployment credential-free HTTPS smoke test verifies HTTP status, media type and SHA-256 of every deployed file. Keep network verification separate from offline project CI. Add only reviewed audience materials to the site and update its explicit file allowlist at release. The six placeholder PDFs are an explicit development exception; retain filenames when replacing them and update the placeholder-status tests and labels before final release.

Each slide has a stable identifier shared with its canonical Markdown notes. Draft and review slide content and notes together, including teaching objective, talking points, delivery time, transition, chart interpretation, sources and caveats as applicable. Mark optional elaboration to omit when time is short. Keep timed main notes within the approved 40-minute budget for each session; supplementary Q&A notes belong outside that budget. Carry the notes into Google Slides and check synchronization at M11. Notes are not automatically approved for public release.

## Release criteria

See [Requirements](REQUIREMENTS.md) and [traceability](TRACEABILITY.md). Final publication requires the presenter's explicit approval. The repository itself is already public; all commits must be suitable for public disclosure.
