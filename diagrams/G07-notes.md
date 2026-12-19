# G07 — The double-spend problem

## Section

Part I — I.7 Bitcoin as an alternative

Part II — II.3 Mining and double-spending

## Purpose

Explain not merely that conflicting payments cannot coexist in one
valid history, but how each full node enforces that rule using its
unspent transaction output set (UTXO set).

## Talk track

- “Miners propose blocks, but full nodes enforce the spending rule
  independently.”
- “Alice previously received some Bitcoin. Output X is one specific
  unspent transaction output (UTXO). A would pay Bob; B would pay Carol.
  Both refer to X.”
- “An input identifies the exact earlier output using its transaction
  identifier (TXID) and output index. A full node maintains a UTXO set
  associated with the chain state it is validating, together with the
  output values and spending conditions. It checks each referenced
  output is present, checks authorization and other applicable rules,
  then consumes the inputs and adds the new spendable outputs.”
- “Case 1: a miner proposes a block containing A followed by B.
  The node processes A against a temporary working view of the UTXO
  set. A consumes X, so X is removed and A's new outputs are added.
  When the node checks B, X is no longer present. That makes the
  entire candidate block invalid, not just B. The tentative changes
  from the invalid block are discarded; A is not confirmed by it.”
- “Case 2: a valid block N containing A is already connected. X has
  been removed from the UTXO set and A's new outputs recorded. If a
  later block N+1 extending this chain includes B, its input X is
  missing or spent. That later block is invalid; block N remains
  connected in this history.”
- “Either A or B could be selected on a valid branch. Seeing one first
  does not guarantee confirmation. Two competing branches might
  include different spends; each branch is validated against its
  own predecessor state. A reorganization can undo earlier
  state changes and apply those of the selected valid chain.”
- “Nodes select the valid chain with the greatest cumulative proof of
  work. Confirmations reduce reversal risk but do not guarantee
  absolute finality.”

## Diagram reading order

1. Identify the two competing transactions, both referencing output X.
2. Follow the temporary UTXO state within the same candidate block.
3. Explain why the whole block is rejected when B cannot find X.
4. Follow the persistent UTXO state across accepted block N and the
   subsequent invalid block N+1.
5. Distinguish independent full-node enforcement from mining.
6. Qualify the example: competing branches and reorganizations are
   possible; the rule applies to each valid transaction history.

## Caveats

- The example assumes each payment is otherwise valid and authorized
  and omits fees, change, amounts and unrelated inputs.
- Output X is not the entire wallet balance or a serial number for
  a physical coin. UTXOs are identified by exact transaction outpoints.
- Case 1 assumes A is listed before B in the proposed block. Reversing
  their order would still invalidate a block containing both.
- A missing input cannot be spent regardless of a valid signature.
  Spending conditions and other consensus checks must also pass.
- The same rule applies if a conflicting spend of X appears in any
  later descendant block, not only the immediately following block.
- The diagram does not depict local mempool admission or replacement
  policies for pending payments. Those policies are not consensus
  acceptance of a block. A valid transaction may create multiple
  outputs, and rebroadcasting the identical transaction is distinct
  from creating a conflicting spend.
- No claim is made that the first payment seen must win, pending
  payments are final, or node count is a vote.

## Technical references

- [Bitcoin Developer Guide: Block Chain](https://developer.bitcoin.org/devguide/block_chain.html)
- [Bitcoin Developer Reference: Transactions](https://developer.bitcoin.org/reference/transactions.html)
- [Bitcoin Core: transaction input validation](https://github.com/bitcoin/bitcoin/blob/master/src/consensus/tx_verify.cpp)
- [Bitcoin Core: block connection and validation](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
