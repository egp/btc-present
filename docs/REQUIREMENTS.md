# Requirements — v1.0 (Approved)

Approved by the presenter on 2026-12-13. This is the requirements baseline, not the presentation release.

| ID | Requirement |
|---|---|
| R01 | Two independently attendable educational presentations |
| R02 | Each presentation: 40 minutes plus 20 minutes Q&A |
| R03 | No prerequisite technical knowledge; familiar analogies precede jargon |
| R04 | Explicitly educational and non-promotional; no investment recommendations or solicitation |
| R05 | Google Slides presentation platform |
| R06 | One double-sided US Letter handout per presentation |
| R07 | Prepared screenshots in place of live wallet demonstrations |
| R08 | Show a physical Trezor Safe 7; avoid exposing a production wallet |
| R09 | Historical consumer purchasing-power analysis beginning in 1945 |
| R10 | Bitcoin exchange-rate history beginning in 2009 where defensible data exists; sats/USD presentation |
| R11 | Approved presentation PDFs, handouts and bibliography are publicly accessible through GitHub without requiring a Google account |
| R12 | QR code and human-readable URL linking to public resources |
| R13 | Attributable primary sources for material factual and quantitative claims wherever practical |
| R14 | Version-controlled written source material in egp/btc-present |
| R15 | Retained chart inputs, provenance, reproducible transformations and automated tests |
| R16 | No personal financial information, private keys, recovery words or confidential information in public material or repository history |
| R17 | No sales, affiliate links, referral codes or financial commitments |
| R18 | Accessible slides and handouts: high contrast, large type, uncluttered layouts and grayscale legibility |
| R19 | Distinguish ownership, custody, possession and control; explain existing digital financial records |
| R20 | Compare institutional trust and independent Bitcoin validation fairly; qualify node counts and avoid implying zero trust |
| R21 | Explain double-spend prevention and resistance to unilateral consensus-rule changes |
| R22 | Explain public/private keys, signatures, wallet types, recovery and multisignature at an accessible level |
| R23 | Present limitations, volatility, scams, custody, inheritance and technological risks without minimizing them |
| R24 | Include primary-resource slides, a public bibliography of foundational reading and supplementary material for questions |
| R25 | Establish measurable learning objectives for each presentation |
| R26 | Evaluate monetary systems using consistent criteria, acknowledging respective strengths and weaknesses |
| R27 | Historical comparisons disclose date ranges, baselines, units, scales, data limitations and potentially misleading interpretations |
| R28 | Distinguish monetary predictability, network security, custody security and market-price stability |
| R29 | Distinguish Bitcoin from the broader cryptocurrency ecosystem without evaluating individual competing cryptocurrencies |
| R30 | Slide body text should normally be at least 32 points; exceptions require explicit legibility review |
| R31 | At least one nontechnical reviewer evaluates each presentation before release |
| R32 | Trace each educational requirement to presentation content or supporting materials |
| R33 | Published materials comply with applicable copyright and licensing requirements |
| R34 | Published presentations and handouts include a version identifier and publication date |
| R35 | Published presentations and handouts provide a presenter-approved email address for reporting errors and direct readers to GitHub for corrected materials |
| R36 | Automated project validation executes on every push and pull request |
| R37 | Deterministic project checks are executable locally without network access |
| R38 | Validation software has automated positive and negative tests |
| R39 | CI uses least-privilege permissions and controlled dependencies |
| R40 | Release requires all applicable deterministic CI checks to pass |
| R41 | Confidentiality screening and human review occur before public disclosure |

## Acceptance criteria

- Each material claim has a recorded source and has been reviewed; time-sensitive facts are checked near publication.
- Charts are reproducible and transformation tests pass.
- Analogies are accurate within explicitly identified limitations.
- No audience asset-allocation assumptions are presented as measured facts.
- No claim equates predictable issuance with stable purchasing power or guaranteed returns.
- No confidential material is present in screenshots, metadata, exports or staged files.
- Both sessions fit 40 minutes in rehearsal, with 20 minutes reserved for questions.
- Both handouts print legibly in grayscale on one double-sided sheet each.
- At least one nontechnical reviewer evaluates each presentation.
- Links and QR codes work for unauthenticated visitors; the approved presentation PDFs, handouts and bibliography are accessible through GitHub. No public Google Slides or Google Docs sharing is required.
- Learning objectives, comparison framework, chart labeling, security distinctions and Bitcoin scope are reviewed against R25–R29.
- Slide type sizes and exceptions are reviewed; traceability is complete; licenses and attribution are recorded; version/date, presenter-approved reporting email and access to corrected materials on GitHub are verified.
- Local deterministic checks and automated tests pass; CI run is green for the release commit.
- Presenter approves release.
