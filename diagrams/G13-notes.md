# G13 — Blockchain, wallet software and hardware signer

## Sections

Part II — II.6 Transactions and wallets; II.7 conceptual
preparation for hardware signing (screenshots deferred under D56).

## Purpose

Distinguish ledger state from wallet records and signing
credentials. Show how wallet software can monitor funds and
prepare transactions while a separate hardware signer
authorizes spending without exporting the private keys.

## Talk track

- “Where are the bitcoins? The blockchain records transactions
  and their spending conditions. A full node independently
  validates its active chain and maintains the resulting
  unspent transaction output (UTXO) set.”
- “Wallet software identifies the outputs it can track using
  its public key information and spending conditions. It uses
  transaction data to display a calculated balance and history.
  Those displays are not themselves the funds.”
- “This example is a watch-only software wallet that uses a
  separate hardware signer. The software can monitor receipts
  and prepare transactions without holding private signing
  keys. Disconnecting the hardware signer does not remove the
  outputs from the ledger.”
- “When spending, the software selects inputs and constructs
  the intended payments, fee and change, as shown in G12.
  It passes transaction details and the needed signing
  metadata to the hardware device.”
- “Review the destination, amount and fee on the device's
  trusted display before approving the signature. The signer
  uses its private keys and returns signatures, not the private
  keys themselves. This is the G11 authorization operation.”
- “The networked wallet finalizes the transaction after all
  required authorizations are present and broadcasts it.
  Full nodes independently check the spending conditions,
  signatures and every other transaction validity rule.”
- “Receiving funds or watching the balance does not inherently
  need a private-key operation. Spending does. A hardware
  signer can remain disconnected while no spending is needed.”
- “The hardware contains signing credentials, not physical or
  digital coins. If the device is lost, recovery depends on
  the relevant backups and wallet configuration, not on
  recovering coins from that device.”

## Diagram reading order

1. The network's full node validates the blockchain and
   maintains the current UTXO set.
2. Transaction data goes to the watch-only wallet.
3. An unsigned transaction and associated signing information
   travel from the wallet to the hardware signer.
4. After approval, signatures return to the wallet.
5. The finalized signed transaction is broadcast to the
   network. Validation and confirmation remain separate.

## Caveats

- The watch-only/hardware-signer division is one wallet
  architecture, not a description of every wallet. A
  full-service software wallet may also manage private signing
  keys and sign locally.
- A synchronized wallet needs appropriate public key and
  script information plus access to relevant transaction
  data. A wallet may use its own full node or a third-party
  server; the trust and privacy implications differ.
  Watch-only data such as extended public keys and output
  descriptors can reveal transaction history and are not
  necessarily information to publish.
- A partially signed Bitcoin transaction (PSBT) can include
  signing metadata as well as the unsigned transaction.
  Depending on the workflow, a signer may return signatures
  within a PSBT or return signed transaction data. The
  diagram abstracts these transport formats.
- A hardware signer is not necessarily air-gapped, and
  its protections depend on the device, software, backups,
  and correct use. Verify payment details and receiving
  addresses against the intended wallet using a trusted
  display when available. Watch-only observation and address
  derivation do not require an ongoing connection to the
  signer once the relevant public information is configured.
- Success in signing is not confirmation of the transaction.
  No actual keys, recovery phrases, production addresses,
  balances, transaction identifiers or device screenshots
  appear. The diagram is illustrative and does not assume
  a live demonstration.

## Technical references

- [Bitcoin Developer Guide: Wallets — signing-only wallets](https://developer.bitcoin.org/devguide/wallets.html#signing-only-wallets)
- [Bitcoin Developer Guide: Transactions](https://developer.bitcoin.org/devguide/transactions.html)
- [BIP174: Partially Signed Bitcoin Transaction Format](https://github.com/bitcoin/bips/blob/master/bip-0174.mediawiki)
