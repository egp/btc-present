# Continuous Integration — v0.2

M01a establishes an offline structural gate, run on every push and pull request, and available for manual workflow dispatch. CI does not establish factual accuracy or approve publication.

## Local gate

Requires Git and Python 3.10 or later; no third-party Python packages or network access are required. Run from the repository root after staging the intended changes:

```zsh
git diff --cached --check
python3 scripts/validate_project.py
python3 -m unittest discover -s tests -v
```

The validator reads tracked blobs from the Git index, not unstaged or untracked files. The validator and tests themselves execute from the working tree; ensure their versions match the staged versions before committing. Inspect the staged diff for confidential information before any push. GitHub CI runs after disclosure to the public repository and cannot prevent an initial disclosure.

## Coverage

| ID | Deterministic gate | Failure condition |
|---|---|---|
| CI01 | Required files | Missing baseline or CI file |
| CI02 | Markdown subset | Unclosed fenced code block |
| CI03 | Text whitespace | Invalid UTF-8, CR line endings, missing final newline in nonempty text, trailing spaces/tabs |
| CI04 | Relative links | Simple inline Markdown link/image targets absent from the tracked snapshot |
| CI05 | Outline budgets | Missing/malformed timing table, nonpositive duration, inconsistent section IDs/headings, presentation not exactly 40 minutes, Q&A not 20 minutes |
| CI06 | Requirement IDs | Missing/malformed designated table, invalid or duplicate IDs |
| CI07 | Milestone IDs | Missing/malformed designated table, invalid or duplicate IDs; letter suffix permitted |
| CI08 | Traceability | The required matrix must contain exactly the requirement IDs, without duplicates |
| CI09 | Limited confidentiality screening | Prohibited wallet/credential filenames or recognizable private/extended key-like patterns in supported text |
| CI10 | Repository hygiene | Prohibited cache, environment or generated local artifact filenames |

The traceability matrix is now required by CI01, and CI08 checks its identifiers. If the file is absent, CI01 fails and CI08 is skipped. Its designated header is `Requirement` and `Coverage`; use one row per requirement. A pending coverage entry is permitted during development. This check does not establish substantive coverage; release completeness remains a separate gate.

CI05 expects a `Section` / `Minutes` table followed by `## I.n` or `## II.n` section headings in sequential order. The final two timing rows must be `Presentation total` and `Q&A`. CI06 and CI07 check the designated ID tables in the requirements and project plan. Identifiers must be unique and syntactically valid, but gaps are not prohibited.

## Tests and security boundary

The tests use synthetic fixtures and a temporary Git repository. The workflow uses Ubuntu 24.04, its supplied Python interpreter, a full-SHA-pinned checkout action (v7.0.1, Node.js 24), read-only contents permission, no persisted checkout credentials, and no project secrets. The runner image and interpreter patch version are not frozen; reevaluate them as dependencies evolve.

The Markdown checks are intentionally a subset, not a CommonMark parser or complete linter. Link validation covers simple inline relative targets, not fragment correctness, reference-style links, external availability or complex escaped destinations. Text checks cover known extensions and `.gitignore`; binaries are not inspected. No scanning of full Git history, images, metadata, arbitrary seed phrases, arbitrary private-key encodings or all credential formats is provided. Pattern matching can produce false positives and false negatives. Treat any finding locally; never publish the matched secret. A GitHub secret-scanning configuration review and human staged-content review are separate controls. Nonregular index entries (including submodules and symlinks) and unresolved merges are rejected.

## Deferred gates

Dataset schemas, provenance and checksums; numerical transforms and chart generation; traceability release completeness; image references and screenshot metadata; PDF page counts; publication versions, QR decoding and release manifests. External URL availability is a manual/periodic or release check, not a deterministic push gate. Accessibility, factual accuracy, balance and final privacy review remain human responsibilities.

## DS01 dataset regression tests

The existing unittest discovery command now also executes DS01 parser, exact arithmetic, raw digest and retained derived-output checks. These tests read the working tree (CI uses a clean checkout); stage the raw and derived files and verify working tree/index agreement before pushing. No network access is required.

## DS02 dataset regression tests

The existing unittest discovery command checks DS02 source schemas, coverage, exact arithmetic, independent segment baselines, source and derived digests, and deterministic regeneration. Use `python3 scripts/transform_savings.py --check` for the focused offline check. No additional dependencies or network access.

## DS03 dataset regression tests

Unittest discovery checks source schemas and fingerprints, chronological coverage, explicit missing years and month, exact price and purchasing-power transformations, and deterministic regeneration of the retained annual CSV. Use `python3 scripts/transform_bread.py --check` for the focused offline check. Stage the raw and derived files before the final gate.

