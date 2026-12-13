# Part II — Understanding Bitcoin: How It Actually Works

Outline v1.0 — approved by the presenter on 2026-12-13. Slide content and release approval remain pending. Objective: explain the technological foundations and practical security responsibilities without requiring cryptographic mathematics. Independently attendable.

| Section | Minutes |
|---|---:|
| II.1 Recap | 2 |
| II.2 Blockchain and distributed nodes | 5 |
| II.3 Mining and double-spend prevention | 5 |
| II.4 Consensus and software changes | 4 |
| II.5 Public and private keys | 5 |
| II.6 Transactions and wallets | 4 |
| II.7 Sparrow and Trezor walkthrough | 5 |
| II.8 Multisignature and inheritance | 4 |
| II.9 Technical limitations and future risks | 4 |
| II.10 Summary and resources | 2 |
| Presentation total | 40 |
| Q&A | 20 |

## II.1 — Recap

Money, custody and the purpose of a decentralized ledger. Educational, not promotional. Recap the essential Part I concepts for first-time attendees; introduce the objectives.

## II.2 — Blockchain and distributed nodes

Transactions, blocks, hashes linking blocks, independent verification. Distinguish miners, full nodes, wallets and block explorers. Reachable node counts are not a complete census; date and source any estimates. Independent validation is not a vote by node count.

## II.3 — Mining and double-spending

Why copying digital information creates a double-spend problem. Conflicting spends cannot both coexist in a valid transaction history. Miners propose blocks with proof of work; nodes validate rules and select the valid chain with greatest cumulative work. Confirmations reduce reversal risk but do not provide absolute finality. Use a simple conflicting-payment diagram.

## II.4 — Consensus and software changes

Distinguish ordinary software maintenance from changing monetary consensus rules. Open development, review, testing, voluntary adoption and independent enforcement. A developer cannot compel all participants to adopt new consensus rules; incompatible rules can lead to a split. Resistance to unilateral changes also makes some upgrades difficult.

## II.5 — Public and private keys

Secret signing credentials, public verification, receiving addresses and digital signatures. A private key is analogous to an authorization credential, not a resettable website password. Signing does not disclose the key. Recovery backups and their protection.

## II.6 — Transactions and wallets

The blockchain records transactions and spending conditions; the current unspent outputs determine available funds. Explain consuming previous outputs and producing new outputs and change with a banknote analogy; optional UTXO terminology. Wallets may contain private/public keys, metadata and transaction information; watch-only wallets contain no private signing keys. Software vs hardware signing and recovery.

## II.7 — Prepared screenshots

Dedicated Signet demonstration, explicitly labeled. Sparrow balance/history, receiving address, transaction construction, Trezor Safe 7 device verification and signature, broadcast, independent block-explorer view. Use prepared screenshots to illustrate observation versus authorization with the signer disconnected; show the physical Trezor without exposing a production wallet. No live demonstration or production credentials.

## II.8 — Multisignature and inheritance

A safe requiring multiple keys; any two of three keys in a 2-of-3 arrangement. Shared control or separately stored keys, redundancy and trade-offs. Inheritance requires secure access arrangements and appropriate wallet configuration information. No personal security arrangements disclosed.

## II.9 — Limitations and future risks

Energy use, mining difficulty, fees and capacity, Lightning Network, network attacks, cryptographic threats including quantum computing. Brief overview only; supplementary material for depth. Distinguish protocol security from purchasing-power stability and custody risk. Fraud, irreversible errors and custody responsibilities remain relevant.

## II.10 — Summary and resources

Ledger versus wallet; verification versus signing; custody and responsibility. Brief comprehension check. Resource slide: whitepaper, Bitcoin Core, developer documentation, block explorer, Sparrow, Trezor and GitHub. Include readable URL, QR code and presenter-approved reporting email at publication. Close with optional FAQ prompts to transition into Q&A.

## Learning objectives

| Objective | Attendee can | Section |
|---|---|---|
| LO-II-01 | Distinguish miners, full nodes, wallets and block explorers | II.2 |
| LO-II-02 | Explain why double-spending is a problem and how Bitcoin addresses it | II.3 |
| LO-II-03 | Explain why a developer cannot unilaterally change consensus rules | II.4 |
| LO-II-04 | Distinguish a private key, public key, receiving address and signature | II.5 |
| LO-II-05 | Explain where spendable funds are recorded and what wallets manage | II.6 |
| LO-II-06 | Identify the roles of Sparrow and a hardware signer in a transaction | II.7 |
| LO-II-07 | Explain a 2-of-3 signing policy and its recovery implications | II.8 |
| LO-II-08 | Identify technical, custody and operational limitations | II.9 |

## Q&A

See the [question bank](../docs/QUESTION-BANK.md). Provide audience-facing prompts and an indexed supplementary slide for every question assigned to this session, with additional slides if warranted. Q41 covers the 100-block coinbase maturity rule; defer it to Q&A. A separate FAQ handout is optional. Keep sourced answer notes in supplementary materials. No personalized financial, tax or legal advice.
