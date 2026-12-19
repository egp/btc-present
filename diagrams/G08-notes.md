# G08 — Proof of work, chain selection and confirmations

## Section

Part II — II.3 Mining and double-spending

## Purpose

Explain the mining search, independent validation, cumulative-work
chain selection and the meaning of confirmations.

## Talk track

- “A miner searches for a block header whose cryptographic hash,
  interpreted as a number, is at or below the target. Changing the
  header lets the miner try a different hash. Most attempts fail;
  there is no guaranteed completion time.”
- “A successful hash is inexpensive for another computer to check.
  A smaller target generally requires more attempts. The block
  must also satisfy every other applicable consensus rule; proof
  of work does not make invalid transactions valid.”
- “Two valid blocks may extend the same predecessor, producing
  competing branches. Each full node independently selects the
  valid chain with the greatest cumulative proof of work among
  the chains it knows; this is not a vote by node count.”
- “The diagram assigns one illustrative work unit to each new
  block. The common ancestor's work is shared and cancels in
  the comparison. Branch A adds three units; branch B adds two.
  A is selected in this example; B is valid but not selected.”
- “The example payment appears in block A1. Its containing block
  counts as one confirmation; A2 and A3 add one each, so it has
  three confirmations in the selected chain.”
- “Replacing that confirmed payment would require a competing
  valid history that overtakes the selected chain in cumulative
  work. More confirmations generally make reversal harder under
  the usual security assumptions; they do not guarantee finality.”

## Diagram reading order

1. Trace miner search, block proposal and full-node validation.
2. Start at the shared ancestor and follow the two valid branches.
3. Compare cumulative work added after the common block.
4. Count A1, A2 and A3 to explain the three confirmations.
5. Emphasize that a valid but unselected branch could later gain work.

## Caveats

- The work units are illustrative, not measured hashes, hashrate,
  elapsed time, energy, or actual block-chain work values. A block's
  contribution to chainwork is derived from its proof-of-work target,
  not the actual number of failed hashes or the successful hash's
  exact value. More blocks need not mean more cumulative work.
- The example assumes both branches have passed all consensus
  checks and have the same work per new block. Invalid chains
  are never selected merely because of claimed work.
- Competing branches may temporarily have equal work or be known
  to different nodes. Nodes can temporarily disagree about the tip.
- A transaction outside the selected chain has no confirmations in
  that chain. A reorganization can remove or change confirmations.
- The diagram does not quantify probabilities or prescribe a
  confirmation threshold. Reversal risk depends on network and
  adversarial conditions, among other factors.

## Technical references

- [Bitcoin Developer Guide: Block Chain](https://developer.bitcoin.org/devguide/block_chain.html)
- [Bitcoin Core: proof-of-work target](https://github.com/bitcoin/bitcoin/blob/master/src/pow.h)
- [Bitcoin Core: block connection and validation](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
