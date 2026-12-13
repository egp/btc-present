# Part II — Understanding Bitcoin: How It Actually Works

Draft v0.2. Objective: explain the technological foundations and practical security responsibilities without requiring cryptographic mathematics. Independently attendable.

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

Money, custody and the purpose of a decentralized ledger. Educational, not promotional.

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

Dedicated Signet demonstration, explicitly labeled. Sparrow balance/history, receiving address, transaction construction, Trezor Safe 7 device verification and signature, broadcast, independent block-explorer view. Disconnect the signer to illustrate observation versus authorization. No live demonstration or production credentials.

## II.8 — Multisignature and inheritance

A safe requiring multiple keys; any two of three keys in a 2-of-3 arrangement. Shared control or separately stored keys, redundancy and trade-offs. Inheritance requires secure access arrangements and appropriate wallet configuration information. No personal security arrangements disclosed.

## II.9 — Limitations and future risks

Energy use, mining difficulty, fees and capacity, Lightning Network, network attacks, cryptographic threats including quantum computing. Brief overview only; supplementary material for depth. Fraud, irreversible errors and custody responsibilities remain relevant.

## II.10 — Summary and resources

Ledger versus wallet; verification versus signing; custody and responsibility. Resource slide: whitepaper, Bitcoin Core, developer documentation, block explorer, Sparrow, Trezor and approved public landing page. Readable URL and QR code.

## Supplementary Q&A candidates

Hashing and elliptic curve signatures; proof-of-work economics and difficulty; issuance and halvings; transaction fees; Lightning; UTXO details; multisignature recovery; privacy versus anonymity; quantum threats; network disruptions; protocol changes; taxes and legal issues (jurisdiction- and date-specific); scams and estate planning. Avoid personalized financial or legal advice.
