# G05 — Bitcoin network roles

## Section

Part II — II.2 Blockchain and distributed nodes

## Purpose

Distinguish wallets, full nodes, miners and block explorers.
Explain how transaction and block information can flow among them
without introducing a central record keeper.

## Talk track

- “A wallet manages signing access and helps prepare transactions.
  A signing wallet or separate signer uses the necessary private
  keys to authorize a spend. A wallet does not literally hold coins.”
- “A signed transaction may be submitted to one or more nodes. Full
  nodes independently validate transactions and blocks and relay
  eligible information to peers; they maintain their own ledger view.”
- “Miners compete using proof of work. A miner or mining pool can
  assemble a candidate block from eligible transactions and propose
  a block when sufficient proof of work has been found.”
- “A full node still checks a proposed block against its rules;
  miners cannot make invalid transactions valid by doing work.”
- “A block explorer indexes and displays transaction and block data
  obtained from nodes. It is a convenient viewing tool, not a
  replacement for independent validation.”
- “These are functions, not four necessarily separate machines.
  For example, a miner can also operate a full node, and a wallet
  can use its owner's node.”

## Diagram reading order

1. Start at wallets, with signed transactions entering the peer network.
2. Read the full-node validation role.
3. Follow the arrows between nodes and miners: transactions flow
   toward miners, proposed blocks return for independent checks.
4. Follow ledger data to the block explorer.
5. Finish with the distinction between functions and physical machines.

## Caveats

- Arrows show selected information flows, not an exhaustive network
  topology or a mandatory sequence of operations. Full nodes
  exchange data directly with peers, as illustrated in G04.
- Watch-only wallets cannot sign; hardware signers may sign externally.
  Wallets may learn about balances and transactions from nodes or
  service providers; not all wallets provide independent validation.
- Not every consensus-valid unconfirmed transaction is relayed;
  local relay and mempool policies also matter.
- Mining pool participants may perform hashing without individually
  constructing the block template. Nodes validate independently and
  select a valid chain with the greatest cumulative proof of work;
  node count is not a vote.
- Block explorers can be incomplete, stale or incorrect. A display
  alone does not prove validity.
