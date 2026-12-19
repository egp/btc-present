# G06 — Blocks and cryptographic hash linkage

## Section

Part II — II.2 Blockchain and distributed nodes

## Purpose

Show how each block records the preceding block's hash and how
changing a block can invalidate linkage to its successor. Preview
why proof of work matters for resistance to rewriting history.

## Talk track

- “A block contains transactions and a header. A cryptographic hash
  is a compact, deterministic digital fingerprint. Bitcoin's block
  hash is computed from its block header, which includes a commitment
  to the transactions (the Merkle root) and the previous block hash.”
- “Read the top row from left to right. Block A's illustrative hash
  4A2F appears in Block B's previous-hash field. Block B's hash C3D4
  appears in Block C's previous-hash field.”
- “In the bottom row, imagine changing the transactions in Block B
  and recomputing the transaction commitment and header hash.
  The new illustrative hash is 9F20 instead of C3D4. Block C has not
  been changed and still records the original C3D4, so the link fails.”
- “A node also checks the transaction commitment and other consensus
  rules. Merely changing stored transaction data without updating
  its commitment would fail validation even before this link check.”
- “Hash linkage exposes the inconsistency; hashing alone does not
  prevent someone from recomputing a chain of hashes. To produce
  a competing valid Bitcoin history, the affected blocks must satisfy
  the rules and proof-of-work requirements. We will explain cumulative
  work and confirmations separately.”

## Diagram reading order

1. Read Block A's hash and Block B's recorded previous hash.
2. Read Block B's hash and Block C's recorded previous hash.
3. Compare the altered Block B in the lower row with the original.
4. Locate the mismatch between its new hash and Block C's old reference.
5. Distinguish hash linkage from proof-of-work resistance to rewriting.

## Caveats

- The short hexadecimal values are illustrative labels, not calculated
  Bitcoin hashes. Actual Bitcoin block hashes are 256-bit values.
  Block A is not necessarily the genesis block; its predecessor is
  outside the illustration.
- The arrows show where a hash value is recorded; the actual stored
  reference in a block is to its predecessor.
- Different data can theoretically share a hash; finding a relevant
  collision or second preimage is computationally infeasible under
  the assumed security of the hash function.
- The lower row illustrates a broken candidate chain, not a valid
  accepted history. Updating the references is not enough to satisfy
  transaction validity, proof of work and chain-selection rules.
- No claim of absolute immutability is made. Confirmations and
  cumulative proof of work affect the risk of reorganization.