## DS04 dataset regression tests

Unittest discovery checks gold source schema, complete 1975–2024 coverage, exact unit conversion, overlap tolerances, bread joins and missing-year preservation, raw and derived checksums, and deterministic regeneration including the DS03 dependency. No network access or third-party packages are needed.

## DS05 dataset regression tests

Unittest discovery verifies daily coverage, prices, exact annual aggregates, partial-year handling, common-period normalization, raw and derived fingerprints, and deterministic regeneration including DS03 and DS04. No network access or additional dependencies.

## DS06 dataset regression tests

Unittest discovery verifies consensus subsidy and halving boundaries, integer truncation, invalid heights, cumulative issuance cap, genesis exclusion, nominal elapsed time, CSV serialization, manifest digest and retained output integrity. Use `python3 scripts/transform_issuance.py --check` for the focused offline check. No external dataset or dependencies are required.

## DS07 dataset regression tests

Unittest discovery verifies monthly source fingerprints and schema, date continuity, positive monetary values, M1/M2 containment, DS01 dependency, exact annual means, M1 definition segmentation, annual growth, matched-month M2/CPI comparisons, normalization and deterministic retained output. Use `python3 scripts/transform_money.py --check` for offline verification. No network access or third-party dependencies.

## DS08 dataset regression tests

Unittest discovery verifies the original OMB workbook and DS01 fingerprints, worksheet schema, published precision, component tolerance, fiscal dates and transition intervals, exact CPI deflation, deterministic CSV and corruption rejection. Use `python3 scripts/transform_debt.py --check`. No network or third-party dependencies.

## M05/C01 chart regression tests

Unittest discovery validates the frozen DS01 input, complete annual coverage, exact purchasing-power relationships, axis limits, SVG dimensions and accessibility metadata, visible endpoints and caveats, synchronized interpretation notes, deterministic regeneration and corruption rejection. Use `python3 scripts/generate_charts.py --check` for the focused offline chart check. SVG generation requires only the standard library; visual inspection and PNG export remain separate from CI.

## M05/C02 chart regression tests

Unittest discovery checks all 81 exact reciprocal CPI basket values, fixed zero-based axis, affine SVG geometry, visible endpoints, synchronized notes, input corruption rejection and retained C01/C02 outputs against deterministic regeneration. The shared `python3 scripts/generate_charts.py --check` gate verifies both charts without writing. No additional dependencies or network access are required.

## M05/C03 chart regression tests

Unittest discovery validates the frozen DS02 source, 36 exact annual observations, source-specific counts, real-return and balance identities, three separate panels, common percent-axis geometry, negative inflation, visible source and gap labels, synchronized interpretation notes, corruption rejection and retained C01/C02/C03 bytes. The C02 inventory test checks preservation of its approved charts without rejecting new chart IDs. The chart check remains offline and standard-library only.

## GitHub Pages audience portal

The ordinary project CI remains offline and read-only. Its unittest discovery includes the landing-page structure, mobile metadata, README heading consistency, six relative PDF links, placeholder labels, basic PDF signatures, no active or external content and an explicit seven-file site allowlist with no symlinks. Update placeholder-status tests and the allowlist as appropriate when approved materials become available. An offline SHA-256 regression test freezes the independently decoded presenter-supplied assets/QRcode.png; physical scan tests remain a separate release gate.

The separate Publish audience website workflow (main only) runs automatically on pushes affecting site/, the Pages workflow, verifier or Pages tests; manual dispatch remains available. It validates the project and runs the offline regression suite, uploads only site/ and deploys using job-scoped Pages and OIDC write permissions. The verify job checks out its verifier with read-only contents permission and no persisted credentials. The verifier performs public HTTPS requests without authentication, requiring HTTP 200, expected media type and SHA-256 matching the build-time manifest for index.html and all six PDFs, with bounded retries for propagation. Offline tests cover success, wrong media type, stale bytes, failure and retry. No project secrets are needed. The live gate runs after deployment, not on unrelated CI pushes. Git treats PDF files as binary via .gitattributes; do not normalize their internal syntax. Basic PDF signatures and live byte identity do not substitute for final PDF content, accessibility and QR review.

## M05/C04 chart regression tests

Unittest discovery checks independent $100 starting balances, exact rational compounding and inflation adjustment, all 36 annual observations plus three synthetic baseline points, fixed dollar-axis geometry, separate panels, plain-language nominal and real explanations, synchronized notes, source integrity and retained chart bytes. C03 inventory checks preserve its approved outputs while allowing additional chart IDs.

