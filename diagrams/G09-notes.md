# G09 — Consensus rules and software changes

## Section

Part II — II.4 Consensus and software changes

Part I — I.7 Bitcoin as an alternative (introductory explanation)

## Purpose

Show why developers cannot unilaterally impose consensus-rule
changes. Distinguish software publication, voluntary adoption
and independent full-node enforcement.

## Talk track

- “Software maintenance can improve performance, portability,
  reliability or other behavior without changing which blocks and
  transactions are valid. Changing monetary consensus rules is
  a different matter.”
- “Developers can propose a new rule, discuss it publicly, review
  and test an implementation and publish software. A published
  version does not automatically change the rules every live node
  enforces. Operators choose the software they run; consensus
  changes may also have activation conditions.”
- “Imagine a hypothetical rule allowing more newly issued Bitcoin
  in a block than the existing subsidy rule permits. A miner
  proposes a block claiming that larger subsidy. Assume the
  proof of work is valid and the block is otherwise well formed.”
- “Full nodes running existing rules independently reject that
  block because the claimed subsidy is too large. This is true
  even if the miner has valid proof of work.”
- “Nodes enforcing the proposed changed rule may accept the block,
  provided its other consensus checks pass. The same candidate
  can therefore be valid under one rule set and invalid under another.”
- “A persistent split can occur if incompatible rule sets attract
  participants and mining support. Publishing code, signaling
  support, or producing work on an invalid branch cannot force
  another node to accept a block rejected by its own rules.”
- “This resistance to unilateral changes helps protect established
  rules but can also make coordinated changes difficult.”

## Diagram reading order

1. Follow the proposal, review and publication process.
2. Explain voluntary software choice and activation.
3. Identify the identical hypothetical candidate block.
4. Compare existing-rule and changed-rule validation outcomes.
5. Emphasize why incompatible rules can produce separate chains.

## Caveats

- The example relaxes an existing monetary rule. It illustrates
  a hard-fork-type change; it is not a claim that such a proposal
  exists or would be adopted or economically successful.
- A block subsidy is newly issued bitcoin, distinct from transaction
  fees. Under existing rules the coinbase reward is bounded by
  the permitted subsidy plus fees; the example assumes fees unchanged
  and the reward exceeds that existing total limit.
- A soft fork instead tightens validity rules so that upgraded
  nodes reject some blocks that older nodes would accept.
  Adoption and enforcement arrangements vary. Not every upgrade
  causes a chain split, and neither the number of nodes nor a
  software release alone determines economic adoption.
- A valid block under changed rules is not necessarily selected:
  nodes also choose among valid chains by cumulative work.
- The example is about independently enforced rules, not a
  guarantee that any particular monetary rule will never change.

## Technical references

- [Bitcoin Developer Guide: Consensus Rule Changes](https://developer.bitcoin.org/devguide/block_chain.html#consensus-rule-changes)
- [Bitcoin Core: block connection and validation](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
