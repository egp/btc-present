# G14 — Multisignature authorization and recovery

## Section

Part II — II.8 Multisignature and inheritance

## Purpose

Illustrate a two-of-three (2-of-3) multisignature spending
condition using a conceptual safe analogy. Explain redundancy,
the distinction between device loss and key loss, recovery
configuration, and the risk of multiple compromised keys.

## Talk track

- “Imagine a safe with three different keys, arranged so any
  two can open it. A Bitcoin output can likewise have a
  spending condition requiring signatures from any two of
  three distinct authorized keys.”
- “Call the keys A, B and C. A and B can authorize a spend,
  as can A and C, or B and C. One key alone is insufficient.
  Two signatures produced using copies of the same key
  do not satisfy this distinct-key threshold.”
- “The keys might be held by one person on separate devices,
  or by different authorized people or organizations. What
  the network verifies is the specified signing condition,
  not the number of devices or the identity of their owners.”
- “Suppose one key becomes permanently unavailable. The other
  two usable signing keys can still meet the threshold if
  the required wallet configuration is available. If two
  keys are permanently unavailable, the one remaining key
  is not enough to authorize a spend under this policy.”
- “Losing a hardware device does not necessarily mean losing
  its signing key. A usable backup, together with any required
  passphrase or other recovery information, may restore that
  key. Backup copies of a key do not create additional distinct
  authorized keys.”
- “Multisignature improves resilience to certain failures and
  compromises, but it does not eliminate risk. Someone who
  compromises one signing key still needs another authorized
  key. Someone who compromises two can meet the spending
  threshold, so security and recovery arrangements both matter.”
- “The wallet configuration matters too. In a conventional
  deterministic multisignature wallet, recovery needs the
  threshold, script type, all cosigner public key information
  and derivation paths, including the public information for
  keys that are unavailable. An appropriate output descriptor
  or equivalent configuration backup helps reconstruct the
  spending conditions.”
- “Inheritance is therefore a planning problem: an authorized
  successor needs a workable, secure route to the necessary
  signing credentials and configuration, not simply possession
  of a hardware wallet. Cryptographic authority to spend is
  distinct from legal entitlement.”

## Diagram reading order

1. Start with the three distinct authorized keys.
2. Read the three possible two-key pairs. Each can meet the
   2-of-3 threshold if both produce valid signatures for the
   intended transaction under the output's spending condition.
3. Compare one permanently unavailable key with two permanently
   unavailable keys; the number of usable keys determines
   whether the threshold can still be met.
4. Distinguish device loss, credential loss, and configuration
   loss. Emphasize that multiple compromised keys are as
   important a concern as multiple missing keys.

## Caveats

- The example is a conventional 2-of-3 multisignature policy,
  such as a P2WSH 2-of-3 script with three distinct public keys.
  It has no alternative recovery branch, timelock path or
  other spending condition. Other wallet policies may behave
  differently.
- A two-key pair satisfies the threshold only when the keys
  correspond to the authorized public keys and their signatures
  are valid for the transaction. All other transaction rules
  must also pass. A third available key allows a choice of
  pairs rather than increasing the required threshold.
- Three devices containing the same key are not three distinct
  keys. Shared seeds, locations, access credentials, or other
  dependencies can also create common failure or compromise
  modes. Separate key sets and thoughtful backup arrangements
  reduce some correlated risks but do not guarantee security.
- Recovery requires enough usable distinct signing credentials
  and the information needed to reconstruct the wallet's
  spending conditions. A public configuration backup may
  contain sensitive wallet metadata; it is not equivalent to
  a private signing key.
- Changing a spending policy does not rewrite already-created
  outputs. A fresh policy normally requires authorizing a
  transaction moving funds to outputs under that policy.
- For inheritance, ensure the planned access arrangements
  match applicable legal requirements. The talk is not
  individualized estate or security advice. No recovery
  service or particular custody arrangement is recommended.
- No actual key material, wallet descriptors, addresses,
  recovery words, private arrangements or production credentials
  are shown. The safe is an analogy, not an illustration of
  a particular physical locking mechanism.

## Technical references

- [Bitcoin Developer Guide: Transactions — multisig](https://developer.bitcoin.org/devguide/transactions.html#multisig)
- [BIP11: M-of-N Standard Transactions](https://github.com/bitcoin/bips/blob/master/bip-0011.mediawiki)
- [Bitcoin Core: Output Script Descriptors](https://github.com/bitcoin/bitcoin/blob/master/doc/descriptors.md)
- [BIP141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