## M05/C05A and C05B chart regression tests

Unittest discovery verifies the DS03 fingerprint, 79 calendar rows, 77 valid annual observations, explicit missing 1978–1979 rows, source-specific counts, exact reciprocal values and index, fixed zero-based axes, separate SVG line segments with correct calendar spacing, visible endpoints and caveats, synchronized notes, corruption rejection and retained chart bytes. C04 inventory checks preserve its approved outputs while allowing additional chart IDs. C01 notes change only to reference C05A/C05B; all four previously approved SVGs remain unchanged.

## M05/C06 chart regression tests

Unittest discovery verifies the DS04 fingerprint, 50 consecutive annual gold price observations, source-specific coverage, exact rational prices, positive logarithmic axis, complete SVG geometry, visible endpoints and caveats, synchronized interpretation notes, corruption rejection and retained output bytes. C05A/C05B inventory checks preserve earlier outputs while allowing additional charts. No prior chart SVG or notes change.

## M05/C07 chart regression tests

Unittest discovery verifies both DS03 and DS04 fingerprints, exact rational purchasing-power calculations, common 1975 baseline, 48 matched annual observations per series, preserved 1978–1979 gaps, cross-source consistency, shared logarithmic geometry, synchronized interpretation notes, source corruption rejection and preservation of prior chart artifacts.

## M05/C08 chart regression tests

Unittest discovery verifies the DS05 fingerprint, exact rational conversion to satoshis per dollar, complete annual coverage from 2011 through 2025, independent markers for the 2009 historical quotation and partial 2010 observation, logarithmic geometry, source attribution, CC BY-NC 4.0 licensing disclosures, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M05/C09 chart regression tests

Unittest discovery verifies DS03, DS04 and DS05 source integrity, exact rational purchasing-power calculations, common 2011 baseline, 14 matched annual observations per asset through 2024, cross-source consistency, shared logarithmic geometry, distinguishable line styles, Coin Metrics attribution and licensing disclosures, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M05/C10 chart regression tests

Unittest discovery verifies DS06 source integrity, all 33 positive-subsidy eras and the permanent zero-subsidy era, exact integer satoshi arithmetic, halving boundaries, step-function geometry, the approved 2009–2050 display range, upper block-height axis, lower approximate calendar-year axis, removal of the overlapping 2010 label, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts. The complete subsidy model remains intact independently of the displayed range.

## M05/C11 chart regression tests

Unittest discovery verifies DS06 source integrity, exact incremental and cumulative issuance, halving boundaries, scheduled issuance ceiling, piecewise linear cumulative geometry, independent vertical axes, shared horizontal axes, 2009–2050 display range, unlabeled nominal 2027 reference marker, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts. C11 is preferred for presentation; C10 remains supplementary (D50).

## M05/C12 chart regression tests

Unittest discovery verifies DS07 source integrity, exact rational conversion from billions to trillions of nominal US dollars, complete M2 annual coverage from 1959 through 2025, separate M1 definition segments covering 1959–2019 and 2021–2025, omission of the 2020 M1 transition observation, common linear vertical geometry, distinguishable series, explicit definition-break annotation, Federal Reserve and FRED attribution, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M05/C13 chart regression tests

Unittest discovery verifies DS07 source integrity, exact rational annual M2 growth and CPI inflation rates, 66 matched annual observations per series covering 1960–2025, exclusion of October from both comparison periods when calculating 2025 growth, shared linear percentage geometry, negative growth preservation, zero reference line, distinguishable series, source attribution, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M05/C14 chart regression tests

Unittest discovery verifies DS08 source integrity, exact rational nominal federal debt values, all 82 observations including the 1976 transition quarter, chronological spacing, logarithmic vertical geometry, distinguishable series, source attribution, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M05/C15 chart regression tests

Unittest discovery verifies DS08 source integrity, exact rational inflation-adjusted federal debt values in June 1945 dollars, fiscal-year-end monthly CPI alignment, all 82 observations including the 1976 transition quarter, chronological spacing, logarithmic vertical geometry, distinguishable series, OMB and BLS attribution, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M05/C16 chart regression tests

Unittest discovery verifies DS08 source integrity, exact published OMB debt-to-GDP ratios, all 82 observations including the 1976 transition quarter, chronological spacing, linear percentage geometry, 100% reference line, distinguishable series, source attribution, synchronized interpretation notes, corruption rejection and preservation of prior chart artifacts.

## M06/G01 conceptual diagram regression tests

Unittest discovery includes the ten G01 tests in
tests/test_diagrams_g01.py. Conceptual diagrams retain automated
GREEN regression tests and separate presenter visual approval,
without a mandatory separate RED checkpoint (D55).

## M06/G02 conceptual diagram regression tests

Ten additional tests verify deterministic generation, conceptual
labels, nested asset geometry, accessibility metadata, synchronized
notes, corruption rejection, standalone SVG and preservation of
the frozen G01 artifacts.

## M06/G03 conceptual diagram regression tests

Ten additional tests verify distinct concepts, aligned questions
and examples, layout geometry, accessibility metadata, synchronized
notes, deterministic regeneration, corruption rejection, standalone
SVG and preservation of the frozen G02 artifacts.

## M06/G04 conceptual diagram regression tests

Ten additional tests verify centralized and peer network topology,
distinct shadow and backup database connections, accessibility,
layout geometry, synchronized notes, deterministic regeneration,
corruption rejection, standalone SVG and frozen G03 preservation.

## M06/G05 conceptual diagram regression tests

Ten additional tests verify distinct network responsibilities,
directional information flows, arrow geometry, accessibility,
synchronized notes, deterministic regeneration, corruption
rejection, standalone SVG and frozen G04 preservation.

## M06/G06 conceptual diagram regression tests

Ten additional tests verify intact hash linkage, altered-block
mismatch detection, illustrative hash labeling, link geometry,
accessibility, synchronized notes, deterministic regeneration,
corruption rejection, standalone SVG and frozen G05 preservation.

## M06/G07 conceptual diagram regression tests

Ten additional tests verify same-block atomic rejection,
successive-block UTXO validation, independent full-node
enforcement, validation sequence geometry, synchronized notes,
deterministic regeneration, corruption rejection, standalone SVG
and frozen G06 preservation.

## M06/G08 conceptual diagram regression tests

Ten additional tests verify proof-of-work responsibilities,
cumulative-work comparisons, chain selection, confirmation
counting, branch geometry, synchronized notes, deterministic
regeneration, corruption rejection, standalone SVG and
frozen G07 preservation.

## M06/G09 conceptual diagram regression tests

Ten additional tests verify software proposal and voluntary
adoption, independent consensus-rule enforcement, contrasting
validation outcomes, branch geometry, synchronized notes,
deterministic regeneration, corruption rejection, standalone
SVG and frozen G08 preservation.

## M06/G10 conceptual diagram regression tests

Ten additional tests verify distinct private-key, public-key and
receiving-address roles, forward derivation, address-type scope,
security caveats, accessibility, layout geometry, synchronized
notes, deterministic regeneration, corruption rejection,
standalone SVG and frozen G09 preservation.

## M06/G11 conceptual diagram regression tests

Ten additional tests verify signing inputs, public verification
material, independent authorization checks, rejection conditions,
signature scope, data-flow geometry, accessibility, synchronized
notes, deterministic regeneration, corruption rejection,
standalone SVG and frozen G10 preservation.

## M06/G12 conceptual diagram regression tests

Ten additional tests verify complete consumption of earlier
outputs, distinct payment and change outputs, exact integer
satoshi conservation, miner fee and change calculation,
transaction topology, accessibility, synchronized notes,
deterministic regeneration, corruption rejection, standalone
SVG and frozen G11 preservation.

## M06/G13 conceptual diagram regression tests

Ten additional tests verify ledger, watch-only wallet and
hardware signer responsibilities, independent observation,
authorization and broadcast flows, directional topology,
accessibility, synchronized notes, deterministic regeneration,
corruption rejection, standalone SVG and frozen G12 preservation.

## M06/G14 conceptual diagram regression tests

Ten additional tests verify all three distinct authorized
key pairs, recovery thresholds, key-loss and compromise
conditions, configuration requirements, layout geometry,
accessibility, synchronized notes, deterministic regeneration,
corruption rejection, standalone SVG and frozen G13 preservation.

## M08 Part I opening

Unittest discovery checks I.1-01 and I.1-02 in part-1/I.1.md against the
approved I.1 time allocation. It rejects missing or reordered IDs, mismatched
note headings, empty required content and invalid timing. Presenter review
checks meaning, spoken pacing and transitions. M10/M11 cover the rendered
deck and its notes. This check covers only the opening.

## M08 Part I money versus wealth

Unittest discovery checks five ordered I.2 slide and note pairs, nonempty
screen text, objective, delivery text, transition and sources, an I.2
objective ID and an external reference per pair, and positive durations
totaling the approved outline allocation. Corruption tests exercise these
checks offline. Citation accuracy, conceptual coverage, projected readability
and actual pacing require human review.
